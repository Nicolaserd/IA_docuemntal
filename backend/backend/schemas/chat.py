"""Esquemas del chat (con historial)."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

Role = Literal["user", "assistant"]


class ChatMessage(BaseModel):
    role: Role
    text: str = Field(..., min_length=0, max_length=4000)


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(..., min_length=1)
    top_k: int = Field(5, ge=1, le=20)


class SourceHit(BaseModel):
    score: float
    procedure_code: Optional[str]
    procedure_title: Optional[str]
    document_code: Optional[str]
    document_name: Optional[str]
    document_type: Optional[str]
    version: Optional[str]
    source_file: str
    chunk_index: int
    text: str
    url: Optional[str] = None


class ChatResponse(BaseModel):
    reply: str
    hits: list[SourceHit]
    in_domain: bool
    note: Optional[str] = None
