"""Consultas y archivos de reportes generados."""

import uuid
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError, PathSecurityError
from app.models.entities import Report
from app.schemas.report import ReportRead
from app.services.projects import get_project
from app.services.storage import ProjectStorage


def get_report(db: Session, report_id: uuid.UUID) -> Report:
    report = db.get(Report, report_id)
    if report is None:
        raise NotFoundError("Reporte no encontrado", details={"report_id": str(report_id)})
    return report


def list_project_reports(
    db: Session, project_id: uuid.UUID, *, limit: int, offset: int
) -> tuple[list[Report], int]:
    """Devuelve los reportes del proyecto, del mas reciente al mas antiguo."""
    get_project(db, project_id)
    total = (
        db.scalar(select(func.count()).select_from(Report).where(Report.project_id == project_id))
        or 0
    )
    statement = (
        select(Report)
        .where(Report.project_id == project_id)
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
