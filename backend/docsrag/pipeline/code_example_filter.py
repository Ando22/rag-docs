from __future__ import annotations

import re

from docsrag.pipeline.models import FilteredCodeExample, IntentAnalysis
from docsrag.pipeline.text_utils import normalized_terms

MEANINGLESS_CODE_PATTERNS = [
    re.compile(r"^[a-z]{1,4}_[a-z0-9_]+$"),
    re.compile(r"^[A-Z0-9_]+$"),
]
SECRET_PREFIXES = ("sk_live_", "rk_live_", "sk_test_", "rk_test_")
SUPPRESSED_ERROR_CODES = {"platform_api_key_expired"}


class CodeExampleFilter:
    def filter(
        self,
        *,
        question: str,
        intent: IntentAnalysis,
        chunks: list[object],
        language: str | None = None,
        limit: int = 3,
    ) -> tuple[list[FilteredCodeExample], list[dict[str, str]]]:
        question_terms = set(normalized_terms(question))
        selected: list[FilteredCodeExample] = []
        debug: list[dict[str, str]] = []
        seen: set[tuple[str, str]] = set()

        for chunk in chunks:
            section = (getattr(chunk, "section_title", "") or "").lower()
            text = (getattr(chunk, "text", "") or "").lower()
            for block in getattr(chunk, "code_blocks", []):
                block_language = str(block.get("language", "text")).lower()
                code = str(block.get("code", "")).strip()
                page_title = str(block.get("page_title") or getattr(chunk, "page_title", ""))
                section_title = str(block.get("section_title") or getattr(chunk, "section_title", ""))
                source_url = str(block.get("source_url") or getattr(chunk, "source_url"))
                if language and block_language != language.lower():
                    debug.append({"decision": "excluded", "reason": f"language mismatch: {block_language}", "code": code[:80]})
                    continue
                if self._is_meaningless_fragment(code):
                    debug.append({"decision": "excluded", "reason": "meaningless fragment", "code": code[:80]})
                    continue
                relevance = self._relevance_score(code, section, text, question_terms, intent)
                if relevance < 1:
                    debug.append({"decision": "excluded", "reason": "low relevance", "code": code[:80]})
                    continue
                key = (block_language, code)
                if key in seen:
                    continue
                seen.add(key)
                selected.append(
                    FilteredCodeExample(
                        language=block_language,
                        code=code,
                        source_url=source_url,
                        page_title=page_title,
                        section_title=section_title,
                        title=str(block.get("title") or "") or None,
                        code_id=str(block.get("code_id") or "") or None,
                        usefulness_score=float(block.get("usefulness_score", 0.0) or 0.0),
                        inclusion_reason="Relevant code near supporting procedural text.",
                    )
                )
                debug.append({"decision": "included", "reason": f"relevance={relevance}", "code": code[:80]})
                if len(selected) >= limit:
                    return selected, debug
        return selected, debug

    @staticmethod
    def _is_meaningless_fragment(code: str) -> bool:
        stripped = code.strip()
        lowered = stripped.lower()
        if len(stripped) < 12:
            return True
        if any(lowered.startswith(prefix) for prefix in SECRET_PREFIXES):
            return True
        if lowered in SUPPRESSED_ERROR_CODES:
            return True
        if "\n" not in stripped and len(stripped.split()) <= 2:
            return any(pattern.match(stripped) for pattern in MEANINGLESS_CODE_PATTERNS)
        return False

    @staticmethod
    def _relevance_score(
        code: str,
        section_title: str,
        chunk_text: str,
        question_terms: set[str],
        intent: IntentAnalysis,
    ) -> int:
        code_terms = set(normalized_terms(code))
        shared_terms = len(question_terms & code_terms)
        score = shared_terms
        if intent.likely_requires_code:
            score += 1
        if any(entity.lower() in (section_title + " " + chunk_text) for entity in intent.entities):
            score += 1
        if any(term in section_title for term in ("example", "implementation", "verify", "setup", "configure")):
            score += 1
        return score
