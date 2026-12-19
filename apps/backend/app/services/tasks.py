"""Consultas y aprobacion de tareas."""

import uuid
from collections.abc import Sequence
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError
from app.models.entities import Task, TaskRun, utcnow
from app.schemas.analysis import SummaryInfo, TaskListItem, TaskResponse
from app.services.audit import record_audit_event
from app.services.filters import created_range
from app.services.projects import get_project


def get_task(db: Session, task_id: uuid.UUID) -> Task:
    task = db.get(Task, task_id)
    if task is None:
        raise NotFoundError("Tarea no encontrada", details={"task_id": str(task_id)})
    return task


def list_project_tasks(
    db: Session,
    project_id: uuid.UUID,
    *,
    limit: int,
    offset: int,
    statuses: Sequence[str] | None = None,
    created_from: date | None = None,
    created_to: date | None = None,
) -> tuple[list[TaskListItem], int]:
    """Devuelve las tareas del proyecto, de la mas reciente a la mas antigua."""
    get_project(db, project_id)
    filters = [Task.project_id == project_id]
    if statuses:
        filters.append(Task.status.in_(statuses))
    start, end = created_range(created_from, created_to)
    if start is not None:
        filters.append(Task.created_at >= start)
    if end is not None:
        filters.append(Task.created_at < end)
    total = db.scalar(select(func.count()).select_from(Task).where(*filters)) or 0
    statement = (
        select(Task)
        .where(*filters)
        .order_by(Task.created_at.desc(), Task.id)
        .limit(limit)
        .offset(offset)
    )
    items = [
        TaskListItem(
            task_id=task.id,
            project_id=task.project_id,
            file_id=task.file_id,
            action=task.action,
            status=task.status,
            summary=SummaryInfo.model_validate(task.summary or {}),
            report_id=_task_report_id(task),
            progress=(task.input_data or {}).get("progress"),
            created_at=task.created_at,
            completed_at=task.completed_at,
        )
        for task in db.scalars(statement)
    ]
    return items, total


def _task_report_id(task: Task) -> uuid.UUID | None:
    value = (task.result or {}).get("report_id")
    if not value:
        return None
    try:
        return uuid.UUID(str(value))
    except ValueError:
        return None


def empty_task_payload(task: Task) -> dict[str, object]:
    """Contrato minimo valido para tareas sin resultado completo."""
    return {
        "task_id": str(task.id),
        "project_id": str(task.project_id),
        "file_id": str(task.file_id) if task.file_id else None,
        "agent_id": task.agent_id,
        "action": task.action,
        "status": task.status,
        "execution_mode": task.execution_mode,
        "summary": {
            "detected": 0,
            "valid": 0,
            "open": 0,
            "invalid": 0,
            "warnings": 0,
            "entities_total": 0,
            "layers": 0,
            "texts": 0,
            "blocks_definitions": 0,
            "block_inserts": 0,
        },
        "results": [],
        "inventory": {
            "entity_counts": {},
            "layers": [],
            "texts": [],
            "blocks": {
                "definitions": [],
                "inserts": [],
                "total_insert_entities": 0,
                "modelspace_inserts": 0,
            },
            "dimensions": [],
        },
        "warnings": [],
        "source": None,
        "report_id": None,
        "report_formats": [],
        "progress": (task.input_data or {}).get("progress"),
        "error": task.error,
        "created_at": task.created_at.isoformat(),
        "completed_at": task.completed_at.isoformat() if task.completed_at else None,
    }


def task_to_response(task: Task) -> TaskResponse:
    payload = {**empty_task_payload(task), **(task.result or {})}
    payload["status"] = task.status
    payload["progress"] = (task.input_data or {}).get("progress")
    return TaskResponse.model_validate(payload)


def recover_interrupted_tasks(db: Session) -> int:
    """Marca como fallidas las tareas que quedaron en curso tras un reinicio.

    Las tareas ``pending``/``running``/``cancelling`` viven en la cola en
    proceso; si el proceso muere, al arrancar de nuevo no debe quedar ninguna
    tarea activa eternamente. Devuelve cuantas tareas se recuperaron.
    """
    now = utcnow()
    interrupted = list(
        db.scalars(
            select(Task).where(Task.status.in_(("pending", "running", "cancelling")))
        )
    )
    for task in interrupted:
        task.status = "failed"
        task.error = {
            "code": "interrupted",
            "message": (
                "La tarea se interrumpio porque el servidor se reinicio. "
                "Vuelva a ejecutar el analisis."
            ),
        }
        task.completed_at = now
        task.updated_at = now
        task.result = empty_task_payload(task)
        runs = list(
            db.scalars(
                select(TaskRun).where(
                    TaskRun.task_id == task.id, TaskRun.status == "running"
                )
            )
        )
        for run in runs:
            run.status = "failed"
            run.finished_at = now
            run.details = {**(run.details or {}), "error": "interrupted"}
        record_audit_event(
            db,
            action="task.interrupted",
            entity_type="task",
            entity_id=str(task.id),
            project_id=task.project_id,
            details={"action": task.action},
        )
    if interrupted:
        db.commit()
    return len(interrupted)


def approve_task(db: Session, task_id: uuid.UUID) -> Task:
    """Aprueba una tarea pendiente. No ejecuta escrituras por si sola."""
    task = get_task(db, task_id)
    if task.status != "pending_approval":
        raise ConflictError(
            "La tarea no esta pendiente de aprobacion",
            details={"task_id": str(task.id), "status": task.status},
        )
    task.status = "approved"
    task.updated_at = utcnow()
    record_audit_event(
        db,
        action="task.approved",
        entity_type="task",
        entity_id=str(task.id),
        project_id=task.project_id,
        details={"action": task.action, "agent_id": task.agent_id},
    )
    db.commit()
    db.refresh(task)
    return task
