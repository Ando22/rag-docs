from __future__ import annotations

import json

from docsrag.core.models import CodeBlock
from docsrag.retrieval.retriever import Retriever


class StubEmbeddings:
    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [[0.1, 0.2, 0.3] for _ in texts]


class StubRepository:
    def query(self, embedding: list[float], top_k: int, docset: str | None = None) -> list[dict[str, object]]:
        return [
            {
                "chunk_id": "text-1",
                "text": "Configure the webhook endpoint and verify signatures.",
                "metadata": {
                    "docset": "https://example.com/docs",
                    "chunk_type": "text",
                    "source_url": "https://example.com/docs/webhooks",
                    "canonical_url": "https://example.com/docs/webhooks",
                    "page_title": "Webhooks",
                    "section_title": "Overview",
                    "heading_breadcrumb": "Overview",
                    "chunk_index": 0,
                    "crawl_timestamp": "2026-03-16T00:00:00+00:00",
                    "has_code_blocks": False,
                    "code_block_count": 0,
                    "code_language": "",
                    "code_blocks_json": "[]",
                },
                "distance": 0.05,
            },
            {
                "chunk_id": "code-1",
                "text": "stripe.Webhook.construct_event(payload, sig_header, secret)",
                "metadata": {
                    "docset": "https://example.com/docs",
                    "chunk_type": "code",
                    "source_url": "https://example.com/docs/webhooks",
                    "canonical_url": "https://example.com/docs/webhooks",
                    "page_title": "Webhooks",
                    "section_title": "Python",
                    "heading_breadcrumb": "Python",
                    "chunk_index": 1,
                    "crawl_timestamp": "2026-03-16T00:00:00+00:00",
                    "has_code_blocks": True,
                    "code_block_count": 1,
                    "code_language": "python",
                    "code_blocks_json": '[{"language":"python","code":"stripe.Webhook.construct_event(payload, sig_header, secret)","source_url":"https://example.com/docs/webhooks","page_title":"Webhooks","section_title":"Python"}]',
                },
                "distance": 0.08,
            },
        ]

    def hydrate_code_blocks(self, metadata: dict[str, object]) -> list[object]:
        return [CodeBlock(**item) for item in json.loads(str(metadata["code_blocks_json"]))]


def test_retriever_boosts_code_chunks_for_implementation_queries() -> None:
    retriever = Retriever(StubRepository(), StubEmbeddings())

    chunks = retriever.search(
        question="Implement webhook verification example",
        top_k=2,
        docset="https://example.com/docs",
        mode="implementation",
        language="python",
    )

    assert chunks[0].chunk_type == "code"
    assert chunks[0].code_blocks[0].language == "python"


class LexicalRepository:
    def query(self, embedding: list[float], top_k: int, docset: str | None = None) -> list[dict[str, object]]:
        return [
            {
                "chunk_id": "generic-1",
                "text": "Authenticate requests using bearer tokens.",
                "metadata": {
                    "docset": "https://example.com/docs",
                    "chunk_type": "text",
                    "source_url": "https://example.com/docs/auth",
                    "canonical_url": "https://example.com/docs/auth",
                    "page_title": "Authentication",
                    "section_title": "Overview",
                    "heading_breadcrumb": "Overview",
                    "chunk_index": 0,
                    "crawl_timestamp": "2026-03-16T00:00:00+00:00",
                    "has_code_blocks": False,
                    "code_block_count": 0,
                    "code_language": "",
                    "code_blocks_json": "[]",
                },
                "distance": 0.01,
            },
            {
                "chunk_id": "api-keys-1",
                "text": "Find your secret and publishable API keys in the Dashboard.",
                "metadata": {
                    "docset": "https://example.com/docs",
                    "chunk_type": "text",
                    "source_url": "https://example.com/docs/api-keys",
                    "canonical_url": "https://example.com/docs/api-keys",
                    "page_title": "API keys",
                    "section_title": "Manage keys",
                    "heading_breadcrumb": "Manage keys",
                    "chunk_index": 0,
                    "crawl_timestamp": "2026-03-16T00:00:00+00:00",
                    "has_code_blocks": False,
                    "code_block_count": 0,
                    "code_language": "",
                    "code_blocks_json": "[]",
                },
                "distance": 0.2,
            },
        ]

    def hydrate_code_blocks(self, metadata: dict[str, object]) -> list[object]:
        return []


def test_retriever_boosts_exact_doc_topics_like_api_keys() -> None:
    retriever = Retriever(LexicalRepository(), StubEmbeddings())

    chunks = retriever.search(
        question="how to generate stripe api keys",
        top_k=2,
        docset="https://example.com/docs",
        mode="explain",
    )

    assert chunks[0].page_title == "API keys"
