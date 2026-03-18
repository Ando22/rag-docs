from __future__ import annotations

import re

from docsrag.pipeline.models import IntentAnalysis, QueryPlan, RerankResult, RetrievedChunk
from docsrag.pipeline.text_utils import normalized_terms

PROCEDURAL_MARKERS = ("steps", "step 1", "to create", "to configure", "dashboard", "set up", "setup", "before you begin")
CONFLICT_TERMS_BY_INTENT = {
    "create": {"protect", "rotate", "restrict", "revoke", "expire", "error"},
    "generate": {"protect", "rotate", "restrict", "revoke", "expire", "error"},
    "setup": {"error", "expired"},
    "configure": {"error", "expired"},
    "implement": {"glossary", "changelog"},
    "verify": {"delete", "rotate"},
    "secure": {"create", "generate"},
}
PROCEDURAL_PAGE_TYPES = {"how_to", "guide"}


class Reranker:
    def rerank(
        self,
        *,
        question: str,
        intent: IntentAnalysis,
        query_plan: QueryPlan,
        candidates: list[RetrievedChunk],
        limit: int,
    ) -> RerankResult:
        question_terms = set(normalized_terms(question))
        noun_phrases = [phrase.lower() for phrase in intent.noun_phrases]
        entities = {entity.lower() for entity in intent.entities}
        expected_page_types = set(query_plan.expected_page_types)
        breakdowns: list[dict[str, object]] = []
        reranked: list[RetrievedChunk] = []

        for chunk in candidates:
            text = chunk.text.lower()
            page_title = (chunk.page_title or "").lower()
            section_title = (chunk.section_title or "").lower()
            base_score = chunk.semantic_score or 0.0
            score = base_score
            signals: list[str] = [f"semantic:{base_score:.3f}"]

            overlap = len(question_terms & set(normalized_terms(" ".join([page_title, section_title, text]))))
            if overlap:
                score += 0.08 * min(overlap, 5)
                signals.append(f"keyword_overlap:+{0.08 * min(overlap, 5):.2f}")

            phrase_hits = sum(1 for phrase in noun_phrases if phrase in text or phrase in page_title or phrase in section_title)
            if phrase_hits:
                score += 0.14 * phrase_hits
                signals.append(f"phrase_overlap:+{0.14 * phrase_hits:.2f}")

            if entities and any(entity in " ".join([page_title, section_title, text]) for entity in entities):
                score += 0.18
                signals.append("entity_match:+0.18")

            if chunk.page_type in expected_page_types:
                score += 0.17
                signals.append("page_type_match:+0.17")
            elif chunk.page_type in {"error_reference", "security", "best_practices"} and intent.primary_intent in {"create", "generate", "setup", "configure", "implement"}:
                score -= 0.16
                signals.append("page_type_mismatch:-0.16")

            procedural_hits = sum(1 for marker in PROCEDURAL_MARKERS if marker in text or marker in section_title)
            if procedural_hits and intent.likely_requires_exact_procedure:
                score += 0.1 * min(procedural_hits, 3)
                signals.append(f"procedural_markers:+{0.1 * min(procedural_hits, 3):.2f}")
            if re.search(r"(^|\n)\d+\.", chunk.text):
                score += 0.12
                signals.append("numbered_steps:+0.12")

            if intent.likely_requires_code and chunk.has_code_blocks:
                score += 0.12
                signals.append("code_blocks:+0.12")

            if intent.primary_intent == "troubleshoot" and chunk.page_type in {"error_reference", "reference", "faq"}:
                score += 0.18
                signals.append("troubleshooting_page:+0.18")
            if intent.primary_intent == "secure" and chunk.page_type in {"security", "best_practices"}:
                score += 0.2
                signals.append("security_page:+0.20")

            conflicts = CONFLICT_TERMS_BY_INTENT.get(intent.primary_intent, set())
            conflict_hits = sum(1 for word in conflicts if word in text or word in page_title or word in section_title)
            if conflict_hits:
                score -= 0.14 * conflict_hits
                signals.append(f"intent_conflict:-{0.14 * conflict_hits:.2f}")

            if len(chunk.text.strip()) < 40:
                score -= 0.12
                signals.append("too_short:-0.12")

            if chunk.page_type in {"overview", "reference"} and intent.likely_requires_exact_procedure and procedural_hits == 0:
                score -= 0.1
                signals.append("weak_procedure:-0.10")

            chunk.rerank_score = round(score, 4)
            reranked.append(chunk)
            breakdowns.append(
                {
                    "chunk_id": chunk.chunk_id,
                    "page_title": chunk.page_title,
                    "section_title": chunk.section_title,
                    "page_type": chunk.page_type,
                    "score": chunk.rerank_score,
                    "signals": signals,
                }
            )

        reranked.sort(key=lambda item: ((item.rerank_score or 0.0), (item.semantic_score or 0.0)), reverse=True)
        breakdowns.sort(key=lambda item: float(item["score"]), reverse=True)
        return RerankResult(chunks=reranked[:limit], scoring_breakdown=breakdowns[:limit])
