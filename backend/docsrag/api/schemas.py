from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, HttpUrl


class IngestRequest(BaseModel):
    url: HttpUrl


class AskRequest(BaseModel):
    docset: str = Field(min_length=1)
    question: str = Field(min_length=3)
    mode: Literal["explain", "implementation"] = "explain"
    language: str | None = None
    top_k: int | None = Field(default=None, ge=1, le=20)
    strict_mode: bool = False
    debug: bool = False


class ResetResponse(BaseModel):
    ok: bool = True
