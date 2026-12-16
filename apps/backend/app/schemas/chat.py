"""Contratos del asistente IA y de su estado."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator

from app.schemas.common import ensure_utc


class ChatRequest(BaseModel):
    """Pregunta del usuario al asistente."""

    message: str = Field(min_length=1, max_length=8000)
    conversation_id: uuid.UUID | None = None
    task_id: uuid.UUID | None = None
    report_id: uuid.UUID | None = None
    include_analysis_context: bool = True
    history_limit: int = Field(default=6, ge=0, le=20)

    @field_validator("message")
    @classmethod
    def _clean_message(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("El mensaje no puede estar vacio")
        return cleaned

    @model_validator(mode="after")
    def _single_context(self) -> "ChatRequest":
        if self.task_id is not None and self.report_id is not None:
            raise ValueError("Use task_id o report_id, no ambos")
        return self


class ChatContextInfo(BaseModel):
    """Resumen de lo que se envio al modelo (trazabilidad y privacidad)."""

    task_id: uuid.UUID | None = None
    report_id: uuid.UUID | None = None
    file_id: uuid.UUID | None = None
    filename: str | None = None
    units: str | None = None
    summary: dict[str, Any] = Field(default_factory=dict)
    warnings_count: int = 0
    context_chars: int = 0
    truncated: bool = False
    auto_selected: bool = False


class ChatUsage(BaseModel):
    prompt_tokens: int | None = None
    completion_tokens: int | None = None


class ChatResponse(BaseModel):
    conversation_id: uuid.UUID
    reply: str
    provider: str
    model: str
    duration_ms: int
    context: ChatContextInfo
    usage: ChatUsage = Field(default_factory=ChatUsage)
    warnings: list[str] = Field(default_factory=list)
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def _normalize_created_at(cls, value: datetime) -> datetime:
        return ensure_utc(value)


class ChatMessageRead(BaseModel):
    id: uuid.UUID
    conversation_id: uuid.UUID
    role: str
    content: str
    provider: str | None = None
    model: str | None = None
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def _normalize_created_at(cls, value: datetime) -> datetime:
        return ensure_utc(value)


class ChatHistoryResponse(BaseModel):
    items: list[ChatMessageRead] = Field(default_factory=list)
    total: int = 0
    limit: int = 50
    conversation_id: uuid.UUID | None = None


class AIStatus(BaseModel):
    enabled: bool
    provider: str
    base_url: str
    model: str
    available: bool
    model_available: bool
    models: list[str] = Field(default_factory=list)
    think: bool
    external_ai_enabled: bool
    timeout_seconds: float
    error: str | None = None
