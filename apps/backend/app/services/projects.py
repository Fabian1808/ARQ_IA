"""Casos de uso de proyectos."""

import logging
import shutil
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.models.entities import Project, utcnow
from app.schemas.project import ProjectCreate
from app.services.audit import record_audit_event
from app.services.storage import ProjectStorage

logger = logging.getLogger(__name__)


def create_project(db: Session, storage: ProjectStorage, payload: ProjectCreate) -> Project:
    """Crea el proyecto, su estructura de carpetas y su manifiesto inicial."""
    project_id = uuid.uuid4()
    now = utcnow()
    project = Project(
        id=project_id,
        name=payload.name,
        description=payload.description,
        disciplines=payload.disciplines,
        status="active",
        created_at=now,
        updated_at=now,
    )

    storage.create_project_structure(project_id)
    storage.write_manifest(
        project_id,
        "project.json",
        {
            "project_id": str(project_id),
            "name": project.name,
            "description": project.description,
            "disciplines": project.disciplines,
            "status": project.status,
            "created_at": now.isoformat(),
        },
    )
    db.add(project)
    try:
        db.flush()  # respeta la FK de audit_events antes de insertar el evento
        record_audit_event(
            db,
            action="project.created",
            entity_type="project",
            entity_id=str(project_id),
            project_id=project_id,
            details={"name": project.name},
        )
        db.commit()
    except Exception:
        db.rollback()
        shutil.rmtree(storage.project_dir(project_id), ignore_errors=True)
        raise
    db.refresh(project)
    logger.info("Proyecto creado id=%s", project_id)
    return project


def get_project(db: Session, project_id: uuid.UUID) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise NotFoundError("Proyecto no encontrado", details={"project_id": str(project_id)})
    return project


def list_projects(db: Session, *, limit: int, offset: int) -> tuple[list[Project], int]:
    total = db.scalar(select(func.count()).select_from(Project)) or 0
    statement = (
        select(Project)
        .order_by(Project.created_at.desc(), Project.id)
        .limit(limit)
        .offset(offset)
    )
    items = list(db.scalars(statement))
    return items, total
