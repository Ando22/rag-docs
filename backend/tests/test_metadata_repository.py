from __future__ import annotations

from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from docsrag.core.models import PageDocument
from docsrag.db.base import Base
from docsrag.db.enums import DocsetStatus, IngestionStatus
from docsrag.repositories.metadata import MetadataRepository


@pytest.fixture()
def repository() -> MetadataRepository:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    session = SessionLocal()
    repo = MetadataRepository(session)
    yield repo
    session.close()


def test_docset_constraints_and_lookup(repository: MetadataRepository) -> None:
    docset = repository.create_docset(
        name="https://docs.example.com",
        url="https://docs.example.com",
        canonical_url="https://docs.example.com",
        status=DocsetStatus.PENDING,
    )
    repository.commit()

    assert len(docset.id) == 36
    assert repository.get_docset_by_name("https://docs.example.com") is not None
    assert repository.get_docset_by_url("https://docs.example.com") is not None

    with pytest.raises(IntegrityError):
        repository.create_docset(
            name="https://docs.example.com",
            url="https://docs-2.example.com",
            canonical_url="https://docs-2.example.com",
        )
    repository.rollback()


def test_provider_profiles_and_default_selection(repository: MetadataRepository) -> None:
    repository.create_provider_profile(
        name="openai-embeddings",
        provider_type="openai",
        model_name="text-embedding-3-small",
        api_key_env_var="OPENAI_API_KEY",
        is_default=True,
    )
    repository.create_provider_profile(
        name="openai-llm",
        provider_type="openai",
        model_name="gpt-4o-mini",
        api_key_env_var="OPENAI_API_KEY",
        is_default=True,
    )
    repository.commit()

    profiles = repository.list_provider_profiles()
    assert len(profiles) == 2
    assert repository.get_default_provider_profile() is not None
    assert repository.get_default_provider_profile().name == "openai-llm"


def test_ingestion_run_crud_and_page_replacement(repository: MetadataRepository) -> None:
    docset = repository.create_docset(
        name="https://docs.example.com",
        url="https://docs.example.com",
        canonical_url="https://docs.example.com",
        status=DocsetStatus.INDEXING,
    )
    run = repository.create_ingestion_run(docset_id=docset.id)
    repository.update_ingestion_run_progress(run.id, pages_discovered=5, pages_crawled=3, chunks_indexed=9)
    repository.complete_ingestion_run(
        run.id,
        canonical_url="https://docs.example.com",
        pages_crawled=3,
        chunks_indexed=9,
    )

    page = PageDocument(
        url="https://docs.example.com/page",
        canonical_url="https://docs.example.com/page",
        title="Webhook Docs",
        markdown="content",
        text="content",
        crawled_at=datetime.now(timezone.utc),
    )
    repository.replace_docset_pages(docset.id, [page])
    repository.commit()

    updated = repository.get_docset_by_url("https://docs.example.com")
    assert updated is not None
    assert updated.status == DocsetStatus.READY
    assert updated.pages_count == 3
    assert updated.chunks_count == 9
    assert len(updated.pages) == 1
    assert run.status == IngestionStatus.COMPLETED


def test_fail_ingestion_run_marks_docset_failed(repository: MetadataRepository) -> None:
    docset = repository.create_docset(
        name="https://docs.example.com",
        url="https://docs.example.com",
        canonical_url="https://docs.example.com",
        status=DocsetStatus.INDEXING,
    )
    run = repository.create_ingestion_run(docset_id=docset.id)
    repository.fail_ingestion_run(run.id, error_message="crawl exploded")
    repository.commit()

    failed = repository.get_docset_by_url("https://docs.example.com")
    assert failed is not None
    assert failed.status == DocsetStatus.FAILED
    assert run.status == IngestionStatus.FAILED
    assert run.error_message == "crawl exploded"


def test_embedding_cache_round_trip(repository: MetadataRepository) -> None:
    repository.cache_embeddings("text-embedding-3-small", {"abc123": [0.1, 0.2, 0.3]})
    repository.commit()

    cached = repository.get_cached_embeddings("text-embedding-3-small", ["abc123", "missing"])
    assert cached["abc123"] == [0.1, 0.2, 0.3]
    assert "missing" not in cached
