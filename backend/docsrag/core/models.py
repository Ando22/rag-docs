from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, HttpUrl


AskMode = Literal["explain", "implementation"]
ChunkType = Literal["explanation", "code"]


class CodeBlock(BaseModel):
    language: str
    code: str
    source_url: HttpUrl
    page_title: str
    section_title: str
    code_id: str | None = None
    title: str | None = None
    preceding_text: str | None = None
    following_text: str | None = None
    code_length: int | None = None
    line_count: int | None = None
    looks_like_real_example: bool | None = None
    looks_like_config_blob: bool | None = None
    usefulness_score: float | None = None


class IngestionLogEntry(BaseModel):
    level: Literal["info", "error"]
    message: str
    timestamp: datetime


class PageDocument(BaseModel):
    url: HttpUrl
    canonical_url: HttpUrl
    title: str
    markdown: str
    text: str
    code_blocks: list[CodeBlock] = Field(default_factory=list)
    headings: list[str] = Field(default_factory=list)
    links: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    crawled_at: datetime
    page_id: str | None = None


class DocumentChunk(BaseModel):
    chunk_id: str
    docset: str
    chunk_type: ChunkType = "explanation"
    text: str
    code_blocks: list[CodeBlock] = Field(default_factory=list)
    source_url: HttpUrl
    canonical_url: HttpUrl
    page_title: str
    section_title: str
    heading_breadcrumb: list[str]
    chunk_index: int
    crawl_timestamp: datetime
    retrieval_score: float = 0.0
    metadata: dict[str, Any] = Field(default_factory=dict)
    page_id: str | None = None
    section_id: str | None = None
    linked_chunk_ids: list[str] = Field(default_factory=list)


class Citation(BaseModel):
    url: HttpUrl
    page_title: str
    section_title: str
    snippet: str


class AskResult(BaseModel):
    answer: str
    implementation_steps: list[str] = Field(default_factory=list)
    confidence: float = 0.0
    reasoning: str = ""
    code_examples: list[CodeBlock] = Field(default_factory=list)


class AskResponse(BaseModel):
    answer: str
    implementation_steps: list[str] = Field(default_factory=list)
    code_examples: list[CodeBlock] = Field(default_factory=list)
    citations: list[Citation]
    retrieved_chunks: list[DocumentChunk] = Field(default_factory=list)
    confidence: float = 0.0
    reasoning: str = ""
    debug: dict[str, Any] | None = None


class CrawlStats(BaseModel):
    discovered: int = 0
    crawled: int = 0
    skipped: int = 0
    stored_chunks: int = 0


class IngestResult(BaseModel):
    docset: str
    root_url: HttpUrl
    canonical_root_url: HttpUrl
    pages_crawled: int
    chunks_indexed: int
    stats: CrawlStats
    logs: list[IngestionLogEntry] = Field(default_factory=list)


class AppStatus(BaseModel):
    indexed_documents: int
    indexed_chunks: int
    latest_sources: list[str]
    embedding_model: str
    llm_model: str
