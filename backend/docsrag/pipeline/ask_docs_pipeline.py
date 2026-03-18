from __future__ import annotations

from docsrag.core.models import Citation
from docsrag.pipeline.answer_composer import REFUSAL_ANSWER, AnswerComposer
from docsrag.pipeline.code_example_filter import CodeExampleFilter
from docsrag.pipeline.code_example_selector import CodeExampleSelector
from docsrag.pipeline.intent_analyzer import IntentAnalyzer
from docsrag.pipeline.models import AskDocsPipelineResult
from docsrag.pipeline.query_planner import QueryPlanner
from docsrag.pipeline.reranker import Reranker
from docsrag.pipeline.retriever import Retriever
from docsrag.pipeline.support_validator import SupportValidator


class AskDocsPipeline:
    def __init__(
        self,
        *,
        intent_analyzer: IntentAnalyzer,
        query_planner: QueryPlanner,
        retriever: Retriever,
        reranker: Reranker,
        support_validator: SupportValidator,
        code_filter: CodeExampleFilter,
        code_selector: CodeExampleSelector | None,
        answer_composer: AnswerComposer,
    ) -> None:
        self._intent_analyzer = intent_analyzer
        self._query_planner = query_planner
        self._retriever = retriever
        self._reranker = reranker
        self._support_validator = support_validator
        self._code_filter = code_filter
        self._code_selector = code_selector
        self._answer_composer = answer_composer

    def run(
        self,
        *,
        docset: str,
        question: str,
        mode: str,
        language: str | None,
        top_k: int,
        debug: bool = False,
    ) -> AskDocsPipelineResult:
        intent = self._intent_analyzer.analyze(question)
        query_plan = self._query_planner.build(question, intent)
        retrieved = self._retriever.retrieve(
            docset=docset,
            query_plan=query_plan,
            noun_phrases=intent.noun_phrases,
            top_k=max(top_k, 5),
        )
        reranked = self._reranker.rerank(
            question=question,
            intent=intent,
            query_plan=query_plan,
            candidates=retrieved.candidates,
            limit=max(top_k, 5),
        )
        validation = self._support_validator.validate(
            question=question, intent=intent, chunks=reranked.chunks
        )
        supporting_chunks = [
            chunk
            for chunk in reranked.chunks
            if chunk.chunk_id in set(validation.supporting_chunk_ids)
        ] or reranked.chunks[:3]
        if self._code_selector is not None:
            code_examples, code_debug = self._code_selector.select(
                docset=docset,
                question=question,
                intent=intent,
                explanation_chunks=supporting_chunks,
                language=language,
            )
        else:
            fallback_examples, fallback_debug = self._code_filter.filter(
                question=question,
                intent=intent,
                chunks=supporting_chunks,
                language=language,
            )
            code_examples = fallback_examples
            code_debug = {
                "selected_code_chunks": [example.model_dump(mode="json") for example in fallback_examples],
                "rejected_code_chunks": fallback_debug,
            }
        composed = self._answer_composer.compose(
            question=question,
            mode=mode,
            intent=intent,
            validation=validation,
            chunks=supporting_chunks,
            code_examples=code_examples,
        )

        citations = self._build_citations(supporting_chunks if validation.is_supported else [])
        result = AskDocsPipelineResult(
            answer=composed.answer,
            implementation_steps=composed.implementation_steps if mode == "implementation" else [],
            confidence=composed.confidence,
            reasoning=composed.reasoning or validation.reason,
            code_examples=(
                [
                    example.model_dump(mode="json")
                    for example in composed.code_examples
                ]
                if validation.is_supported and composed.answer != REFUSAL_ANSWER
                else []
            ),
            citations=[citation.model_dump(mode="json") for citation in citations],
            debug=(
                {
                    "intent_analysis": intent.model_dump(mode="json"),
                    "query_plan": query_plan.model_dump(mode="json"),
                    "top_rerank_scoring_breakdown": reranked.scoring_breakdown,
                    "support_validation": validation.model_dump(mode="json"),
                    "parsed_section_structure": [
                        {
                            "page_title": chunk.page_title,
                            "section_title": chunk.section_title,
                            "section_id": chunk.section_id,
                            "section_path": chunk.breadcrumb or [],
                        }
                        for chunk in supporting_chunks[:5]
                    ],
                    "chosen_chunks": [
                        chunk.model_dump(mode="json") for chunk in supporting_chunks[:5]
                    ],
                    "chosen_explanation_chunks": [
                        chunk.model_dump(mode="json") for chunk in supporting_chunks[:5]
                    ],
                    "code_example_decisions": code_debug,
                }
                if debug
                else None
            ),
        )
        if not validation.is_supported:
            result.answer = REFUSAL_ANSWER
            result.implementation_steps = []
            result.code_examples = []
            result.citations = []
            result.confidence = 0.0
        return result

    @staticmethod
    def _build_citations(chunks: list[object]) -> list[Citation]:
        citations: list[Citation] = []
        seen: set[tuple[str, str]] = set()
        for chunk in chunks:
            key = (str(getattr(chunk, "source_url", "")), str(getattr(chunk, "section_title", "")))
            if key in seen:
                continue
            seen.add(key)
            citations.append(
                Citation(
                    url=str(getattr(chunk, "source_url")),
                    page_title=str(getattr(chunk, "page_title") or ""),
                    section_title=str(getattr(chunk, "section_title") or ""),
                    snippet=str(getattr(chunk, "text") or "")[:280].strip(),
                )
            )
        return citations
