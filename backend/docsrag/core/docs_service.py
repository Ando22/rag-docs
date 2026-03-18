from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from docsrag.core.models import AskMode, AskResponse, CodeBlock, DocumentChunk, PageDocument
from docsrag.pipeline.answer_composer import REFUSAL_ANSWER as PIPELINE_REFUSAL_ANSWER
from docsrag.pipeline.ask_docs_pipeline import AskDocsPipeline
from docsrag.repositories.storage import CrawlStorageRepository


REFUSAL_ANSWER = PIPELINE_REFUSAL_ANSWER


class DocsService:
    def __init__(
        self,
        pipeline: AskDocsPipeline,
        storage: CrawlStorageRepository,
        default_top_k: int = 5,
    ) -> None:
        self._pipeline = pipeline
        self._storage = storage
        self._default_top_k = default_top_k

    def get_page(self, docset: str, url: str) -> PageDocument | None:
        return self._storage.get_page(docset, url)

    def ask_docs(
        self,
        docset: str,
        question: str,
        mode: AskMode = "explain",
        language: str | None = None,
        top_k: int | None = None,
        strict_mode: bool = False,
        debug: bool = False,
    ) -> AskResponse:
        result = self._pipeline.run(
            docset=docset,
            question=question,
            mode=mode,
            language=language,
            top_k=top_k or self._default_top_k,
            debug=debug,
        )
        if strict_mode and result.confidence < 0.55:
            return self._refusal([], debug=result.debug)
        return AskResponse(
            answer=result.answer,
            implementation_steps=result.implementation_steps,
            code_examples=[CodeBlock(**item) for item in result.code_examples],
            citations=result.citations,
            retrieved_chunks=[self._to_document_chunk(item, docset) for item in (result.debug or {}).get("chosen_chunks", [])] if debug else [],
            confidence=result.confidence,
            reasoning=result.reasoning,
            debug=result.debug,
        )

    def stream_ask_docs(
        self,
        docset: str,
        question: str,
        mode: AskMode = "explain",
        language: str | None = None,
        top_k: int | None = None,
        strict_mode: bool = False,
        debug: bool = False,
    ) -> Iterator[dict[str, Any]]:
        yield {"type": "status", "message": "Analyzing intent and planning retrieval"}
        response = self.ask_docs(
            docset=docset,
            question=question,
            mode=mode,
            language=language,
            top_k=top_k,
            strict_mode=strict_mode,
            debug=debug,
        )
        if response.answer == REFUSAL_ANSWER:
            yield {"type": "status", "message": "Insufficient documentation support"}
            yield {"type": "result", "data": response.model_dump(mode="json")}
            return
        yield {"type": "status", "message": "Composed answer from validated documentation support"}
        for word in response.answer.split():
            yield {"type": "answer_delta", "delta": f"{word} "}
        yield {"type": "result", "data": response.model_dump(mode="json")}

    @staticmethod
    def _refusal(chunks: list[DocumentChunk], debug: dict[str, Any] | None = None) -> AskResponse:
        return AskResponse(
            answer=REFUSAL_ANSWER,
            implementation_steps=[],
            code_examples=[],
            citations=[],
            retrieved_chunks=chunks,
            confidence=0.0,
            reasoning="Retrieved documentation does not directly support the requested task.",
            debug=debug,
        )

    @staticmethod
    def _to_document_chunk(payload: dict[str, Any], docset: str) -> DocumentChunk:
        code_blocks = [CodeBlock(**item) for item in payload.get("code_blocks", [])]
        return DocumentChunk(
            chunk_id=payload["chunk_id"],
            docset=docset,
            chunk_type=payload.get("chunk_type", "code" if code_blocks else "explanation"),
            text=payload["text"],
            code_blocks=code_blocks,
            source_url=payload["source_url"],
            canonical_url=payload["source_url"],
            page_title=payload.get("page_title") or "",
            section_title=payload.get("section_title") or "",
            heading_breadcrumb=payload.get("breadcrumb") or [],
            chunk_index=int(payload.get("metadata", {}).get("chunk_index", 0)),
            crawl_timestamp=payload.get("metadata", {}).get("crawl_timestamp", "2026-01-01T00:00:00+00:00"),
            retrieval_score=float(payload.get("semantic_score") or payload.get("rerank_score") or 0.0),
            metadata=payload.get("metadata", {}),
            page_id=payload.get("page_id"),
            section_id=payload.get("section_id"),
            linked_chunk_ids=payload.get("linked_chunk_ids", []),
        )
