from __future__ import annotations

from docsrag.pipeline.answer_composer import REFUSAL_ANSWER
from docsrag.pipeline.ask_docs_pipeline import AskDocsPipeline
from docsrag.pipeline.code_example_filter import CodeExampleFilter
from docsrag.pipeline.intent_analyzer import IntentAnalyzer
from docsrag.pipeline.models import RetrievedChunk
from docsrag.pipeline.query_planner import QueryPlanner
from docsrag.pipeline.reranker import Reranker
from docsrag.pipeline.support_validator import SupportValidator


class StubRetriever:
    def __init__(self, chunks: list[RetrievedChunk]) -> None:
        self._chunks = chunks

    def retrieve(self, **_: object):
        from docsrag.pipeline.models import RetrievalResult

        return RetrievalResult(candidates=self._chunks)


class StubCodeSelector:
    def __init__(self, examples: list[dict] | None = None) -> None:
        self.examples = examples or []

    def select(self, **_: object):
        from docsrag.pipeline.models import FilteredCodeExample

        return (
            [FilteredCodeExample(**example) for example in self.examples],
            {"selected_code_chunks": self.examples, "rejected_code_chunks": []},
        )


class StubComposer:
    def compose(self, *, validation, code_examples, **_: object):
        from docsrag.core.models import AskResult, CodeBlock

        if not validation.is_supported:
            return AskResult(answer=REFUSAL_ANSWER, implementation_steps=[], confidence=0.0, reasoning=validation.reason)
        return AskResult(
            answer="Use the documented implementation steps.",
            implementation_steps=["Open the dashboard.", "Create the key."],
            confidence=validation.support_score,
            reasoning=validation.reason,
            code_examples=[
                CodeBlock(
                    language=example.language,
                    code=example.code,
                    source_url=example.source_url,
                    page_title=example.page_title,
                    section_title=example.section_title,
                    title=example.title,
                    code_id=example.code_id,
                    usefulness_score=example.usefulness_score,
                )
                for example in code_examples
            ],
        )


def make_chunk(
    *,
    chunk_id: str,
    text: str,
    page_title: str,
    section_title: str,
    page_type: str,
    score: float,
    chunk_type: str = "explanation",
    section_id: str = "section-1",
    page_id: str = "page-1",
    linked_code_ids: list[str] | None = None,
    code_blocks: list[dict] | None = None,
) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=chunk_id,
        chunk_type=chunk_type,
        text=text,
        source_url="https://example.com/docs/page",
        page_title=page_title,
        section_title=section_title,
        breadcrumb=[section_title],
        page_type=page_type,
        has_code_blocks=bool(linked_code_ids or code_blocks),
        code_blocks=code_blocks or [],
        semantic_score=score,
        page_id=page_id,
        section_id=section_id,
        linked_chunk_ids=linked_code_ids or [],
        metadata={
            "chunk_index": 0,
            "crawl_timestamp": "2026-03-16T00:00:00+00:00",
            "linked_code_ids": linked_code_ids or [],
        },
    )


def test_reranker_prioritizes_creation_chunks_over_security_or_error_pages() -> None:
    analyzer = IntentAnalyzer()
    planner = QueryPlanner()
    reranker = Reranker()
    intent = analyzer.analyze("how to generate stripe api keys")
    plan = planner.build("how to generate stripe api keys", intent)
    result = reranker.rerank(
        question="how to generate stripe api keys",
        intent=intent,
        query_plan=plan,
        candidates=[
            make_chunk(
                chunk_id="create",
                text="To create API keys, open the Stripe Dashboard and click Create secret key.",
                page_title="API keys",
                section_title="Create keys",
                page_type="how_to",
                score=0.60,
            ),
            make_chunk(
                chunk_id="protect",
                text="Protect your secret keys and never expose them in client apps.",
                page_title="Protect secret keys",
                section_title="Security",
                page_type="security",
                score=0.66,
            ),
            make_chunk(
                chunk_id="error",
                text="platform_api_key_expired means the API key is no longer valid.",
                page_title="Error codes",
                section_title="platform_api_key_expired",
                page_type="error_reference",
                score=0.65,
            ),
        ],
        limit=3,
    )

    assert result.chunks[0].chunk_id == "create"


