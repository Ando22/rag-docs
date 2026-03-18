from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from docsrag.core.models import CodeBlock, PageDocument
from docsrag.db.base import Base
from docsrag.repositories.metadata import MetadataRepository
from docsrag.services.ingest import IngestService


class StubCrawler:
    def crawl(self, root_url: str):
        page = PageDocument(
            url="https://docs.example.com/page",
            canonical_url="https://docs.example.com/page",
            title="Webhook Docs",
            markdown="# Webhooks\nVerify the signature first.\n```python\nprint('ok')\n```",
            text="Verify the signature first.",
            code_blocks=[
                CodeBlock(
                    language="python",
                    code="print('ok')",
                    source_url="https://docs.example.com/page",
                    page_title="Webhook Docs",
                    section_title="Webhooks",
                )
            ],
            crawled_at=datetime.now(timezone.utc),
        )
        from docsrag.core.models import CrawlStats

        return [page], CrawlStats(discovered=1, crawled=1, skipped=0, stored_chunks=0)


class StubEmbeddings:
    def __init__(self) -> None:
        self.calls: list[list[str]] = []

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        self.calls.append(texts)
        return [[0.1, 0.2, 0.3] for _ in texts]


class StubChroma:
    def __init__(self) -> None:
        self.delete_calls: list[tuple[str, str]] = []

    def upsert_chunks(self, chunks, embeddings) -> None:
        self.last_chunk_count = len(chunks)

    def delete_page_chunks(self, docset: str, canonical_url: str) -> None:
        self.delete_calls.append((docset, canonical_url))

    def count(self, docset: str | None = None) -> int:
        return getattr(self, "last_chunk_count", 0)


class StubStorage:
    def save_pages(self, root_url: str, pages) -> None:
        self.saved_root_url = root_url
        self.saved_pages = pages


def test_ingest_persists_docset_and_pages() -> None:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    repo = MetadataRepository(SessionLocal())
    chroma = StubChroma()
    storage = StubStorage()
    embeddings = StubEmbeddings()

    service = IngestService(
        crawler=StubCrawler(),
        embeddings=embeddings,
        chroma=chroma,
        metadata=repo,
        storage=storage,
    )

    result = service.ingest("https://docs.example.com")

    lookup_repo = MetadataRepository(SessionLocal())
    docset = lookup_repo.get_docset_by_url("https://docs.example.com/")
    assert docset is not None
    assert docset.url == "https://docs.example.com/"
    assert len(docset.pages) == 1
    assert result.docset == "https://docs.example.com/"
    assert chroma.last_chunk_count >= 1
    assert len(embeddings.calls) >= 1


def test_ingest_batches_embedding_requests() -> None:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    repo = MetadataRepository(SessionLocal())
    chroma = StubChroma()
    storage = StubStorage()
    embeddings = StubEmbeddings()

    service = IngestService(
        crawler=StubCrawler(),
        embeddings=embeddings,
        chroma=chroma,
        metadata=repo,
        storage=storage,
    )
    service._settings.embedding_batch_max_items = 1

    service.ingest("https://docs.example.com")

    assert len(embeddings.calls) >= 2
    assert all(len(batch) == 1 for batch in embeddings.calls)


def test_reingest_skips_unchanged_pages_and_reuses_embeddings() -> None:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    chroma = StubChroma()
    storage = StubStorage()
    embeddings = StubEmbeddings()

    first_service = IngestService(
        crawler=StubCrawler(),
        embeddings=embeddings,
        chroma=chroma,
        metadata=MetadataRepository(SessionLocal()),
        storage=storage,
    )
    first_service.ingest("https://docs.example.com")
    first_call_count = len(embeddings.calls)

    second_service = IngestService(
        crawler=StubCrawler(),
        embeddings=embeddings,
        chroma=chroma,
        metadata=MetadataRepository(SessionLocal()),
        storage=storage,
    )
    second_service.ingest("https://docs.example.com")

    assert len(embeddings.calls) == first_call_count
