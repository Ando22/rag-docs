from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from docsrag.db.base import Base, TimestampMixin, utcnow
from docsrag.db.enums import DocsetStatus, IngestionStatus


def uuid_str() -> str:
    return str(uuid4())


class Docset(TimestampMixin, Base):
    __tablename__ = "docsets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    url: Mapped[str] = mapped_column(Text, unique=True, nullable=False, index=True)
    canonical_url: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[DocsetStatus] = mapped_column(
        Enum(DocsetStatus, native_enum=False),
        default=DocsetStatus.PENDING,
        nullable=False,
    )
    pages_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    chunks_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_ingested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    pages: Mapped[list["DocsetPage"]] = relationship(
        back_populates="docset",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    ingestion_runs: Mapped[list["IngestionRun"]] = relationship(
        back_populates="docset",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class DocsetPage(Base):
    __tablename__ = "docset_pages"
    __table_args__ = (UniqueConstraint("docset_id", "canonical_url", name="uq_docset_pages_docset_canonical_url"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    docset_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("docsets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    url: Mapped[str] = mapped_column(Text, nullable=False)
    canonical_url: Mapped[str] = mapped_column(Text, nullable=False)
    page_title: Mapped[str] = mapped_column(String(500), nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    crawl_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
        nullable=False,
    )

    docset: Mapped[Docset] = relationship(back_populates="pages")


class ProviderProfile(TimestampMixin, Base):
    __tablename__ = "provider_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    provider_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    model_name: Mapped[str] = mapped_column(String(255), nullable=False)
    api_key_env_var: Mapped[str] = mapped_column(String(255), nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class IngestionRun(TimestampMixin, Base):
    __tablename__ = "ingestion_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    docset_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("docsets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status: Mapped[IngestionStatus] = mapped_column(
        Enum(IngestionStatus, native_enum=False),
        default=IngestionStatus.PENDING,
        nullable=False,
    )
    pages_discovered: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    pages_crawled: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    chunks_indexed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    docset: Mapped[Docset] = relationship(back_populates="ingestion_runs")


class EmbeddingCache(Base):
    __tablename__ = "embedding_cache"
    __table_args__ = (UniqueConstraint("text_hash", "model_name", name="uq_embedding_cache_text_model"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    text_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    model_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    embedding_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