def test_code_filter_excludes_fragments_and_keeps_relevant_code() -> None:
    analyzer = IntentAnalyzer()
    filter_ = CodeExampleFilter()
    intent = analyzer.analyze("implement stripe webhook verification")

    examples, debug = filter_.filter(
        question="implement stripe webhook verification",
        intent=intent,
        chunks=[
            make_chunk(
                chunk_id="code",
                text="Verify the Stripe signature before parsing the webhook event.",
                page_title="Webhooks",
                section_title="Verification example",
                page_type="how_to",
                score=0.8,
                code_blocks=[
                    {"language": "text", "code": "sk_live_", "source_url": "https://example.com/docs/page", "page_title": "Keys", "section_title": "Prefixes"},
                    {
                        "language": "python",
                        "code": "event = stripe.Webhook.construct_event(payload, sig_header, endpoint_secret)\nprint(event['id'])",
                        "source_url": "https://example.com/docs/page",
                        "page_title": "Webhooks",
                        "section_title": "Verification example",
                        "title": "Verify signatures",
                        "usefulness_score": 0.8,
                    },
                ],
            )
        ],
    )

    assert len(examples) == 1
    assert examples[0].language == "python"
    assert any(entry["reason"] == "meaningless fragment" for entry in debug)


def test_pipeline_prefers_explanations_and_selects_curated_code() -> None:
    pipeline = AskDocsPipeline(
        intent_analyzer=IntentAnalyzer(),
        query_planner=QueryPlanner(),
        retriever=StubRetriever(
            [
                make_chunk(
                    chunk_id="supported",
                    text="To configure FastAPI background tasks, add the BackgroundTasks parameter and schedule the task in the route handler.\n1. Import BackgroundTasks.\n2. Add it to the route.\n3. Call add_task.",
                    page_title="Background Tasks",
                    section_title="How to use BackgroundTasks",
                    page_type="how_to",
                    score=0.78,
                    linked_code_ids=["code-1"],
                ),
                make_chunk(
                    chunk_id="secondary",
                    text="Background tasks run after sending the response.",
                    page_title="Background Tasks",
                    section_title="Overview",
                    page_type="overview",
                    score=0.62,
                    linked_code_ids=["code-2"],
                ),
            ]
        ),
        reranker=Reranker(),
        support_validator=SupportValidator(),
        code_filter=CodeExampleFilter(),
        code_selector=StubCodeSelector(
            examples=[
                {
                    "language": "python",
                    "code": "from fastapi import BackgroundTasks\n\n@app.post('/send')\ndef send(background_tasks: BackgroundTasks):\n    background_tasks.add_task(write_notification)\n",
                    "source_url": "https://example.com/docs/page",
                    "page_title": "Background Tasks",
                    "section_title": "How to use BackgroundTasks",
                    "title": "Queue a background task",
                    "code_id": "code-1",
                    "usefulness_score": 0.9,
                    "inclusion_reason": "linked",
                }
            ]
        ),
        answer_composer=StubComposer(),
    )

    result = pipeline.run(
        docset="https://example.com/docs",
        question="configure fastapi background tasks",
        mode="implementation",
        language="python",
        top_k=5,
        debug=True,
    )

    assert result.answer != REFUSAL_ANSWER
    assert result.implementation_steps
    assert result.code_examples[0]["title"] == "Queue a background task"
    assert result.debug is not None
    assert result.debug["chosen_explanation_chunks"][0]["chunk_type"] == "explanation"
    assert result.debug["code_example_decisions"]["selected_code_chunks"][0]["code_id"] == "code-1"
