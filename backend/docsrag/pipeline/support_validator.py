from __future__ import annotations

from docsrag.pipeline.models import IntentAnalysis, SupportValidationResult

PROCEDURAL_PAGE_TYPES = {"how_to", "guide", "api_reference"}
CONCEPTUAL_PAGE_TYPES = {"overview", "guide", "reference", "api_reference"}
TROUBLESHOOT_PAGE_TYPES = {"error_reference", "reference", "faq", "api_reference"}


class SupportValidator:
    def validate(self, *, question: str, intent: IntentAnalysis, chunks: list[object]) -> SupportValidationResult:
        if not chunks:
            return SupportValidationResult(
                is_supported=False,
                support_score=0.0,
                reason="No documentation chunks were retrieved.",
                missing_requirements=["retrieval"],
            )

        top_chunks = chunks[:5]
        supporting: list[str] = []
        score = 0.0
        missing: list[str] = []
        procedural_hits = 0
        title_hits = 0
        useful_page_hits = 0

        for chunk in top_chunks:
            page_text = " ".join(
                part.lower() for part in [chunk.page_title or "", chunk.section_title or "", chunk.text or ""] if part
            )
            page_type = getattr(chunk, "page_type", "unknown")
            rerank_score = float(getattr(chunk, "rerank_score", 0.0) or 0.0)
            if intent.primary_intent in {"explain", "unknown"}:
                allowed_types = CONCEPTUAL_PAGE_TYPES
            elif intent.primary_intent == "troubleshoot":
                allowed_types = TROUBLESHOOT_PAGE_TYPES
            else:
                allowed_types = PROCEDURAL_PAGE_TYPES

            if page_type in allowed_types:
                useful_page_hits += 1
                score += 0.18
            if any(entity.lower() in page_text for entity in intent.entities):
                title_hits += 1
                score += 0.12
            if intent.likely_requires_exact_procedure and any(
                marker in page_text for marker in ("steps", "how to", "dashboard", "set up", "configure", "verify", "create")
            ):
                procedural_hits += 1
                score += 0.2
            score += min(0.16, rerank_score * 0.08)
            if rerank_score >= 0.45:
                supporting.append(chunk.chunk_id)

        if intent.primary_intent == "explain":
            is_supported = useful_page_hits >= 1 and score >= 0.28
        elif intent.primary_intent == "troubleshoot":
            is_supported = useful_page_hits >= 1 and (supporting or title_hits >= 1)
        else:
            if procedural_hits == 0:
                missing.append("direct_procedural_evidence")
            if useful_page_hits == 0:
                missing.append("aligned_page_type")
            if title_hits == 0 and intent.entities:
                missing.append("entity_alignment")
            is_supported = procedural_hits >= 1 and useful_page_hits >= 1 and score >= 0.45

        reason = "Top chunks provide direct support for the question."
        if not is_supported:
            reason = "Retrieved documentation is related but lacks enough direct support for this task."

        return SupportValidationResult(
            is_supported=is_supported,
            support_score=round(min(score, 1.0), 3),
            reason=reason,
            supporting_chunk_ids=supporting[:5],
            missing_requirements=missing,
        )
