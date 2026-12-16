"""Endpoints de consulta de archivos."""

import uuid

from fastapi import APIRouter, status

from app.api.deps import AppSettings, DbSession, Storage
from app.schemas.analysis import AnalyzeRequest, TaskResponse
from app.schemas.file import FileRead
from app.services.analysis import analyze_file, task_response
from app.services.files import get_file, to_file_read

router = APIRouter(prefix="/files", tags=["files"])


@router.get("/{file_id}", response_model=FileRead)
def get_file_endpoint(file_id: uuid.UUID, db: DbSession) -> FileRead:
    return to_file_read(get_file(db, file_id))


@router.post(
    "/{file_id}/analyze",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
)
def analyze_file_endpoint(
    file_id: uuid.UUID,
    db: DbSession,
    storage: Storage,
    settings: AppSettings,
    payload: AnalyzeRequest | None = None,
) -> TaskResponse:
    options = payload or AnalyzeRequest()
    task = analyze_file(db, storage, file_id, options, settings)
    return task_response(task)
