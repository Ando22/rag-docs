from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session, sessionmaker

from docsrag.config.settings import Settings
from docsrag.db.base import Base
from docsrag.db import models  # noqa: F401


def create_engine_from_settings(settings: Settings):
    connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
    return create_engine(settings.database_url, connect_args=connect_args)


def create_session_factory(settings: Settings) -> sessionmaker[Session]:
    engine = create_engine_from_settings(settings)
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def init_db(engine) -> None:
    Base.metadata.create_all(bind=engine)
    _run_sqlite_bootstrap_migrations(engine)


def _run_sqlite_bootstrap_migrations(engine) -> None:
    if engine.dialect.name != "sqlite":
        return

    inspector = inspect(engine)
    with engine.begin() as connection:
        tables = set(inspector.get_table_names())

        if "docset_pages" in tables:
            columns = {column["name"] for column in inspector.get_columns("docset_pages")}
            if "content_hash" not in columns:
                connection.execute(text("ALTER TABLE docset_pages ADD COLUMN content_hash VARCHAR(64) NOT NULL DEFAULT ''"))

        if "embedding_cache" not in tables:
            models.EmbeddingCache.__table__.create(bind=connection)


def get_db_session(session_factory: sessionmaker[Session]) -> Generator[Session, None, None]:
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
