"""Politica de retencion y limpieza controlada de analisis y reportes antiguos.

Reglas:
- Solo se consideran tareas de analisis en estado terminal y reportes asociados.
- Siempre se conservan los ultimos ``keep_latest`` analisis por archivo (o por
  proyecto si la tarea no tiene archivo), aunque superen la antiguedad.
- Los originales (``originals/``), manifiestos, proyectos, archivos y el chat
  no se eliminan.
- La planificacion (``plan_cleanup``) no modifica nada; la ejecucion
  (``apply_cleanup``) borra registros, archivos de reporte/exportacion y
  archivos huerfanos antiguos, y registra auditoria ``retention.cleanup``.
"""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.entities import ChatMessage, Report, Task
from app.services.audit import record_audit_event
from app.services.storage import ProjectStorage

logger = logging.getLogger(__name__)

TERMINAL_TASK_STATUSES = ("completed", "completed_with_warnings", "failed", "cancelled")
REPORT_KINDS = ("reports", "exports")
REPORT_SUFFIXES = {".json", ".csv", ".xlsx"}
TEMP_UPLOAD_PREFIX = ".upload-"
TEMP_UPLOAD_SUFFIX = ".tmp"


def _as_utc(value: datetime | None) -> datetime:
    if value is None:
        return datetime.min.replace(tzinfo=UTC)
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


@dataclass(frozen=True)
class PlannedFile:
    """Archivo que la limpieza eliminaria (ruta relativa al proyecto)."""

    project_id: uuid.UUID
    relative_path: str
    size_bytes: int


@dataclass(frozen=True)
class CleanupPlan:
    """Resultado de planificar una limpieza sin ejecutarla."""

    cutoff: datetime
    older_than_days: int
    keep_latest: int
    task_ids: list[uuid.UUID] = field(default_factory=list)
    report_ids: list[uuid.UUID] = field(default_factory=list)
    files: list[PlannedFile] = field(default_factory=list)
    orphan_files: list[PlannedFile] = field(default_factory=list)

    @property
    def total_files(self) -> int:
        return len(self.files) + len(self.orphan_files)

    @property
    def total_bytes(self) -> int:
        return sum(item.size_bytes for item in self.files) + sum(
            item.size_bytes for item in self.orphan_files
        )

    def as_dict(self) -> dict[str, Any]:
        return {
            "cutoff": self.cutoff.isoformat(),
            "older_than_days": self.older_than_days,
            "keep_latest": self.keep_latest,
            "tasks": len(self.task_ids),
            "reports": len(self.report_ids),
            "files": len(self.files),
            "orphan_files": len(self.orphan_files),
            "total_files": self.total_files,
            "total_bytes": self.total_bytes,
            "task_ids": [str(task_id) for task_id in self.task_ids],
            "report_ids": [str(report_id) for report_id in self.report_ids],
        }


def _resolve_project_file(
    storage: ProjectStorage, project_id: uuid.UUID, relative_path: str
) -> Path | None:
    """Resuelve una ruta relativa confinada al proyecto (solo reports/exports/working)."""
    parts = relative_path.split("/")
    if len(parts) != 2:
        return None
    kind, filename = parts
    if kind not in {"reports", "exports", "working"}:
        return None
    try:
        return storage.project_path(project_id, kind, filename)
    except Exception:  # noqa: BLE001  (ruta invalida o fuera del proyecto)
        return None


def _planned_file(
    storage: ProjectStorage, project_id: uuid.UUID, relative_path: str
) -> PlannedFile | None:
    path = _resolve_project_file(storage, project_id, relative_path)
    if path is None or not path.is_file():
        return None
    try:
        size = path.stat().st_size
    except OSError:
        size = 0
    return PlannedFile(project_id=project_id, relative_path=relative_path, size_bytes=size)


def _report_paths(report: Report) -> list[str]:
    return [
        path.replace("\\", "/")
        for path in (report.json_path, report.csv_path, report.xlsx_path)
        if path
    ]


