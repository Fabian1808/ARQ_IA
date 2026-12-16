"""Contratos de reportes generados."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, field_validator

from app.schemas.common import ensure_utc


class ReportRead(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    file_id: uuid.UUID | None = None
    task_id: uuid.UUID | None = None
    report_type: str
    title: str
    available_formats: list[str]
    files: dict[str, str]
    summary: dict[str, Any]
    source: dict[str, Any]
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def _normalize_dates(cls, value: datetime) -> datetime:
        return ensure_utc(value)


class ReportListResponse(BaseModel):
    items: list[ReportRead] = []
    total: int = 0
    limit: int = 20
    offset: int = 0
