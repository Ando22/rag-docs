from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class EmbeddingProvider(ABC):
    @abstractmethod
    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError

    @abstractmethod
    def model_name(self) -> str:
        raise NotImplementedError


class LLMProvider(ABC):
    @abstractmethod
    def answer_question(self, question: str, context: str) -> str:
        raise NotImplementedError

    def answer_question_structured(self, question: str, context: str) -> dict[str, Any] | None:
        return None

    @abstractmethod
    def model_name(self) -> str:
        raise NotImplementedError
