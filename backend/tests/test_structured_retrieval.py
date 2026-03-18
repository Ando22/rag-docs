from __future__ import annotations

import json

from docsrag.pipeline.code_example_selector import CodeExampleSelector
from docsrag.pipeline.explanation_retriever import ExplanationRetriever
from docsrag.pipeline.intent_analyzer import IntentAnalyzer
from docsrag.pipeline.query_planner import QueryPlanner


class StubEmbeddings:
    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [[0.1, 0.2, 0.3] for _ in texts]


class RetrievalRepository:
    def __init__(self) -> None:
        self.query_calls: list[dict] = []

    def query(self, embedding: list[float], top_k: int, docset: str | None = None, where: dict | None = None):
        self.query_calls.append({"embedding": embedding, "top_k": top_k, "docset": docset, "where": where})
        return [
            {
                "chunk_id": "exp-1",
                "text": "Configure the webhook endpoint and verify signatures before parsing events.",
                "metadata": {
                    "docset": "https://example.com/docs",
                    "chunk_type": "explanation",
                    "source_url": "https://example.com/docs/webhooks",
                    "page_title": "Webhooks",
                    "section_title": "Verification",
                    "heading_breadcrumb": "Webhooks > Verification",
                    "page_type": "how_to",
                    "page_id": "page-1",
                    "section_id": "section-1",
                    "linked_chunk_ids": json.dumps(["code-1"]),
                    "linked_code_ids": json.dumps(["code-1"]),
                    "has_code_examples": True,
                    "code_blocks_json": "[]",
                },
                "distance": 0.05,
            }
        ]

    def hydrate_code_blocks(self, metadata: dict[str, object]) -> list[object]:
        return []


class CodeRepository:
    def get(self, *, docset: str | None = None, where: dict | None = None, limit: int | None = None):
        return [
            {
                "chunk_id": "code-1",
                "text": "event = stripe.Webhook.construct_event(payload, sig_header, secret)\nprint(event['id'])",
                "metadata": {
                    "source_url": "https://example.com/docs/webhooks",
                    "page_title": "Webhooks",
                    "section_title": "Verification",
                    "heading_breadcrumb": "Webhooks > Verification",
                    "code_language": "python",
                    "code_title": "Construct the event",
                    "code_id": "code-1",
                    "code_length": 90,
                    "line_count": 2,
                    "looks_like_config_blob": False,
                    "usefulness_score": 0.9,
                    "section_id": "section-1",
                    "page_id": "page-1",
                },
            },
            {
                "chunk_id": "code-2",
                "text": "platform_api_key_expired",
                "metadata": {
                    "source_url": "https://example.com/docs/errors",
                    "page_title": "Errors",
                    "section_title": "Expired key",
                    "heading_breadcrumb": "Errors",
                    "code_language": "text",
                    "code_title": "Error token",
                    "code_id": "code-2",
                    "code_length": 24,
                    "line_count": 1,
                    "looks_like_config_blob": False,
                    "usefulness_score": 0.0,
                    "section_id": "section-1",
                    "page_id": "page-1",
                },
            },
        ]


def test_explanation_retriever_queries_explanation_chunks_first() -> None:
    repository = RetrievalRepository()
    retriever = ExplanationRetriever(repository, StubEmbeddings())
    analyzer = IntentAnalyzer()
    planner = QueryPlanner()
    intent = analyzer.analyze("implement webhook verification")
    plan = planner.build("implement webhook verification", intent)

    result = retriever.retrieve(
        docset="https://example.com/docs",
        query_plan=plan,
        noun_phrases=intent.noun_phrases,
        top_k=3,
    )

    assert result.candidates[0].chunk_type == "explanation"
    assert all(call["where"] == {"chunk_type": "explanation"} for call in repository.query_calls)


def test_code_selector_curates_linked_examples_for_implementation_questions() -> None:
    selector = CodeExampleSelector(CodeRepository())
    analyzer = IntentAnalyzer()
    intent = analyzer.analyze("implement webhook verification")

    selected, debug = selector.select(
        docset="https://example.com/docs",
        question="implement webhook verification",
        intent=intent,
        explanation_chunks=[
            type(
                "Chunk",
                (),
                {
                    "section_id": "section-1",
                    "page_id": "page-1",
                    "metadata": {"linked_code_ids": json.dumps(["code-1"])},
                    "linked_chunk_ids": ["code-1"],
                },
            )()
        ],
        language="python",
    )

    assert len(selected) == 1
    assert selected[0].code_id == "code-1"
    assert selected[0].title == "Construct the event"
    assert debug["rejected_code_chunks"][0]["reasons"][0] == "error code token only"
