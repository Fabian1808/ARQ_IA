"""Contratos de archivos y versiones."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_validator

from app.schemas.common import ensure_utc


class FileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    filename: str
    extension: str
    media_type: str
    size_bytes: int
    sha256: str
    version: int
    status: str
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def _normalize_dates(cls, value: datetime) -> datetime:
        return ensure_utc(value)


class FileListResponse(BaseModel):
    items: list[FileRead]
    total: int
