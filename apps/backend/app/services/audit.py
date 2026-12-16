"""Registro de eventos de auditoria."""

from typing import Any
from uuid import UUID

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
