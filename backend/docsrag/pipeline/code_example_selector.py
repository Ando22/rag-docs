from __future__ import annotations

import json
import re
from typing import Any

from docsrag.pipeline.models import FilteredCodeExample, IntentAnalysis, RetrievedChunk
from docsrag.pipeline.text_utils import normalized_terms

SECRET_PREFIXES = ("sk_live_", "rk_live_", "sk_test_", "rk_test_")
SUPPRESSED_ERROR_CODES = {"platform_api_key_expired"}


class CodeExampleSelector:
    def __init__(self, repository: Any) -> None:
        self._repository = repository

    def select(
        self,
        *,
        docset: str,
        question: str,
        intent: IntentAnalysis,
        explanation_chunks: list[RetrievedChunk],
        language: str | None = None,
        limit: int = 3,
    ) -> tuple[list[FilteredCodeExample], dict[str, Any]]:
        relevant_sections = {chunk.section_id for chunk in explanation_chunks if chunk.section_id}
        relevant_pages = {chunk.page_id for chunk in explanation_chunks if chunk.page_id}
        linked_code_ids = {
            code_id
            for chunk in explanation_chunks
            for code_id in _load_json_list(chunk.metadata.get("linked_code_ids")) + chunk.linked_chunk_ids
        }
        filters = {
            "$and": [
                {"chunk_type": "code"},
                {
                    "$or": (
                        ([{"section_id": section_id} for section_id in relevant_sections] if relevant_sections else [])
                        + ([{"page_id": page_id} for page_id in relevant_pages] if relevant_pages else [])
                    )
                },
            ]
        }
        raw_code_chunks = self._repository.get(docset=docset, where=filters if relevant_sections or relevant_pages else {"chunk_type": "code"})

        question_terms = set(normalized_terms(question))
        selected: list[FilteredCodeExample] = []
        rejected: list[dict[str, Any]] = []

        ranked: list[tuple[float, dict[str, Any]]] = []
        for item in raw_code_chunks:
            metadata = dict(item["metadata"])
            code = str(item["text"]).strip()
            reasons = _reject_reasons(code=code, metadata=metadata)
            if language and str(metadata.get("code_language", "")).lower() != language.lower():
                reasons.append("language mismatch")
            relevance = _relevance_score(code=code, question_terms=question_terms, intent=intent, metadata=metadata)
            if not code:
                reasons.append("empty code")
            if relevance <= 0:
                reasons.append("low relevance")
            if reasons:
                rejected.append({"chunk_id": item["chunk_id"], "code": code[:120], "reasons": reasons})
                continue
            score = float(metadata.get("usefulness_score", 0.0)) + relevance
            if str(metadata.get("code_id", "")) in linked_code_ids:
                score += 0.35
            ranked.append((score, item))

        ranked.sort(key=lambda pair: pair[0], reverse=True)
        for score, item in ranked[:limit]:
            metadata = dict(item["metadata"])
            selected.append(
                FilteredCodeExample(
                    language=str(metadata.get("code_language") or "text"),
                    code=str(item["text"]),
                    source_url=str(metadata.get("source_url")),
                    page_title=str(metadata.get("page_title") or ""),
                    section_title=str(metadata.get("section_title") or ""),
                    title=str(metadata.get("code_title") or "") or None,
                    code_id=str(metadata.get("code_id") or "") or None,
                    usefulness_score=float(metadata.get("usefulness_score", 0.0)),
                    inclusion_reason=f"Linked to a supporting explanation section and scored {score:.2f} for relevance/usefulness.",
                )
            )

        return selected, {
            "selected_code_chunks": [example.model_dump(mode="json") for example in selected],
            "rejected_code_chunks": rejected,
        }


def _reject_reasons(*, code: str, metadata: dict[str, Any]) -> list[str]:
    stripped = code.strip()
    lowered = stripped.lower()
    reasons: list[str] = []
    if any(lowered.startswith(prefix) for prefix in SECRET_PREFIXES):
        reasons.append("secret prefix only")
    if lowered in SUPPRESSED_ERROR_CODES:
        reasons.append("error code token only")
    if int(metadata.get("code_length", 0) or 0) < 12:
        reasons.append("too short")
    if int(metadata.get("line_count", 0) or 0) <= 1 and len(stripped.split()) <= 2 and re.fullmatch(r"[\w.-]+", stripped):
        reasons.append("identifier or token only")
    if bool(metadata.get("looks_like_config_blob")) and float(metadata.get("usefulness_score", 0.0)) < 0.55:
        reasons.append("config blob without enough value")
    return reasons


def _relevance_score(*, code: str, question_terms: set[str], intent: IntentAnalysis, metadata: dict[str, Any]) -> float:
    section_text = " ".join(
        str(part).lower()
        for part in [
            metadata.get("page_title", ""),
            metadata.get("section_title", ""),
            metadata.get("heading_breadcrumb", ""),
            metadata.get("code_title", ""),
        ]
    )
    code_terms = set(normalized_terms(code))
    score = 0.0
    shared_terms = len(question_terms & code_terms)
    score += shared_terms * 0.15
    if any(entity.lower() in section_text for entity in intent.entities):
        score += 0.35
    if intent.likely_requires_code:
        score += 0.2
    if any(marker in section_text for marker in ("example", "implementation", "setup", "configure", "verify")):
        score += 0.2
    return score


def _load_json_list(raw: Any) -> list[str]:
    if isinstance(raw, list):
        return [str(item) for item in raw]
    if not raw:
        return []
    try:
        loaded = json.loads(str(raw))
    except (TypeError, ValueError):
        return []
    return [str(item) for item in loaded] if isinstance(loaded, list) else []
