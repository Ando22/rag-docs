from __future__ import annotations

from docsrag.config.settings import Settings
from docsrag.core.models import AppStatus
from docsrag.repositories.chroma import ChromaRepository
from docsrag.repositories.metadata import MetadataRepository
from docsrag.repositories.storage import CrawlStorageRepository


class StatusService:
    def __init__(
        self,
        settings: Settings,
        chroma: ChromaRepository,
        storage: CrawlStorageRepository,
        metadata: MetadataRepository,
    ) -> None:
        self._settings = settings
        self._chroma = chroma
        self._storage = storage
        self._metadata = metadata

    def get_status(self) -> AppStatus:
        docsets = self._metadata.list_docsets()
        count = self._chroma.count()
        return AppStatus(
            indexed_documents=len(docsets),
            indexed_chunks=count,
            latest_sources=[docset.name for docset in docsets[:5]],
            embedding_model=self._settings.openai_embedding_model,
            llm_model=self._settings.openai_llm_model,
        )

    def reset(self) -> None:
        self._chroma.reset()
        self._storage.reset()
        self._metadata.reset()
