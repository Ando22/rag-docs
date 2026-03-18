from __future__ import annotations

from functools import lru_cache

from sqlalchemy.orm import Session, sessionmaker

from docsrag.config.settings import Settings, get_settings
from docsrag.core.docs_service import DocsService
from docsrag.crawl.crawler import DocumentationCrawler
from docsrag.db.session import create_engine_from_settings, create_session_factory, init_db
from docsrag.pipeline.answer_composer import AnswerComposer
from docsrag.pipeline.ask_docs_pipeline import AskDocsPipeline
from docsrag.pipeline.code_example_filter import CodeExampleFilter
from docsrag.pipeline.code_example_selector import CodeExampleSelector
from docsrag.pipeline.intent_analyzer import IntentAnalyzer
from docsrag.pipeline.query_planner import QueryPlanner
from docsrag.pipeline.reranker import Reranker
from docsrag.pipeline.retriever import Retriever
from docsrag.pipeline.support_validator import SupportValidator
from docsrag.providers.openai import OpenAIEmbeddingProvider, OpenAILLMProvider
from docsrag.repositories.chroma import ChromaRepository
from docsrag.repositories.metadata import MetadataRepository
from docsrag.repositories.storage import CrawlStorageRepository
from docsrag.services.answer import AnswerService
from docsrag.services.ingest import IngestService
from docsrag.services.metadata import MetadataService
from docsrag.services.status import StatusService


@lru_cache(maxsize=1)
def get_chroma_repository() -> ChromaRepository:
    return ChromaRepository(get_settings())


@lru_cache(maxsize=1)
def get_storage_repository() -> CrawlStorageRepository:
    return CrawlStorageRepository(get_settings())


@lru_cache(maxsize=1)
def get_db_engine():
    settings = get_settings()
    engine = create_engine_from_settings(settings)
    init_db(engine)
    return engine


@lru_cache(maxsize=1)
def get_session_factory() -> sessionmaker[Session]:
    engine = get_db_engine()
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_metadata_repository() -> MetadataRepository:
    session = get_session_factory()()
    return MetadataRepository(session)


def get_metadata_service() -> MetadataService:
    return MetadataService(get_metadata_repository())


@lru_cache(maxsize=1)
def get_embedding_provider() -> OpenAIEmbeddingProvider:
    return OpenAIEmbeddingProvider(get_settings())


@lru_cache(maxsize=1)
def get_llm_provider() -> OpenAILLMProvider:
    return OpenAILLMProvider(get_settings())


@lru_cache(maxsize=1)
def get_crawler() -> DocumentationCrawler:
    return DocumentationCrawler(get_settings())


def get_ingest_service() -> IngestService:
    return IngestService(
        crawler=get_crawler(),
        embeddings=get_embedding_provider(),
        chroma=get_chroma_repository(),
        metadata=get_metadata_repository(),
        storage=get_storage_repository(),
    )


def get_docs_service() -> DocsService:
    retriever = Retriever(get_chroma_repository(), get_embedding_provider())
    pipeline = AskDocsPipeline(
        intent_analyzer=IntentAnalyzer(),
        query_planner=QueryPlanner(),
        retriever=retriever,
        reranker=Reranker(),
        support_validator=SupportValidator(),
        code_filter=CodeExampleFilter(),
        code_selector=CodeExampleSelector(get_chroma_repository()),
        answer_composer=AnswerComposer(get_llm_provider()),
    )
    settings: Settings = get_settings()
    return DocsService(
        pipeline=pipeline,
        storage=get_storage_repository(),
        default_top_k=settings.default_top_k,
    )


def get_answer_service() -> AnswerService:
    return AnswerService(get_docs_service())


def get_status_service() -> StatusService:
    settings: Settings = get_settings()
    return StatusService(settings, get_chroma_repository(), get_storage_repository(), get_metadata_repository())
