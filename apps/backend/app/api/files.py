"""Endpoints de consulta, versiones y analisis de archivos."""

import uuid
from typing import Annotated

from fastapi import APIRouter, File, Response, UploadFile, status

from app.api.deps import AnalysisRunnerDep, AppSettings, DbSession, Storage
from app.schemas.analysis import AnalyzeRequest, TaskResponse
from app.schemas.file import (
    FileRead,
    FileVersionListResponse,
)
from app.services.analysis import create_analysis_task, task_response
from app.services.files import (
    delete_file,
    get_file,
    list_file_versions,
    to_file_read,
    upload_file_version,
)

router = APIRouter(prefix="/files", tags=["files"])


@router.get("/{file_id}", response_model=FileRead)
def get_file_endpoint(file_id: uuid.UUID, db: DbSession) -> FileRead:
    return to_file_read(get_file(db, file_id))


@router.get("/{file_id}/versions", response_model=FileVersionListResponse)
def list_file_versions_endpoint(
    file_id: uuid.UUID, db: DbSession
) -> FileVersionListResponse:
    items, total, current_version = list_file_versions(db, file_id)
    return FileVersionListResponse(
        items=items,
        total=total,
        current_version=current_version,
    )


@router.post(
    "/{file_id}/versions",
    response_model=FileRead,
    status_code=status.HTTP_201_CREATED,
)
def upload_file_version_endpoint(
    file_id: uuid.UUID,
    db: DbSession,
    storage: Storage,
    settings: AppSettings,
    file: Annotated[UploadFile, File()],
) -> FileRead:
    record = upload_file_version(db, storage, settings, file_id, file)
    return to_file_read(record)


@router.delete("/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_file_endpoint(file_id: uuid.UUID, db: DbSession, storage: Storage) -> Response:
    delete_file(db, storage, file_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{file_id}/analyze",
    response_model=TaskResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def analyze_file_endpoint(
    file_id: uuid.UUID,
    db: DbSession,
    storage: Storage,
    runner: AnalysisRunnerDep,
    payload: AnalyzeRequest | None = None,
) -> TaskResponse:
    options = payload or AnalyzeRequest()
    task = create_analysis_task(db, storage, file_id, options)
    runner.submit(task.id)
    return task_response(task)
