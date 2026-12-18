"""Registro y consulta de eventos de auditoria."""

from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.entities import AuditEvent


def record_audit_event(
    db: Session,
    *,
    action: str,
    entity_type: str,
    entity_id: str,
    project_id: UUID | None = None,
    actor: str = "local_user",
    details: dict[str, Any] | None = None,
) -> AuditEvent:
    """Agrega un evento de auditoria a la sesion actual (sin commit)."""
    event = AuditEvent(
        project_id=project_id,
        actor=actor,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details or {},
    )
    db.add(event)
    return event


def list_project_audit(
    db: Session,
    project_id: UUID,
    *,
    action: str | None = None,
    entity_type: str | None = None,
    limit: int,
    offset: int,
) -> tuple[list[AuditEvent], int]:
    """Devuelve eventos de auditoria del proyecto, del mas reciente al mas antiguo."""
    from app.services.projects import get_project

    get_project(db, project_id)
    filters = [AuditEvent.project_id == project_id]
    if action:
        filters.append(AuditEvent.action == action)
    if entity_type:
        filters.append(AuditEvent.entity_type == entity_type)
    total = db.scalar(select(func.count()).select_from(AuditEvent).where(*filters)) or 0
    statement = (
        select(AuditEvent)
        .where(*filters)
        .order_by(AuditEvent.created_at.desc(), AuditEvent.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(statement)), total
