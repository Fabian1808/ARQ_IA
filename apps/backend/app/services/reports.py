"""Consultas, archivos y eliminacion de reportes generados."""

import logging
import uuid
from datetime import date
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError, PathSecurityError
from app.models.entities import Report, Task
from app.schemas.report import ReportRead
from app.services.audit import record_audit_event
from app.services.filters import clean_search, created_range
from app.services.projects import get_project
from app.services.storage import ProjectStorage

logger = logging.getLogger(__name__)


def get_report(db: Session, report_id: uuid.UUID) -> Report:
    report = db.get(Report, report_id)
    if report is None:
        raise NotFoundError("Reporte no encontrado", details={"report_id": str(report_id)})
    return report


def list_project_reports(
    db: Session,
    project_id: uuid.UUID,
    *,
    limit: int,
    offset: int,
    q: str | None = None,
    created_from: date | None = None,
    created_to: date | None = None,
) -> tuple[list[Report], int]:
    """Devuelve los reportes del proyecto, del mas reciente al mas antiguo."""
    get_project(db, project_id)
    filters = [Report.project_id == project_id]
    search = clean_search(q)
    if search:
        filters.append(Report.title.icontains(search, autoescape=True))
    start, end = created_range(created_from, created_to)
    if start is not None:
        filters.append(Report.created_at >= start)
    if end is not None:
        filters.append(Report.created_at < end)
    total = db.scalar(select(func.count()).select_from(Report).where(*filters)) or 0
    statement = (
        select(Report)
        .where(*filters)
        .order_by(Report.created_at.desc(), Report.id)
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(statement)), total


def available_formats(report: Report) -> list[str]:
    formats = ["json"]
    if report.csv_path:
        formats.append("csv")
    if report.xlsx_path:
        formats.append("xlsx")
    return formats


def report_to_read(report: Report) -> ReportRead:
    formats = available_formats(report)
    files = {fmt: f"/api/v1/reports/{report.id}/download?format={fmt}" for fmt in formats}
    metadata = report.report_metadata or {}
    return ReportRead(
        id=report.id,
        project_id=report.project_id,
        file_id=report.file_id,
        task_id=report.task_id,
        report_type=report.report_type,
        title=report.title,
        available_formats=formats,
        files=files,
        summary=dict(metadata.get("summary") or {}),
        source=dict(metadata.get("source") or {}),
        created_at=report.created_at,
    )


def delete_report(db: Session, storage: ProjectStorage, report_id: uuid.UUID) -> None:
    """Elimina un reporte, limpia la referencia en su tarea y borra sus archivos."""
    report = get_report(db, report_id)
    project_id = report.project_id
    task_id = report.task_id
    title = report.title
    relative_paths = [
        path for path in (report.json_path, report.csv_path, report.xlsx_path) if path
    ]
    record_audit_event(
        db,
        action="report.deleted",
        entity_type="report",
        entity_id=str(report_id),
        project_id=project_id,
        details={"title": title, "task_id": str(task_id) if task_id else None},
    )
    try:
        if task_id is not None:
            task = db.get(Task, task_id)
            if task is not None and isinstance(task.result, dict):
                updated_result = dict(task.result)
                if updated_result.get("report_id") == str(report_id):
                    updated_result["report_id"] = None
                    updated_result["report_formats"] = []
                    task.result = updated_result
        db.delete(report)
        db.commit()
    except Exception:
        db.rollback()
        raise

    project_dir = storage.project_dir(project_id)
    for relative in relative_paths:
        candidate = (project_dir / relative).resolve()
        if not candidate.is_relative_to(project_dir):
            logger.warning("Ruta de reporte fuera del proyecto ignorada: %s", relative)
            continue
        try:
            candidate.unlink(missing_ok=True)
        except OSError:
            logger.warning("No se pudo eliminar el archivo de reporte %s", candidate)
    logger.info("Reporte eliminado id=%s proyecto=%s", report_id, project_id)


def report_file_path(
    storage: ProjectStorage, report: Report, file_format: str
) -> tuple[Path, str]:
    relative = {
        "json": report.json_path,
        "csv": report.csv_path,
        "xlsx": report.xlsx_path,
    }.get(file_format)
    if not relative:
        raise NotFoundError(
            "Formato de reporte no disponible",
            details={"report_id": str(report.id), "format": file_format},
        )

    project_dir = storage.project_dir(report.project_id)
    path = (project_dir / relative).resolve()
    if not path.is_relative_to(project_dir):
        raise PathSecurityError("Ruta de reporte fuera del directorio del proyecto")
    if not path.is_file():
        raise NotFoundError(
            "Archivo de reporte no encontrado",
            details={"report_id": str(report.id), "format": file_format},
        )
    return path, path.name
