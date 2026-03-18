from __future__ import annotations

import json
from email import message
from typing import Any

from docsrag.config.settings import Settings
from docsrag.providers.base import EmbeddingProvider, LLMProvider
from openai import OpenAI


class OpenAIEmbeddingProvider(EmbeddingProvider):
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        if settings.embedding_provider != "openai":
            raise ValueError(f"Unsupported embedding provider: {settings.embedding_provider}")
        if not settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required for the OpenAI embedding provider.")
        self._client = OpenAI(api_key=settings.openai_api_key)

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        response = self._client.embeddings.create(
            model=self._settings.openai_embedding_model,
            input=texts,
        )
        return [item.embedding for item in response.data]

    def model_name(self) -> str:
        return self._settings.openai_embedding_model


class OpenAILLMProvider(LLMProvider):
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        if settings.llm_provider != "openai":
            raise ValueError(f"Unsupported LLM provider: {settings.llm_provider}")
        if not settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required for the OpenAI LLM provider.")
        self._client = OpenAI(api_key=settings.openai_api_key)

    def answer_question(self, question: str, context: str) -> str:
        response = self._client.responses.create(
            model=self._settings.openai_llm_model,
            input=context,
        )
        return response.output_text.strip()

    def answer_question_structured(self, question: str, context: str) -> dict[str, Any] | None:
        response = self._client.chat.completions.create(
            model=self._settings.openai_llm_model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You answer only from the provided documentation context. "
                        "Return a single valid JSON object and no other text."
                    ),
                },
                {"role": "user", "content": context},
            ],
            response_format={"type": "json_object"},
        )
        content = response.choices[0].message.content or ""
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError:
            return None
        return parsed if isinstance(parsed, dict) else None

    def model_name(self) -> str:
        return self._settings.openai_llm_model
