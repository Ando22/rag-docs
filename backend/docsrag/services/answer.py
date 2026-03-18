from __future__ import annotations

from docsrag.core.docs_service import DocsService
from docsrag.core.models import AskMode, AskResponse


class AnswerService:
    def __init__(self, docs_service: DocsService) -> None:
        self._docs_service = docs_service

    def ask(
        self,
        docset: str,
        question: str,
        mode: AskMode = "explain",
        language: str | None = None,
        top_k: int | None = None,
        strict_mode: bool = False,
    ) -> AskResponse:
        return self._docs_service.ask_docs(
            docset=docset,
            question=question,
            mode=mode,
            language=language,
            top_k=top_k,
            strict_mode=strict_mode,
        )