def plan_cleanup(
    db: Session,
    storage: ProjectStorage,
    *,
    older_than_days: int,
    keep_latest: int = 1,
    now: datetime | None = None,
) -> CleanupPlan:
    """Calcula que tareas, reportes y archivos se eliminarian sin tocar nada."""
    if older_than_days < 0:
        raise ValueError("older_than_days debe ser >= 0")
    if keep_latest < 1:
        raise ValueError("keep_latest debe ser >= 1")

    reference = _as_utc(now or datetime.now(UTC))
    cutoff = reference - timedelta(days=older_than_days)

    terminal_tasks = list(
        db.scalars(
            select(Task).where(
                Task.action == "analyze_dxf",
                Task.status.in_(TERMINAL_TASK_STATUSES),
            )
        )
    )
    grouped: dict[str, list[Task]] = {}
    for task in terminal_tasks:
        group_key = (
            f"file:{task.file_id}" if task.file_id is not None else f"project:{task.project_id}"
        )
        grouped.setdefault(group_key, []).append(task)

    expired_task_ids: list[uuid.UUID] = []
    for tasks in grouped.values():
        tasks.sort(
            key=lambda item: (
                _as_utc(item.completed_at or item.updated_at or item.created_at),
                str(item.id),
            ),
            reverse=True,
        )
        for task in tasks[keep_latest:]:
            reference_time = _as_utc(task.completed_at or task.updated_at or task.created_at)
            if reference_time < cutoff:
                expired_task_ids.append(task.id)
    expired_task_ids.sort(key=str)

    expired_task_set = set(expired_task_ids)
    reports = list(db.scalars(select(Report)))
    expired_reports = [
        report
        for report in reports
        if (report.task_id in expired_task_set)
        or (report.task_id is None and _as_utc(report.created_at) < cutoff)
    ]
    expired_report_ids = sorted((report.id for report in expired_reports), key=str)
    expired_report_set = set(expired_report_ids)

    files: list[PlannedFile] = []
    seen: set[tuple[uuid.UUID, str]] = set()
    for report in expired_reports:
        for relative in _report_paths(report):
            key = (report.project_id, relative)
            if key in seen:
                continue
            planned = _planned_file(storage, report.project_id, relative)
            if planned is not None:
                files.append(planned)
                seen.add(key)

    remaining_references: set[tuple[uuid.UUID, str]] = set()
    for report in reports:
        if report.id in expired_report_set:
            continue
        for relative in _report_paths(report):
            remaining_references.add((report.project_id, relative))

    orphan_files: list[PlannedFile] = []
    cutoff_timestamp = cutoff.timestamp()
    if storage.projects_root.is_dir():
        for project_dir in sorted(storage.projects_root.iterdir()):
            if not project_dir.is_dir():
                continue
            try:
                project_id = uuid.UUID(project_dir.name)
            except ValueError:
                continue
            candidates: list[tuple[str, Path]] = []
            for kind in REPORT_KINDS:
                directory = project_dir / kind
                if not directory.is_dir():
                    continue
                for path in directory.iterdir():
                    if path.is_file() and path.suffix.lower() in REPORT_SUFFIXES:
                        candidates.append((f"{kind}/{path.name}", path))
            working_dir = project_dir / "working"
            if working_dir.is_dir():
                for path in working_dir.iterdir():
                    if (
                        path.is_file()
                        and path.name.startswith(TEMP_UPLOAD_PREFIX)
                        and path.name.endswith(TEMP_UPLOAD_SUFFIX)
                    ):
                        candidates.append((f"working/{path.name}", path))
            for relative, path in candidates:
                key = (project_id, relative)
                if key in seen or key in remaining_references:
                    continue
                try:
                    if path.stat().st_mtime >= cutoff_timestamp:
                        continue
                    size = path.stat().st_size
                except OSError:
                    continue
                orphan_files.append(
                    PlannedFile(project_id=project_id, relative_path=relative, size_bytes=size)
                )
                seen.add(key)

    return CleanupPlan(
        cutoff=cutoff,
        older_than_days=older_than_days,
        keep_latest=keep_latest,
        task_ids=expired_task_ids,
        report_ids=expired_report_ids,
        files=files,
        orphan_files=orphan_files,
    )


def apply_cleanup(db: Session, storage: ProjectStorage, plan: CleanupPlan) -> dict[str, Any]:
    """Ejecuta un plan de limpieza y devuelve el resumen con bytes liberados."""
    tasks = (
        list(db.scalars(select(Task).where(Task.id.in_(plan.task_ids))))
        if plan.task_ids
        else []
    )
    reports = (
        list(db.scalars(select(Report).where(Report.id.in_(plan.report_ids))))
        if plan.report_ids
        else []
    )

    task_ids = [task.id for task in tasks]
    if task_ids:
        db.execute(
            update(ChatMessage)
            .where(ChatMessage.context_task_id.in_(task_ids))
            .values(context_task_id=None)
        )
    for report in reports:
        db.delete(report)
    for task in tasks:
        db.delete(task)

    record_audit_event(
        db,
        action="retention.cleanup",
        entity_type="system",
        entity_id="cleanup",
        details={
            "cutoff": plan.cutoff.isoformat(),
            "older_than_days": plan.older_than_days,
            "keep_latest": plan.keep_latest,
            "tasks_deleted": len(task_ids),
            "reports_deleted": len(reports),
            "files_planned": plan.total_files,
            "bytes_planned": plan.total_bytes,
        },
    )
    db.commit()

    freed_bytes = 0
    deleted_files = 0
    deleted_orphans = 0
    warnings: list[str] = []
    all_files = [(item, False) for item in plan.files] + [
        (item, True) for item in plan.orphan_files
    ]
    for item, is_orphan in all_files:
        path = _resolve_project_file(storage, item.project_id, item.relative_path)
        if path is None:
            warnings.append(f"Ruta omitida por no ser segura: {item.relative_path}")
            continue
        try:
            if path.is_file():
                size = path.stat().st_size
                path.unlink()
                freed_bytes += size
                deleted_files += 1
                if is_orphan:
                    deleted_orphans += 1
        except OSError as exc:
            warnings.append(f"No se pudo eliminar {item.relative_path}: {exc}")

    logger.info(
        "Limpieza aplicada: tareas=%s reportes=%s archivos=%s bytes=%s",
        len(task_ids),
        len(reports),
        deleted_files,
        freed_bytes,
    )
    return {
        "cutoff": plan.cutoff.isoformat(),
        "tasks_deleted": len(task_ids),
        "reports_deleted": len(reports),
        "files_deleted": deleted_files,
        "orphan_files_deleted": deleted_orphans,
        "freed_bytes": freed_bytes,
        "warnings": warnings,
    }


__all__ = [
    "CleanupPlan",
    "PlannedFile",
    "apply_cleanup",
    "plan_cleanup",
]
