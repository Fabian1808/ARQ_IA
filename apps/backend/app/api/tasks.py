"""Endpoints de consulta y aprobacion de tareas."""

import uuid

from fastapi import APIRouter

from app.api.deps import DbSession
from app.schemas.analysis import TaskResponse
from app.services.analysis import task_response
from app.services.tasks import approve_task, get_task

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("/{task_id}", response_model=TaskResponse)
def get_task_endpoint(task_id: uuid.UUID, db: DbSession) -> TaskResponse:
    return task_response(get_task(db, task_id))


@router.post("/{task_id}/approve", response_model=TaskResponse)
def approve_task_endpoint(task_id: uuid.UUID, db: DbSession) -> TaskResponse:
    task = approve_task(db, task_id)
    return task_response(task)
