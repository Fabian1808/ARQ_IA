"""Endpoints de consulta y aprobacion de tareas."""

import uuid
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Query

from app.api.deps import AnalysisRunnerDep, DbSession, Storage
from app.schemas.analysis import TaskListResponse, TaskResponse
from app.schemas.geometry import GeometryPreview
from app.services.analysis import cancel_task, task_response
from app.services.geometry_preview import build_geometry_preview
from app.services.tasks import approve_task, get_task, list_project_tasks

TaskStatus = Literal[
    "pending",
    "running",
    "cancelling",
    "completed",
    "completed_with_warnings",
    "failed",
    "cancelled",
    "pending_approval",
    "approved",
]

router = APIRouter(tags=["tasks"])


@router.get("/tasks/{task_id}", response_model=TaskResponse)
def get_task_endpoint(task_id: uuid.UUID, db: DbSession) -> TaskResponse:
    return task_response(get_task(db, task_id))


@router.get("/tasks/{task_id}/geometry", response_model=GeometryPreview)
def get_task_geometry_endpoint(
    task_id: uuid.UUID, db: DbSession, storage: Storage
) -> GeometryPreview:
    """Vista previa 2D de solo lectura: contornos linealizados, capas y avisos."""
    return build_geometry_preview(db, storage, task_id)


@router.post("/tasks/{task_id}/approve", response_model=TaskResponse)
def approve_task_endpoint(task_id: uuid.UUID, db: DbSession) -> TaskResponse:
    task = approve_task(db, task_id)
    return task_response(task)


@router.post("/tasks/{task_id}/cancel", response_model=TaskResponse)
def cancel_task_endpoint(
    task_id: uuid.UUID, db: DbSession, runner: AnalysisRunnerDep
) -> TaskResponse:
    task = cancel_task(db, task_id, runner)
    return task_response(task)


@router.get("/projects/{project_id}/tasks", response_model=TaskListResponse)
def list_project_tasks_endpoint(
    project_id: uuid.UUID,
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    status: Annotated[list[TaskStatus] | None, Query()] = None,
    created_from: Annotated[date | None, Query()] = None,
    created_to: Annotated[date | None, Query()] = None,
) -> TaskListResponse:
    items, total = list_project_tasks(
        db,
        project_id,
        limit=limit,
        offset=offset,
        statuses=status,
        created_from=created_from,
        created_to=created_to,
    )
    return TaskListResponse(items=items, total=total, limit=limit, offset=offset)
