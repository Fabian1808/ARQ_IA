"""Consultas y aprobacion de tareas."""

import uuid

from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError
from app.models.entities import Task, utcnow
from app.schemas.analysis import TaskResponse
from app.services.audit import record_audit_event


def get_task(db: Session, task_id: uuid.UUID) -> Task:
    task = db.get(Task, task_id)
    if task is None:
        raise NotFoundError("Tarea no encontrada", details={"task_id": str(task_id)})
    return task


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
        "error": task.error,
        "created_at": task.created_at.isoformat(),
        "completed_at": task.completed_at.isoformat() if task.completed_at else None,
    }


def task_to_response(task: Task) -> TaskResponse:
    payload = task.result if task.result else empty_task_payload(task)
    return TaskResponse.model_validate(payload)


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
