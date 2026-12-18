"""Endpoints de consulta de archivos."""

import uuid

from fastapi import APIRouter, Response, status

from app.api.deps import AnalysisRunnerDep, DbSession, Storage
from app.schemas.analysis import AnalyzeRequest, TaskResponse
from app.schemas.file import FileRead
from app.services.analysis import create_analysis_task, task_response
from app.services.files import delete_file, get_file, to_file_read

router = APIRouter(prefix="/files", tags=["files"])


@router.get("/{file_id}", response_model=FileRead)
def get_file_endpoint(file_id: uuid.UUID, db: DbSession) -> FileRead:
    return to_file_read(get_file(db, file_id))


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
