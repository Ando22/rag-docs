from __future__ import annotations

import json
from datetime import datetime, timezone

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from docsrag.core.models import PageDocument
from docsrag.db.enums import DocsetStatus, IngestionStatus
from docsrag.db.models import Docset, DocsetPage, EmbeddingCache, IngestionRun, ProviderProfile


class MetadataRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create_docset(
        self,
        *,
        name: str,
        url: str,
        canonical_url: str | None = None,
        status: DocsetStatus = DocsetStatus.PENDING,
    ) -> Docset:
        docset = Docset(
            name=name,
            url=url,
            canonical_url=canonical_url or url,
            status=status,
        )
        self._session.add(docset)
        self._session.flush()
        return docset

    def get_docset_by_name(self, name: str) -> Docset | None:
        return self._session.scalar(select(Docset).where(Docset.name == name))

    def get_docset_by_url(self, url: str) -> Docset | None:
        return self._session.scalar(select(Docset).where(Docset.url == url))

    def list_docsets(self) -> list[Docset]:
        return list(self._session.scalars(select(Docset).order_by(Docset.updated_at.desc())))

    def create_provider_profile(
        self,
        *,
        name: str,
        provider_type: str,
        model_name: str,
        api_key_env_var: str,
        is_default: bool = False,
    ) -> ProviderProfile:
        if is_default:
            self._clear_default_provider_profiles()
        profile = ProviderProfile(
            name=name,
            provider_type=provider_type,
            model_name=model_name,
            api_key_env_var=api_key_env_var,
            is_default=is_default,
        )
        self._session.add(profile)
        self._session.flush()
        return profile

    def list_provider_profiles(self) -> list[ProviderProfile]:
        return list(self._session.scalars(select(ProviderProfile).order_by(ProviderProfile.created_at.asc())))

    def get_default_provider_profile(self) -> ProviderProfile | None:
        return self._session.scalar(select(ProviderProfile).where(ProviderProfile.is_default.is_(True)))

    def create_ingestion_run(self, *, docset_id: str) -> IngestionRun:
        run = IngestionRun(docset_id=docset_id, status=IngestionStatus.RUNNING)
        self._session.add(run)
        self._session.flush()
        return run

    def update_ingestion_run_progress(
        self,
        run_id: str,
        *,
        pages_discovered: int | None = None,
        pages_crawled: int | None = None,
        chunks_indexed: int | None = None,
    ) -> IngestionRun:
        run = self._get_ingestion_run(run_id)
        if pages_discovered is not None:
            run.pages_discovered = pages_discovered
        if pages_crawled is not None:
            run.pages_crawled = pages_crawled
        if chunks_indexed is not None:
            run.chunks_indexed = chunks_indexed
        self._session.flush()
        return run

    def complete_ingestion_run(
        self,
        run_id: str,
        *,
        canonical_url: str,
        pages_crawled: int,
        chunks_indexed: int,
    ) -> IngestionRun:
        run = self._get_ingestion_run(run_id)
        run.status = IngestionStatus.COMPLETED
        run.pages_crawled = pages_crawled
        run.chunks_indexed = chunks_indexed
        run.completed_at = datetime.now(timezone.utc)

        docset = run.docset
        docset.status = DocsetStatus.READY
        docset.canonical_url = canonical_url
        docset.pages_count = pages_crawled
        docset.chunks_count = chunks_indexed
        docset.last_ingested_at = run.completed_at
        self._session.flush()
        return run

    def fail_ingestion_run(self, run_id: str, *, error_message: str) -> IngestionRun:
        run = self._get_ingestion_run(run_id)
        run.status = IngestionStatus.FAILED
        run.error_message = error_message
        run.completed_at = datetime.now(timezone.utc)
        run.docset.status = DocsetStatus.FAILED
        self._session.flush()
        return run

    def replace_docset_pages(self, docset_id: str, pages: list[PageDocument]) -> None:
        docset = self._get_docset(docset_id)
        docset.pages.clear()
        for page in pages:
            docset.pages.append(
                DocsetPage(
                    url=str(page.url),
                    canonical_url=str(page.canonical_url),
                    page_title=page.title,
                    content_hash=str(page.metadata.get("diagnostics", {}).get("content_hash", "")),
                    crawl_timestamp=page.crawled_at,
                )
            )
        self._session.flush()

    def list_docset_pages(self, docset_id: str) -> list[DocsetPage]:
        return list(self._session.scalars(select(DocsetPage).where(DocsetPage.docset_id == docset_id)))

    def sync_docset_pages(self, docset_id: str, pages: list[PageDocument]) -> None:
        existing = {page.canonical_url: page for page in self.list_docset_pages(docset_id)}
        incoming = {str(page.canonical_url): page for page in pages}

        for canonical_url, existing_page in existing.items():
            if canonical_url not in incoming:
                self._session.delete(existing_page)

        for canonical_url, page in incoming.items():
            existing_page = existing.get(canonical_url)
            content_hash = str(page.metadata.get("diagnostics", {}).get("content_hash", ""))
            if existing_page is None:
                self._session.add(
                    DocsetPage(
                        docset_id=docset_id,
                        url=str(page.url),
                        canonical_url=canonical_url,
                        page_title=page.title,
                        content_hash=content_hash,
                        crawl_timestamp=page.crawled_at,
                    )
                )
                continue
            existing_page.url = str(page.url)
            existing_page.page_title = page.title
            existing_page.content_hash = content_hash
            existing_page.crawl_timestamp = page.crawled_at
        self._session.flush()

    def get_cached_embeddings(self, model_name: str, text_hashes: list[str]) -> dict[str, list[float]]:
        if not text_hashes:
            return {}
        rows = self._session.scalars(
            select(EmbeddingCache).where(
                EmbeddingCache.model_name == model_name,
                EmbeddingCache.text_hash.in_(text_hashes),
            )
        )
        return {row.text_hash: json.loads(row.embedding_json) for row in rows}

    def cache_embeddings(self, model_name: str, embeddings_by_hash: dict[str, list[float]]) -> None:
        if not embeddings_by_hash:
            return
        existing_hashes = set(self.get_cached_embeddings(model_name, list(embeddings_by_hash.keys())).keys())
        for text_hash, embedding in embeddings_by_hash.items():
            if text_hash in existing_hashes:
                continue
            self._session.add(
                EmbeddingCache(
                    text_hash=text_hash,
                    model_name=model_name,
                    embedding_json=json.dumps(embedding),
                )
            )
        self._session.flush()

    def commit(self) -> None:
        self._session.commit()

    def rollback(self) -> None:
        self._session.rollback()

    def close(self) -> None:
        self._session.close()

    def reset(self) -> None:
        self._session.execute(delete(IngestionRun))
        self._session.execute(delete(DocsetPage))
        self._session.execute(delete(Docset))
        self._session.execute(delete(ProviderProfile))
        self._session.execute(delete(EmbeddingCache))
        self._session.commit()

    def _get_docset(self, docset_id: str) -> Docset:
        docset = self._session.get(Docset, docset_id)
        if docset is None:
            raise ValueError(f"Docset not found: {docset_id}")
        return docset

    def _get_ingestion_run(self, run_id: str) -> IngestionRun:
        run = self._session.get(IngestionRun, run_id)
        if run is None:
            raise ValueError(f"Ingestion run not found: {run_id}")
        return run

    def _clear_default_provider_profiles(self) -> None:
        profiles = self._session.scalars(select(ProviderProfile).where(ProviderProfile.is_default.is_(True)))
        for profile in profiles:
            profile.is_default = False
