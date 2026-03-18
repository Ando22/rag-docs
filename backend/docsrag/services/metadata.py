from __future__ import annotations

from docsrag.db.enums import DocsetStatus
from docsrag.db.models import Docset, IngestionRun, ProviderProfile
from docsrag.repositories.metadata import MetadataRepository


class MetadataService:
    def __init__(self, repository: MetadataRepository) -> None:
        self._repository = repository

    def create_docset(self, *, name: str, url: str, canonical_url: str | None = None) -> Docset:
        docset = self._repository.create_docset(
            name=name,
            url=url,
            canonical_url=canonical_url,
            status=DocsetStatus.PENDING,
        )
        self._repository.commit()
        return docset

    def get_docset_by_name(self, name: str) -> Docset | None:
        return self._repository.get_docset_by_name(name)

    def get_docset_by_url(self, url: str) -> Docset | None:
        return self._repository.get_docset_by_url(url)

    def list_docsets(self) -> list[Docset]:
        return self._repository.list_docsets()

    def create_provider_profile(
        self,
        *,
        name: str,
        provider_type: str,
        model_name: str,
        api_key_env_var: str,
        is_default: bool = False,
    ) -> ProviderProfile:
        profile = self._repository.create_provider_profile(
            name=name,
            provider_type=provider_type,
            model_name=model_name,
            api_key_env_var=api_key_env_var,
            is_default=is_default,
        )
        self._repository.commit()
        return profile

    def list_provider_profiles(self) -> list[ProviderProfile]:
        return self._repository.list_provider_profiles()

    def get_default_provider_profile(self) -> ProviderProfile | None:
        return self._repository.get_default_provider_profile()

    def create_ingestion_run(self, *, docset_id: str) -> IngestionRun:
        run = self._repository.create_ingestion_run(docset_id=docset_id)
        self._repository.commit()
        return run

    def update_ingestion_run_progress(
        self,
        run_id: str,
        *,
        pages_discovered: int | None = None,
        pages_crawled: int | None = None,
        chunks_indexed: int | None = None,
    ) -> IngestionRun:
        run = self._repository.update_ingestion_run_progress(
            run_id,
            pages_discovered=pages_discovered,
            pages_crawled=pages_crawled,
            chunks_indexed=chunks_indexed,
        )
        self._repository.commit()
        return run

    def complete_ingestion_run(
        self,
        run_id: str,
        *,
        canonical_url: str,
        pages_crawled: int,
        chunks_indexed: int,
    ) -> IngestionRun:
        run = self._repository.complete_ingestion_run(
            run_id,
            canonical_url=canonical_url,
            pages_crawled=pages_crawled,
            chunks_indexed=chunks_indexed,
        )
        self._repository.commit()
        return run

    def fail_ingestion_run(self, run_id: str, *, error_message: str) -> IngestionRun:
        run = self._repository.fail_ingestion_run(run_id, error_message=error_message)
        self._repository.commit()
        return run
