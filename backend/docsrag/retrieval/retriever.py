from __future__ import annotations

import re
from typing import Any

from docsrag.core.models import AskMode, DocumentChunk
from docsrag.providers.base import EmbeddingProvider

IMPLEMENTATION_TRIGGERS = ("implement", "example", "sample code", "how to", "setup", "verify", "integration")
STOPWORDS = {
    "a",
    "an",
    "and",
    "api",
    "be",
    "can",
    "do",
    "for",
    "generate",
    "get",
    "how",
    "i",
    "is",
    "keys",
    "me",
    "of",
    "or",
    "show",
    "tell",
    "the",
    "to",
    "what",
}


class Retriever:
    def __init__(self, repository: Any, embeddings: EmbeddingProvider) -> None:
        self._repository = repository
        self._embeddings = embeddings

    def search(
        self,
        question: str,
        top_k: int,
        docset: str | None = None,
        mode: AskMode = "explain",
        language: str | None = None,
    ) -> list[DocumentChunk]:
        embedding = self._embeddings.embed_texts([question])[0]
        results = self._repository.query(embedding=embedding, top_k=max(top_k * 3, top_k), docset=docset)
        chunks: list[DocumentChunk] = []
        lowered_question = question.lower()
        query_terms = self._query_terms(question)
        prefer_code = mode == "implementation" or any(trigger in question.lower() for trigger in IMPLEMENTATION_TRIGGERS)

        for result in results:
            metadata = result["metadata"]
            breadcrumb = metadata.get("heading_breadcrumb", "")
            code_blocks = self._repository.hydrate_code_blocks(metadata)
            chunk_type = "explanation" if metadata.get("chunk_type") in {None, "", "text"} else metadata.get("chunk_type")
            score = max(0.0, 1.0 - float(result.get("distance", 1.0)))
            score += self._lexical_boost(
                query_terms=query_terms,
                question=lowered_question,
                text=result["text"],
                metadata=metadata,
            )
            if prefer_code and code_blocks:
                score += 0.2
            if metadata.get("chunk_type") == "code":
                score += 0.1
            if language and any(block.language.lower() == language.lower() for block in code_blocks):
                score += 0.1
            chunks.append(
                DocumentChunk(
                    chunk_id=result["chunk_id"],
                    docset=metadata["docset"],
                    chunk_type=chunk_type,
                    text=result["text"],
                    code_blocks=code_blocks,
                    source_url=metadata["source_url"],
                    canonical_url=metadata["canonical_url"],
                    page_title=metadata["page_title"],
                    section_title=metadata["section_title"],
                    heading_breadcrumb=[part.strip() for part in breadcrumb.split(">") if part.strip()],
                    chunk_index=int(metadata["chunk_index"]),
                    crawl_timestamp=metadata["crawl_timestamp"],
                    retrieval_score=score,
                    metadata={
                        "has_code_blocks": metadata.get("has_code_blocks", False),
                        "code_block_count": metadata.get("code_block_count", 0),
                        "code_language": metadata.get("code_language", ""),
                    },
                )
            )
        return sorted(chunks, key=lambda chunk: chunk.retrieval_score, reverse=True)[:top_k]

    @staticmethod
    def _query_terms(question: str) -> set[str]:
        return {
            term
            for term in re.findall(r"[a-z0-9]+", question.lower())
            if len(term) > 2 and term not in STOPWORDS
        }

    @staticmethod
    def _lexical_boost(
        *,
        query_terms: set[str],
        question: str,
        text: str,
        metadata: dict[str, Any],
    ) -> float:
        if not query_terms:
            return 0.0

        page_title = str(metadata.get("page_title", "")).lower()
        section_title = str(metadata.get("section_title", "")).lower()
        breadcrumb = str(metadata.get("heading_breadcrumb", "")).lower()
        document_text = text.lower()

        score = 0.0
        if "api key" in question or "api keys" in question:
            if "api key" in page_title or "api keys" in page_title:
                score += 0.45
            if "api key" in section_title or "api keys" in section_title:
                score += 0.25
            if "api key" in document_text or "api keys" in document_text:
                score += 0.15

        for term in query_terms:
            if term in page_title:
                score += 0.16
            if term in section_title:
                score += 0.1
            if term in breadcrumb:
                score += 0.06
            if term in document_text:
                score += 0.03
        return score
