from __future__ import annotations

from typing import Any

from docsrag.pipeline.models import QueryPlan, RetrievalResult, RetrievedChunk
from docsrag.pipeline.page_type import classify_page_type
from docsrag.providers.base import EmbeddingProvider


class ExplanationRetriever:
    def __init__(self, repository: Any, embeddings: EmbeddingProvider, candidate_multiplier: int = 4) -> None:
        self._repository = repository
        self._embeddings = embeddings
        self._candidate_multiplier = candidate_multiplier

    def retrieve(
        self,
        *,
        docset: str,
        query_plan: QueryPlan,
        noun_phrases: list[str],
        top_k: int,
    ) -> RetrievalResult:
        queries = [query_plan.primary_query, *query_plan.expanded_queries, *noun_phrases[:4]]
        candidate_limit = max(top_k * self._candidate_multiplier, 20)
        embeddings = self._embeddings.embed_texts(queries)

        merged: dict[str, RetrievedChunk] = {}
        for query, embedding in zip(queries, embeddings, strict=False):
            results = self._repository.query(
                embedding=embedding,
                top_k=candidate_limit,
                docset=docset,
                where={"chunk_type": "explanation"},
            )
            for result in results:
                chunk = _to_retrieved_chunk(self._repository, result, query=query)
                existing = merged.get(chunk.chunk_id)
                if existing is None or (chunk.semantic_score or 0.0) > (existing.semantic_score or 0.0):
                    merged[chunk.chunk_id] = chunk

        ordered = sorted(
            merged.values(),
            key=lambda item: (item.semantic_score or 0.0, item.has_code_blocks),
            reverse=True,
        )
        return RetrievalResult(candidates=ordered[:candidate_limit])


def _to_retrieved_chunk(repository: Any, result: dict[str, Any], *, query: str) -> RetrievedChunk:
    metadata = dict(result["metadata"])
    breadcrumb = [part.strip() for part in str(metadata.get("heading_breadcrumb", "")).split(">") if part.strip()]
    code_blocks = [block.model_dump(mode="json") for block in repository.hydrate_code_blocks(metadata)]
    semantic_score = max(0.0, 1.0 - float(result.get("distance", 1.0)))
    linked_chunk_ids = _load_json_list(metadata.get("linked_chunk_ids"))
    return RetrievedChunk(
        chunk_id=str(result["chunk_id"]),
        chunk_type=str(metadata.get("chunk_type", "explanation")),
        text=str(result["text"]),
        source_url=str(metadata["source_url"]),
        page_title=metadata.get("page_title"),
        section_title=metadata.get("section_title"),
        breadcrumb=breadcrumb,
        page_type=str(
            metadata.get("page_type")
            or classify_page_type(
                source_url=str(metadata.get("source_url", "")),
                page_title=metadata.get("page_title"),
                section_title=metadata.get("section_title"),
                headings=breadcrumb,
            )
        ),
        has_code_blocks=bool(metadata.get("has_code_examples") or code_blocks),
        code_blocks=code_blocks,
        semantic_score=round(semantic_score, 4),
        page_id=str(metadata.get("page_id") or "") or None,
        section_id=str(metadata.get("section_id") or "") or None,
        linked_chunk_ids=linked_chunk_ids,
        metadata={
            **metadata,
            "matched_query": query,
        },
    )


def _load_json_list(raw: Any) -> list[str]:
    if isinstance(raw, list):
        return [str(item) for item in raw]
    if not raw:
        return []
    import json

    try:
        loaded = json.loads(str(raw))
    except (TypeError, ValueError):
        return []
    return [str(item) for item in loaded] if isinstance(loaded, list) else []
