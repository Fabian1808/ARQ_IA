"""Creacion o reutilizacion del proyecto de demostracion con FX-01."""

import io
import logging
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import NotFoundError
from app.models.entities import Project, StoredFile, Task
from app.schemas.analysis import AnalyzeRequest
from app.schemas.project import ProjectCreate
from app.services.analysis import create_analysis_task
from app.services.analysis_jobs import AnalysisJobRunner
from app.services.audit import record_audit_event
from app.services.files import upload_file
from app.services.projects import create_project
from app.services.storage import ProjectStorage

logger = logging.getLogger(__name__)

DEMO_PROJECT_NAME = "Proyecto de ejemplo (FX-01)"
DEMO_PROJECT_DESCRIPTION = (
    "Proyecto de demostracion con un rectangulo cerrado de 5 x 4 m "
    "(20 m2, perimetro 18 m). Sirve para probar el flujo completo sin subir un plano propio."
)
DEMO_PROJECT_DISCIPLINES = ["ARQUITECTURA"]
DEMO_FIXTURE_PATH = (
    Path(__file__).resolve().parents[4] / "tests" / "fixtures" / "dxf" / "fx01_rect_closed_m.dxf"
)
_REUSABLE_TASK_STATUSES = (
    "pending",
    "running",
    "cancelling",
    "completed",
    "completed_with_warnings",
)


def create_demo_project(
    db: Session,
    storage: ProjectStorage,
    settings: Settings,
    runner: AnalysisJobRunner,
    *,
    fixture_path: Path | None = None,
) -> tuple[Project, StoredFile, Task, bool]:
    """Crea o reutiliza el proyecto demo con el fixture DXF FX-01."""
    target_fixture = fixture_path or DEMO_FIXTURE_PATH
    if not target_fixture.is_file():
        raise NotFoundError(
            "No se encontro el plano DXF de ejemplo (FX-01)",
            details={"fixture": target_fixture.name},
        )

    project = db.scalar(
        select(Project)
        .where(Project.name == DEMO_PROJECT_NAME, Project.status == "active")
        .order_by(Project.created_at.desc(), Project.id.asc())
        .limit(1)
    )
    reused = project is not None
    if project is None:
        project = create_project(
            db,
            storage,
            ProjectCreate(
                name=DEMO_PROJECT_NAME,
                description=DEMO_PROJECT_DESCRIPTION,
                disciplines=list(DEMO_PROJECT_DISCIPLINES),
            ),
        )

    raw_bytes = target_fixture.read_bytes()
    upload = UploadFile(file=io.BytesIO(raw_bytes), filename=target_fixture.name)
    record = upload_file(db, storage, settings, project.id, upload)

    task: Task | None = None
    if reused:
        task = db.scalar(
            select(Task)
            .where(
                Task.project_id == project.id,
                Task.file_id == record.id,
                Task.action == "analyze_dxf",
                Task.status.in_(_REUSABLE_TASK_STATUSES),
            )
            .order_by(Task.created_at.desc(), Task.id.desc())
            .limit(1)
        )

    if task is None:
        task = create_analysis_task(db, storage, record.id, AnalyzeRequest())
        runner.submit(task.id)

    record_audit_event(
        db,
        action="project.demo_requested",
        entity_type="project",
        entity_id=str(project.id),
        project_id=project.id,
        details={"reused": reused, "file_id": str(record.id), "task_id": str(task.id)},
    )
    db.commit()
    db.refresh(project)
    db.refresh(record)
    db.refresh(task)
    logger.info(
        "Proyecto de ejemplo %s id=%s file=%s task=%s",
        "reutilizado" if reused else "creado",
        project.id,
        record.id,
        task.id,
    )
    return project, record, task, reused
