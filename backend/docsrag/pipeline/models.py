from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, HttpUrl


class IntentAnalysis(BaseModel):
    primary_intent: str
    secondary_intents: list[str] = Field(default_factory=list)
    detected_verbs: list[str] = Field(default_factory=list)
    entities: list[str] = Field(default_factory=list)
    noun_phrases: list[str] = Field(default_factory=list)
    likely_requires_steps: bool = False
    likely_requires_code: bool = False
    likely_requires_exact_procedure: bool = False
    confidence: float = 0.0


class QueryPlan(BaseModel):
    original_question: str
    primary_query: str
    expanded_queries: list[str] = Field(default_factory=list)
    boosted_terms: list[str] = Field(default_factory=list)
    negative_terms: list[str] = Field(default_factory=list)
    expected_page_types: list[str] = Field(default_factory=list)
    likely_requires_code: bool = False
    likely_requires_steps: bool = False


class RetrievedChunk(BaseModel):
    chunk_id: str
    chunk_type: str = "explanation"
    text: str
    source_url: HttpUrl
    page_title: str | None = None
    section_title: str | None = None
    breadcrumb: list[str] | None = None
    page_type: str | None = None
    has_code_blocks: bool = False
    code_blocks: list[dict[str, Any]] = Field(default_factory=list)
    semantic_score: float | None = None
    rerank_score: float | None = None
    page_id: str | None = None
    section_id: str | None = None
    linked_chunk_ids: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class RetrievalResult(BaseModel):
    candidates: list[RetrievedChunk] = Field(default_factory=list)


class RerankResult(BaseModel):
    chunks: list[RetrievedChunk] = Field(default_factory=list)
    scoring_breakdown: list[dict[str, Any]] = Field(default_factory=list)


class SupportValidationResult(BaseModel):
    is_supported: bool
    support_score: float
    reason: str
    supporting_chunk_ids: list[str] = Field(default_factory=list)
    missing_requirements: list[str] = Field(default_factory=list)


class FilteredCodeExample(BaseModel):
    language: str
    code: str
    source_url: HttpUrl
    page_title: str
    section_title: str
    title: str | None = None
    code_id: str | None = None
    usefulness_score: float | None = None
    inclusion_reason: str


class AskDocsPipelineResult(BaseModel):
    answer: str
    implementation_steps: list[str] = Field(default_factory=list)
    confidence: float
    reasoning: str
    code_examples: list[dict[str, Any]] = Field(default_factory=list)
    citations: list[dict[str, Any]] = Field(default_factory=list)
    debug: dict[str, Any] | None = None
