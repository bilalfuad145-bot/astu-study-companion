"""Pydantic schemas for the public API."""
from typing import Literal
from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=8000)


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=3000)
    history: list[ChatMessage] = Field(default_factory=list, max_length=12)
    top_k: int = Field(default=5, ge=1, le=10)


class SourceReference(BaseModel):
    citation: int
    file_id: str
    file_name: str
    page_number: int | None = None
    location: str | None = None
    score: float | None = None
    excerpt: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceReference]
    answer_mode: Literal["gemini", "retrieval-only", "no-results", "small-talk"]


class DocumentRecord(BaseModel):
    file_id: str
    file_name: str
    extension: str
    size_bytes: int
    indexed_at: str
    chunk_count: int

