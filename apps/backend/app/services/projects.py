"""Casos de uso de proyectos."""

import logging
import shutil
import uuid
from datetime import date

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, InvalidInputError, NotFoundError
from app.models.entities import Project, Task, utcnow
from app.schemas.project import ProjectCreate, ProjectUpdate
from app.services.audit import record_audit_event
from app.services.filters import clean_search, created_range
from app.services.storage import ProjectStorage

logger = logging.getLogger(__name__)

ACTIVE_TASK_STATUSES = ("pending", "running", "cancelling")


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


def _project_manifest(project: Project) -> dict[str, object]:
    return {
        "project_id": str(project.id),
        "name": project.name,
        "description": project.description,
        "disciplines": project.disciplines,
        "status": project.status,
        "created_at": project.created_at.isoformat(),
        "updated_at": project.updated_at.isoformat(),
    }


def update_project(
    db: Session, storage: ProjectStorage, project_id: uuid.UUID, payload: ProjectUpdate
) -> Project:
    """Actualiza metadatos o el estado (active/archived) y el manifiesto."""
    project = get_project(db, project_id)
    updates = payload.model_dump(exclude_unset=True, exclude_none=True)
    if not updates:
        raise InvalidInputError(
            "Debe indicar al menos un campo para actualizar",
            details={"fields": ["name", "description", "disciplines", "status"]},
        )
    previous = {key: getattr(project, key) for key in updates}
    for key, value in updates.items():
        setattr(project, key, value)
    project.updated_at = utcnow()
    try:
        storage.write_manifest(project_id, "project.json", _project_manifest(project))
        record_audit_event(
            db,
            action="project.updated",
            entity_type="project",
            entity_id=str(project_id),
            project_id=project_id,
            details={
                "fields": sorted(updates),
                "status": project.status,
                "previous_status": previous.get("status", project.status),
            },
        )
        db.commit()
    except Exception:
        db.rollback()
        for key, value in previous.items():
            setattr(project, key, value)
        raise
    db.refresh(project)
    logger.info("Proyecto actualizado id=%s campos=%s", project_id, sorted(updates))
    return project


def delete_project(db: Session, storage: ProjectStorage, project_id: uuid.UUID) -> None:
    """Elimina el proyecto, sus datos y su directorio local de almacenamiento."""
    project = get_project(db, project_id)
    active_tasks = (
        db.scalar(
            select(func.count())
            .select_from(Task)
            .where(Task.project_id == project_id, Task.status.in_(ACTIVE_TASK_STATUSES))
        )
        or 0
    )
    if active_tasks:
        raise ConflictError(
            "No se puede eliminar un proyecto con analisis en curso",
            details={"project_id": str(project_id), "active_tasks": active_tasks},
        )
    name = project.name
    record_audit_event(
        db,
        action="project.deleted",
        entity_type="project",
        entity_id=str(project_id),
        project_id=None,
        details={"project_id": str(project_id), "name": name},
    )
    try:
        db.delete(project)
        db.commit()
    except Exception:
        db.rollback()
        raise
    try:
        shutil.rmtree(storage.project_dir(project_id), ignore_errors=False)
    except FileNotFoundError:
        pass
    except OSError:
        logger.warning("No se pudo eliminar el directorio del proyecto %s", project_id)
    logger.info("Proyecto eliminado id=%s", project_id)


def get_project(db: Session, project_id: uuid.UUID) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise NotFoundError("Proyecto no encontrado", details={"project_id": str(project_id)})
    return project


def list_projects(
    db: Session,
    *,
    limit: int,
    offset: int,
    q: str | None = None,
    status: str | None = None,
    created_from: date | None = None,
    created_to: date | None = None,
) -> tuple[list[Project], int]:
    """Lista proyectos con busqueda por nombre/descripcion y filtros opcionales."""
    filters = []
    search = clean_search(q)
    if search:
        filters.append(
            or_(
                Project.name.icontains(search, autoescape=True),
                Project.description.icontains(search, autoescape=True),
            )
        )
    if status:
        filters.append(Project.status == status)
    start, end = created_range(created_from, created_to)
    if start is not None:
        filters.append(Project.created_at >= start)
    if end is not None:
        filters.append(Project.created_at < end)
    total = db.scalar(select(func.count()).select_from(Project).where(*filters)) or 0
    statement = (
        select(Project)
        .where(*filters)
        .order_by(Project.created_at.desc(), Project.id)
        .limit(limit)
        .offset(offset)
    )
    items = list(db.scalars(statement))
    return items, total
