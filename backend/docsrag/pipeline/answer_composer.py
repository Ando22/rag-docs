from __future__ import annotations

import json
from typing import Any

from docsrag.core.models import AskResult, CodeBlock
from docsrag.pipeline.models import FilteredCodeExample, IntentAnalysis, SupportValidationResult
from docsrag.providers.base import LLMProvider
from pydantic import ValidationError

REFUSAL_ANSWER = "This question cannot be answered from the indexed documentation."


class AnswerComposer:
    def __init__(self, llm: LLMProvider) -> None:
        self._llm = llm

    def compose(
        self,
        *,
        question: str,
        mode: str,
        intent: IntentAnalysis,
        validation: SupportValidationResult,
        chunks: list[object],
        code_examples: list[FilteredCodeExample],
    ) -> AskResult:
        if not validation.is_supported:
            return AskResult(
                answer=REFUSAL_ANSWER,
                implementation_steps=[],
                confidence=0.0,
                reasoning=validation.reason,
                code_examples=[],
            )

        context = self._build_context(chunks, code_examples)
        prompt = self._build_prompt(question=question, mode=mode, intent=intent, context=context)
        payload = self._llm.answer_question_structured(question=question, context=prompt)
        if payload is None:
            raw = self._llm.answer_question(question=question, context=prompt)
            payload = self._parse_json_payload(raw)
        try:
            result = AskResult(**(payload or {}))
        except ValidationError:
            return AskResult(
                answer=REFUSAL_ANSWER,
                implementation_steps=[],
                confidence=0.0,
                reasoning="LLM response was invalid.",
                code_examples=[],
            )
        if result.answer.strip() == REFUSAL_ANSWER:
            return result
        result.confidence = round(max(validation.support_score, result.confidence), 3)
        if not result.reasoning:
            result.reasoning = validation.reason
        if mode != "implementation":
            result.implementation_steps = []
        result.code_examples = [
            CodeBlock(
                language=example.language,
                code=example.code,
                source_url=example.source_url,
                page_title=example.page_title,
                section_title=example.section_title,
                code_id=example.code_id,
                title=example.title,
                usefulness_score=example.usefulness_score,
            )
            for example in code_examples
        ]
        return result

    @staticmethod
    def _build_prompt(*, question: str, mode: str, intent: IntentAnalysis, context: str) -> str:
        return (
            "You are DocsRAG, a documentation reasoning engine.\n\n"
            "Use only the provided documentation context.\n"
            "Do not invent APIs, steps, URLs, or code.\n"
            "Explain the documentation clearly for a mid-level engineer.\n"
            "First explain what the docs mean in practical terms.\n"
            "Then give concrete implementation steps when the docs support them.\n"
            "Mention code examples only when they directly help answer the question.\n"
            "Do not dump irrelevant or noisy code.\n"
            "If the context does not directly support the requested task, return the refusal payload.\n"
            "Return valid JSON only.\n\n"
            f"MODE: {mode}\n"
            f"PRIMARY INTENT: {intent.primary_intent}\n"
            f"REQUIRES STEPS: {intent.likely_requires_steps}\n"
            f"REQUIRES CODE: {intent.likely_requires_code}\n"
            f"QUESTION: {question}\n\n"
            "JSON SCHEMA\n"
            "{"
            '"answer":"string",'
            '"implementation_steps":["string"],'
            '"confidence":0.0,'
            '"reasoning":"string",'
            '"code_examples":[{"language":"string","title":"string","code":"string","source_url":"string","page_title":"string","section_title":"string"}]'
            "}\n\n"
            "If unsupported, return exactly:\n"
            f'{{"answer":"{REFUSAL_ANSWER}","implementation_steps":[],"confidence":0.0,"reasoning":"The retrieved documentation is related but does not directly answer the question.","code_examples":[]}}\n\n'
            "DOCUMENTATION CONTEXT\n"
            "---------------------\n"
            f"{context}"
        )

    @staticmethod
    def _build_context(chunks: list[object], code_examples: list[FilteredCodeExample]) -> str:
        sections: list[str] = []
        for chunk in chunks[:5]:
            sections.append(
                f"Source: {getattr(chunk, 'page_title', '')}\n"
                f"URL: {getattr(chunk, 'source_url', '')}\n"
                f"Section: {getattr(chunk, 'section_title', '')}\n"
                f"Page type: {getattr(chunk, 'page_type', 'unknown')}\n"
                f"Text:\n{getattr(chunk, 'text', '')}"
            )
        if code_examples:
            sections.append(
                "Selected code examples:\n"
                + "\n\n".join(
                    f"Language: {example.language}\n"
                    f"Title: {example.title or 'Example'}\n"
                    f"Source: {example.page_title} / {example.section_title}\n"
                    f"{example.code}"
                    for example in code_examples
                )
            )
        return "\n\n".join(sections)

    @staticmethod
    def _parse_json_payload(raw: str) -> dict[str, Any] | None:
        raw = raw.strip()
        if not raw:
            return None
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            return None
        return parsed if isinstance(parsed, dict) else None
