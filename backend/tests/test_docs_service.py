from __future__ import annotations

from docsrag.core.docs_service import REFUSAL_ANSWER, DocsService
from docsrag.pipeline.models import AskDocsPipelineResult


class StubPipeline:
    def __init__(self, result: AskDocsPipelineResult) -> None:
        self._result = result

    def run(self, **_: object) -> AskDocsPipelineResult:
        return self._result


class StubStorage:
    def get_page(self, docset: str, url: str):  # pragma: no cover
        return None


def test_strict_mode_refuses_low_confidence_answer() -> None:
    service = DocsService(
        pipeline=StubPipeline(
            AskDocsPipelineResult(
                answer="Maybe do this",
                implementation_steps=[],
                confidence=0.4,
                reasoning="Weak support.",
                code_examples=[],
                citations=[],
            )
        ),
        storage=StubStorage(),
        default_top_k=5,
    )

    response = service.ask_docs(
        docset="https://example.com/docs",
        question="Implement webhook verification",
        mode="implementation",
        strict_mode=True,
    )

    assert response.answer == REFUSAL_ANSWER
    assert response.citations == []
    assert response.confidence == 0.0


def test_service_maps_pipeline_payload_into_api_response() -> None:
    service = DocsService(
        pipeline=StubPipeline(
            AskDocsPipelineResult(
                answer="Verify the signature before parsing the event.",
                implementation_steps=["Read the raw body.", "Verify the signature."],
                confidence=0.92,
                reasoning="Direct procedural support.",
                code_examples=[
                    {
                        "language": "python",
                        "code": "event = stripe.Webhook.construct_event(payload, sig_header, secret)",
                        "source_url": "https://example.com/docs/webhooks",
                        "page_title": "Webhooks",
                        "section_title": "Python",
                    }
                ],
                citations=[
                    {
                        "url": "https://example.com/docs/webhooks",
                        "page_title": "Webhooks",
                        "section_title": "Verification",
                        "snippet": "Use the Stripe SDK to verify signatures.",
                    }
                ],
                debug={"chosen_chunks": []},
            )
        ),
        storage=StubStorage(),
        default_top_k=5,
    )

    response = service.ask_docs(
        docset="https://example.com/docs",
        question="Implement Stripe webhook verification",
        mode="implementation",
        language="python",
        debug=True,
    )

    assert response.answer.startswith("Verify the signature")
    assert response.implementation_steps == ["Read the raw body.", "Verify the signature."]
    assert response.code_examples[0].language == "python"
    assert response.reasoning == "Direct procedural support."
    assert response.debug is not None
