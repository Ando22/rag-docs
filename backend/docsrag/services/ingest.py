from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Any

from docsrag.config.settings import get_settings
from docsrag.core.models import CrawlStats, IngestResult, IngestionLogEntry
from docsrag.crawl.crawler import DocumentationCrawler, normalize_url
from docsrag.db.enums import DocsetStatus
from docsrag.extract.content import chunk_page
from docsrag.providers.base import EmbeddingProvider
from docsrag.repositories.metadata import MetadataRepository
from docsrag.repositories.storage import CrawlStorageRepository


class IngestionError(Exception):
    def __init__(self, message: str, logs: list[IngestionLogEntry]) -> None:
        super().__init__(message)
        self.message = message
        self.logs = logs


class IngestService:
    def __init__(
        self,
        crawler: DocumentationCrawler,
        embeddings: EmbeddingProvider,
        chroma: Any,
        metadata: MetadataRepository,
        storage: CrawlStorageRepository,
    ) -> None:
        self._crawler = crawler
        self._embeddings = embeddings
        self._chroma = chroma
        self._metadata = metadata
        self._storage = storage
        self._settings = get_settings()

    def ingest(self, root_url: str) -> IngestResult:
        normalized_root = normalize_url(root_url)
        logs: list[IngestionLogEntry] = []
        self._log_info(logs, f"Starting ingestion for {normalized_root}")
        try:
            docset = self._metadata.get_docset_by_url(normalized_root)
            if docset is None:
                self._log_info(logs, "Creating new docset record in SQLite metadata store")
                docset = self._metadata.create_docset(
                    name=normalized_root,
                    url=normalized_root,
                    canonical_url=normalized_root,
                    status=DocsetStatus.INDEXING,
                )
            else:
                self._log_info(logs, f"Reusing existing docset {docset.id} and marking it as indexing")
                docset.status = DocsetStatus.INDEXING
                self._metadata.commit()

            run = self._metadata.create_ingestion_run(docset_id=docset.id)
            self._metadata.commit()
            self._log_info(logs, f"Created ingestion run {run.id}")
            self._log_info(logs, "Starting crawler")
            pages, stats = self._crawler.crawl(root_url)
            self._log_info(
                logs,
                f"Crawler finished: discovered={stats.discovered}, crawled={stats.crawled}, skipped={stats.skipped}",
            )

            existing_pages = {
                page.canonical_url: page for page in self._metadata.list_docset_pages(docset.id)
            }
            crawled_canonical_urls = {str(page.canonical_url) for page in pages}
            changed_pages = []
            unchanged_pages = 0

            for page in pages:
                canonical_url = str(page.canonical_url)
                content_hash = str(page.metadata.get("diagnostics", {}).get("content_hash", ""))
                existing_page = existing_pages.get(canonical_url)
                if existing_page and existing_page.content_hash == content_hash:
                    unchanged_pages += 1
                    continue
                changed_pages.append(page)

            removed_pages = [
                canonical_url for canonical_url in existing_pages if canonical_url not in crawled_canonical_urls
            ]
            self._log_info(
                logs,
                f"Incremental ingest plan: {len(changed_pages)} changed/new pages, {unchanged_pages} unchanged pages, {len(removed_pages)} removed pages",
            )

            for canonical_url in removed_pages:
                self._chroma.delete_page_chunks(normalized_root, canonical_url)
            if removed_pages:
                self._log_info(logs, f"Deleted vector chunks for {len(removed_pages)} removed pages")

            for page in changed_pages:
                self._chroma.delete_page_chunks(normalized_root, str(page.canonical_url))
            if changed_pages:
                self._log_info(logs, f"Cleared stale vector chunks for {len(changed_pages)} changed pages")

            chunks = [chunk for page in changed_pages for chunk in chunk_page(page, docset=normalized_root)]
            self._log_info(
                logs,
                f"Chunked {len(changed_pages)} changed pages into {len(chunks)} chunks; skipped {unchanged_pages} unchanged pages",
            )
            self._metadata.update_ingestion_run_progress(
                run.id,
                pages_discovered=stats.discovered,
                pages_crawled=stats.crawled,
                chunks_indexed=len(chunks),
            )

            embeddings = self._embed_chunk_batches(chunks, logs=logs)
            self._log_info(logs, f"Resolved embeddings for {len(chunks)} changed chunks")
            if chunks:
                self._chroma.upsert_chunks(chunks, embeddings)
                self._log_info(logs, "Persisted changed chunk embeddings to Chroma")
            else:
                self._log_info(logs, "No changed chunks required re-embedding")
            self._storage.save_pages(normalized_root, pages)
            self._log_info(logs, "Saved crawl snapshot to local storage")
            self._metadata.sync_docset_pages(docset.id, pages)
            self._log_info(logs, "Persisted docset pages to SQLite")
            stats.stored_chunks = len(chunks)
            canonical_root = normalize_url(str(pages[0].canonical_url) if pages else normalized_root)
            self._metadata.complete_ingestion_run(
                run.id,
                canonical_url=canonical_root,
                pages_crawled=len(pages),
                chunks_indexed=self._chroma.count(normalized_root),
            )
            self._metadata.commit()
            self._log_info(logs, f"Ingestion completed successfully for {canonical_root}")
        except Exception as exc:
            self._metadata.rollback()
            if "run" in locals():
                self._metadata.fail_ingestion_run(run.id, error_message=str(exc))
            self._log_error(logs, f"Ingestion failed: {exc}")
            raise IngestionError(str(exc), logs) from exc
        finally:
            self._metadata.close()

        return IngestResult(
            docset=normalized_root,
            root_url=normalized_root,
            canonical_root_url=canonical_root,
            pages_crawled=len(pages),
            chunks_indexed=len(chunks),
            stats=CrawlStats(**stats.model_dump()),
            logs=logs,
        )

    def _embed_chunk_batches(self, chunks: list[Any], logs: list[IngestionLogEntry] | None = None) -> list[list[float]]:
        if not chunks:
            return []

        model_name = (
            self._embeddings.model_name()
            if hasattr(self._embeddings, "model_name")
            else self._settings.openai_embedding_model
        )
        text_hashes = [self._text_hash(chunk.text) for chunk in chunks]
        text_index_map: dict[str, list[int]] = {}
        for index, text_hash in enumerate(text_hashes):
            text_index_map.setdefault(text_hash, []).append(index)
        cached_embeddings = self._metadata.get_cached_embeddings(model_name, text_hashes)
        all_embeddings: list[list[float] | None] = [cached_embeddings.get(text_hash) for text_hash in text_hashes]
        if logs is not None:
            self._log_info(logs, f"Embedding cache hits: {sum(item is not None for item in all_embeddings)}/{len(chunks)} chunks")
        current_batch: list[str] = []
        current_hashes: list[str] = []
        current_tokens = 0

        batch_index = 0
        for index, chunk in enumerate(chunks):
            if all_embeddings[index] is not None:
                continue
            text = chunk.text
            text_hash = text_hashes[index]
            estimated_tokens = self._estimate_tokens(text)
            batch_would_overflow = (
                current_batch
                and (
                    len(current_batch) >= self._settings.embedding_batch_max_items
                    or current_tokens + estimated_tokens > self._settings.embedding_batch_max_tokens
                )
            )
            if batch_would_overflow:
                batch_index += 1
                if logs is not None:
                    self._log_info(
                        logs,
                        f"Embedding batch {batch_index}: {len(current_batch)} chunks, ~{current_tokens} estimated tokens",
                    )
                new_embeddings = self._embeddings.embed_texts(current_batch)
                self._metadata.cache_embeddings(model_name, dict(zip(current_hashes, new_embeddings, strict=False)))
                for hash_value, embedding in zip(current_hashes, new_embeddings, strict=False):
                    for target_index in text_index_map[hash_value]:
                        all_embeddings[target_index] = embedding
                current_batch = []
                current_hashes = []
                current_tokens = 0

            current_batch.append(text)
            current_hashes.append(text_hash)
            current_tokens += estimated_tokens

        if current_batch:
            batch_index += 1
            if logs is not None:
                self._log_info(
                    logs,
                    f"Embedding batch {batch_index}: {len(current_batch)} chunks, ~{current_tokens} estimated tokens",
                )
            new_embeddings = self._embeddings.embed_texts(current_batch)
            self._metadata.cache_embeddings(model_name, dict(zip(current_hashes, new_embeddings, strict=False)))
            for hash_value, embedding in zip(current_hashes, new_embeddings, strict=False):
                for target_index in text_index_map[hash_value]:
                    all_embeddings[target_index] = embedding

        return [embedding for embedding in all_embeddings if embedding is not None]

    @staticmethod
    def _estimate_tokens(text: str) -> int:
        return max(1, len(text) // 4)

    @staticmethod
    def _text_hash(text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    @staticmethod
    def _log_info(logs: list[IngestionLogEntry], message: str) -> None:
        logs.append(IngestionLogEntry(level="info", message=message, timestamp=datetime.now(timezone.utc)))

    @staticmethod
    def _log_error(logs: list[IngestionLogEntry], message: str) -> None:
        logs.append(IngestionLogEntry(level="error", message=message, timestamp=datetime.now(timezone.utc)))
