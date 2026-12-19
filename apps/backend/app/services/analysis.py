"""Orquestacion del analisis DXF: inventario, geometria, reportes y auditoria.

Flujo (Master Plan §6.1): leer copia de trabajo en modo read-only, calcular
con codigo determinista, registrar tarea/ejecucion, generar reportes y
devolver evidencia y advertencias. Los originales nunca se modifican.
"""

import json
import logging
import threading
import time
import uuid
from collections.abc import Callable
from datetime import datetime
from typing import Any, Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError, ConflictError, InvalidInputError, NotFoundError
from app.models.entities import Project, Report, StoredFile, Task, TaskRun, utcnow
from app.schemas.analysis import AnalyzeRequest, TaskResponse
from app.services.audit import record_audit_event
from app.services.files import get_file, resolve_working_path
from app.services.projects import get_project
from app.services.storage import ProjectStorage
from app.services.tasks import empty_task_payload, get_task
from packages.document_processing import DxfDocumentData, read_dxf_inventory
from packages.geometry import (
    DEFAULT_MAX_SELF_INTERSECTION_EDGES,
    TOLERANCE,
    Vertex,
    analyze_contour,
    area_to_square_meters,
    length_to_meters,
    linearize_polyline,
    linearized_contours_overlap,
    unit_info,
)
from packages.reporting import export_area_csv, export_area_xlsx

logger = logging.getLogger(__name__)

AGENT_ID = "cad_agent"
ACTION = "analyze_dxf"
DEFAULT_MAX_OVERLAP_CONTOURS = 300
DEFAULT_MAX_OVERLAP_EDGES = 20000
TERMINAL_TASK_STATUSES = frozenset(
    {"completed", "completed_with_warnings", "failed", "cancelled"}
)


class AnalysisCancelled(Exception):
    """Senal interna para detener un analisis cancelado por el usuario."""


class CancelHandle(Protocol):
    """Contrato minimo del gestor de trabajos para solicitar cancelacion."""

    def request_cancel(self, task_id: uuid.UUID) -> bool: ...


def _warning(
    code: str,
    message: str,
    *,
    entity_handle: str | None = None,
    layer: str | None = None,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "code": code,
        "message": message,
        "severity": "warning",
        "entity_handle": entity_handle,
        "layer": layer,
        "details": details,
    }


def _build_analysis(
    *,
    record: StoredFile,
    project: Project,
    data: DxfDocumentData,
    options: AnalyzeRequest,
    task_id: uuid.UUID,
    report_id: uuid.UUID,
    report_formats: list[str],
    created_at: datetime,
    max_self_intersection_edges: int = DEFAULT_MAX_SELF_INTERSECTION_EDGES,
    max_overlap_contours: int = DEFAULT_MAX_OVERLAP_CONTOURS,
    max_overlap_edges: int = DEFAULT_MAX_OVERLAP_EDGES,
    should_cancel: Callable[[], bool] | None = None,
) -> dict[str, Any]:
    unit = unit_info(data.units_code)
    units_known = unit.to_meters is not None
    warnings: list[dict[str, Any]] = []
    results: list[dict[str, Any]] = []
    valid_contours: list[tuple[str, tuple[Vertex, ...], str]] = []

    for polyline in data.polylines:
        if should_cancel is not None and should_cancel():
            raise AnalysisCancelled
        metrics = analyze_contour(
            polyline.vertices,
            polyline.closed,
            TOLERANCE,
            max_self_intersection_edges=max_self_intersection_edges,
        )
        area = metrics.area if options.calculate_area else None
        perimeter = metrics.perimeter if options.calculate_perimeter else None

        results.append(
            {
                "handle": polyline.handle,
                "entity_type": polyline.entity_type,
                "layer": polyline.layer,
                "closed": polyline.closed,
                "valid": metrics.valid,
                "status": metrics.status,
                "vertex_count": metrics.vertex_count,
                "has_bulges": metrics.has_bulges,
                "area": area,
                "area_signed": metrics.area_signed if options.calculate_area else None,
                "perimeter": perimeter,
                "length": metrics.length,
                "area_m2": area_to_square_meters(area, unit) if area is not None else None,
                "perimeter_m": (
                    length_to_meters(perimeter, unit) if perimeter is not None else None
                ),
                "self_intersecting": metrics.self_intersecting,
                "issues": metrics.issues,
            }
        )

        if "self_intersection_check_skipped" in metrics.issues:
            warnings.append(
                _warning(
                    "self_intersection_check_skipped",
                    (
                        f"No se verifico la autointerseccion de la polilinea (handle "
                        f"{polyline.handle}, capa {polyline.layer}): supera el limite de "
                        f"{max_self_intersection_edges} aristas linealizadas. El resultado "
                        "no garantiza que el contorno sea simple."
                    ),
                    entity_handle=polyline.handle,
                    layer=polyline.layer,
                    details={
                        "vertex_count": metrics.vertex_count,
                        "max_self_intersection_edges": max_self_intersection_edges,
                    },
                )
            )

        if metrics.valid:
            valid_contours.append((polyline.handle, polyline.vertices, polyline.layer))
            continue

        if metrics.status == "open" and options.detect_open_boundaries:
            warnings.append(
                _warning(
                    "open_polyline",
                    (
                        f"Polilinea abierta (handle {polyline.handle}, capa {polyline.layer}): "
                        "no forma un contorno cerrado y no se calcula area."
                    ),
                    entity_handle=polyline.handle,
                    layer=polyline.layer,
                    details={"issues": metrics.issues},
                )
            )
        elif metrics.status == "invalid":
            if "self_intersection" in metrics.issues and options.detect_self_intersections:
                warnings.append(
                    _warning(
                        "self_intersection",
                        (
                            f"Contorno autointersectado (handle {polyline.handle}, "
                            f"capa {polyline.layer}): no se reporta area valida."
                        ),
                        entity_handle=polyline.handle,
                        layer=polyline.layer,
                        details={"issues": metrics.issues},
                    )
                )
            else:
                warnings.append(
                    _warning(
                        "invalid_contour",
                        (
                            f"Contorno invalido (handle {polyline.handle}, "
                            f"capa {polyline.layer}): {', '.join(metrics.issues)}."
                        ),
                        entity_handle=polyline.handle,
                        layer=polyline.layer,
                        details={"issues": metrics.issues},
                    )
                )

    if not units_known:
        warnings.append(
            _warning(
                "units_unknown",
                (
                    "El dibujo no declara unidades conocidas ($INSUNITS="
                    f"{data.units_code}); los resultados quedan en unidades del dibujo "
                    "y no se convierten a metros."
                ),
                details={"units_code": data.units_code},
            )
        )

    if options.detect_duplicates:
        for group in data.duplicate_groups:
            warnings.append(
                _warning(
                    "duplicate_entities",
                    (
                        f"Posibles entidades duplicadas ({group.entity_type}): "
                        f"{', '.join(group.handles)}. No se elimina nada automaticamente."
                    ),
                    entity_handle=group.handles[0] if group.handles else None,
                    layer=group.layers[0] if group.layers else None,
                    details={
                        "entity_type": group.entity_type,
                        "handles": list(group.handles),
                        "layers": list(group.layers),
                    },
                )
            )

    if options.detect_overlaps and len(valid_contours) >= 2:
        linearized = [
            linearize_polyline(vertices, closed=True) for _, vertices, _ in valid_contours
        ]
        total_edges = sum(len(polygon) for polygon in linearized)
        if (
            len(valid_contours) > max_overlap_contours
            or total_edges > max_overlap_edges
        ):
            warnings.append(
                _warning(
                    "overlap_check_skipped",
                    (
                        "No se verificaron contornos superpuestos: hay "
                        f"{len(valid_contours)} contornos validos y {total_edges} aristas "
                        f"linealizadas (limite: {max_overlap_contours} contornos / "
                        f"{max_overlap_edges} aristas). Las areas individuales siguen siendo "
                        "validas, pero no se comprobo su superposicion."
                    ),
                    details={
                        "valid_contours": len(valid_contours),
                        "linearized_edges": total_edges,
                        "max_overlap_contours": max_overlap_contours,
                        "max_overlap_edges": max_overlap_edges,
                    },
                )
            )
        else:
            for first_index in range(len(valid_contours)):
                if should_cancel is not None and should_cancel():
                    raise AnalysisCancelled
                handle_a, _vertices_a, layer_a = valid_contours[first_index]
                polygon_a = linearized[first_index]
                for second_index in range(first_index + 1, len(valid_contours)):
                    handle_b, _vertices_b, layer_b = valid_contours[second_index]
                    if linearized_contours_overlap(
                        polygon_a, linearized[second_index], TOLERANCE
                    ):
                        warnings.append(
                            _warning(
                                "overlapping_contours",
                                (
                                    f"Posibles contornos superpuestos: {handle_a} (capa "
                                    f"{layer_a}) y {handle_b} (capa {layer_b}). No se fusionan "
                                    "ni se suman areas."
                                ),
                                entity_handle=handle_a,
                                layer=layer_a,
                                details={
                                    "handles": [handle_a, handle_b],
                                    "layers": [layer_a, layer_b],
                                },
                            )
                        )

    if options.check_text_bounds:
        for text in data.texts:
            if not text.out_of_bounds:
                continue
            excerpt = text.text.strip().replace("\n", " ")[:80]
            warnings.append(
                _warning(
                    "text_out_of_bounds",
                    (
                        f"Texto fuera de los limites del dibujo (handle {text.handle}, "
                        f"capa {text.layer}): '{excerpt}'."
                    ),
                    entity_handle=text.handle,
                    layer=text.layer,
                    details={"x": text.x, "y": text.y, "entity_type": text.entity_type},
                )
            )

    if not data.polylines:
        warnings.append(
            _warning(
                "no_polylines",
                "No se encontraron polilineas en el modelo; no hay areas que calcular.",
            )
        )

    valid_count = sum(1 for result in results if result["status"] == "valid")
    open_count = sum(1 for result in results if result["status"] == "open")
    invalid_count = sum(1 for result in results if result["status"] == "invalid")

    summary = {
        "detected": len(data.polylines),
        "valid": valid_count,
        "open": open_count,
        "invalid": invalid_count,
        "warnings": len(warnings),
        "entities_total": data.entities_total,
        "layers": len(data.layers),
        "texts": len(data.texts),
        "blocks_definitions": len(data.blocks),
        "block_inserts": len(data.block_inserts),
    }

    source = {
        "file_id": str(record.id),
        "filename": record.filename,
        "file_hash": record.sha256,
        "units_code": data.units_code,
        "units": unit.name,
        "units_label": unit.label,
        "units_known": units_known,
        "dxf_version": data.dxf_version,
        "tolerance": TOLERANCE,
    }

    inventory = {
        "entity_counts": data.entity_counts,
        "layers": [
            {
                "name": layer.name,
                "color": layer.color,
                "linetype": layer.linetype,
                "entity_count": layer.entity_count,
                "defined_in_table": layer.defined_in_table,
            }
            for layer in data.layers
        ],
        "texts": [
            {
                "handle": text.handle,
                "entity_type": text.entity_type,
                "layer": text.layer,
                "text": text.text,
                "x": text.x,
                "y": text.y,
                "out_of_bounds": text.out_of_bounds,
            }
            for text in data.texts
        ],
        "blocks": {
            "definitions": [
                {
                    "name": block.name,
                    "entity_count": block.entity_count,
                    "nested_blocks": list(block.nested_blocks),
                }
                for block in data.blocks
            ],
            "inserts": [
                {
                    "handle": insert.handle,
                    "name": insert.name,
                    "layer": insert.layer,
                    "x": insert.x,
                    "y": insert.y,
                    "container": insert.container,
                }
                for insert in data.block_inserts
            ],
            "total_insert_entities": len(data.block_inserts),
            "modelspace_inserts": sum(
                1 for insert in data.block_inserts if insert.container == "modelspace"
            ),
        },
        "dimensions": [
            {
                "handle": dimension.handle,
                "layer": dimension.layer,
                "dimtype": dimension.dimtype,
                "text": dimension.text,
                "measurement": dimension.measurement,
            }
            for dimension in data.dimensions
        ],
    }

    status = "completed_with_warnings" if warnings else "completed"
    return {
        "task_id": str(task_id),
        "project_id": str(project.id),
        "file_id": str(record.id),
        "agent_id": AGENT_ID,
        "action": ACTION,
        "status": status,
        "execution_mode": "read_only",
        "summary": summary,
        "results": results,
        "inventory": inventory,
        "warnings": warnings,
        "source": source,
        "report_id": str(report_id),
        "report_formats": report_formats,
        "error": None,
        "created_at": created_at.isoformat(),
        "completed_at": None,
    }


def _write_report_files(
    storage: ProjectStorage,
    project_id: uuid.UUID,
    report_id: uuid.UUID,
    analysis: dict[str, Any],
    options: AnalyzeRequest,
) -> tuple[str, str | None, str | None]:
    json_path = storage.project_path(project_id, "reports", f"{report_id}.json")
    csv_relative: str | None = None
    xlsx_relative: str | None = None
    written: list[Any] = []

    try:
        json_path.write_text(
            json.dumps(analysis, ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )
        written.append(json_path)

        if options.export_csv:
            csv_path = storage.project_path(project_id, "exports", f"{report_id}.csv")
            export_area_csv(csv_path, analysis)
            written.append(csv_path)
            csv_relative = f"exports/{report_id}.csv"

        if options.export_xlsx:
            xlsx_path = storage.project_path(project_id, "exports", f"{report_id}.xlsx")
            export_area_xlsx(xlsx_path, analysis)
            written.append(xlsx_path)
            xlsx_relative = f"exports/{report_id}.xlsx"
    except Exception:
        for path in written:
            path.unlink(missing_ok=True)
        raise

    return f"reports/{report_id}.json", csv_relative, xlsx_relative


def _remove_report_files(
    storage: ProjectStorage, project_id: uuid.UUID, report_id: uuid.UUID
) -> None:
    """Elimina archivos de reporte huerfanos tras un fallo controlado."""
    for kind, extension in (
        ("reports", "json"),
        ("exports", "csv"),
        ("exports", "xlsx"),
    ):
        try:
            path = storage.project_path(project_id, kind, f"{report_id}.{extension}")
            path.unlink(missing_ok=True)
        except Exception:  # noqa: BLE001  (limpieza best-effort)
            logger.debug("No se pudo limpiar %s/%s.%s", kind, report_id, extension)


def _report_formats(options: AnalyzeRequest) -> list[str]:
    formats = ["json"]
    if options.export_csv:
        formats.append("csv")
    if options.export_xlsx:
        formats.append("xlsx")
    return formats


def _set_stage(task: Task, stage: str) -> None:
    task.input_data = {**(task.input_data or {}), "progress": stage}


def create_analysis_task(
    db: Session,
    storage: ProjectStorage,
    file_id: uuid.UUID,
    options: AnalyzeRequest,
) -> Task:
    """Valida el archivo y encola una tarea de analisis en estado ``pending``."""
    record = get_file(db, file_id)
    project = get_project(db, record.project_id)
    working_path = resolve_working_path(db, storage, record)
    if not working_path.is_file():
        working_relative = working_path.relative_to(
            storage.project_dir(record.project_id)
        ).as_posix()
        raise NotFoundError(
            "Copia de trabajo del archivo no encontrada",
            details={"file_id": str(record.id), "path": working_relative},
        )

    task_id = uuid.uuid4()
    created_at = utcnow()
    task = Task(
        id=task_id,
        project_id=project.id,
        file_id=record.id,
        agent_id=AGENT_ID,
        action=ACTION,
        status="pending",
        execution_mode="read_only",
        input_data={
            "file_id": str(record.id),
            "file_version": record.current_version,
            "file_sha256": record.sha256,
            "report_formats": _report_formats(options),
            "progress": "queued",
        },
        options=options.model_dump(),
        summary={},
        warnings=[],
        created_at=created_at,
        updated_at=created_at,
    )
    db.add(task)
    record_audit_event(
        db,
        action="dxf.analysis_queued",
        entity_type="task",
        entity_id=str(task_id),
        project_id=project.id,
        details={"file_id": str(record.id), "options": options.model_dump()},
    )
    db.commit()
    db.refresh(task)
    return task


def _finalize_cancelled(
    db: Session,
    storage: ProjectStorage,
    task_id: uuid.UUID,
    project_id: uuid.UUID,
    report_id: uuid.UUID | None,
    started: float | None,
) -> Task | None:
    db.rollback()
    if report_id is not None:
        _remove_report_files(storage, project_id, report_id)
    task = db.get(Task, task_id)
    if task is None:
        return None
    if task.status == "cancelled" and task.completed_at is not None:
        return task
    now = utcnow()
    task.status = "cancelled"
    task.error = {"code": "cancelled", "message": "El analisis fue cancelado por el usuario."}
    task.completed_at = now
    task.summary = {}
    task.warnings = []
    _set_stage(task, "cancelled")
    task.result = empty_task_payload(task)
    task.updated_at = now
    runs = list(
        db.scalars(
            select(TaskRun).where(
                TaskRun.task_id == task_id, TaskRun.status.in_(("pending", "running"))
            )
        )
    )
    for run in runs:
        run.status = "cancelled"
        run.finished_at = now
        if started is not None:
            run.duration_ms = int((time.perf_counter() - started) * 1000)
        run.details = {**(run.details or {}), "error": "cancelled"}
    record_audit_event(
        db,
        action="task.cancelled",
        entity_type="task",
        entity_id=str(task_id),
        project_id=task.project_id,
        details={"action": task.action},
    )
    db.commit()
    db.refresh(task)
    return task


def _finalize_failed(
    db: Session,
    storage: ProjectStorage,
    task_id: uuid.UUID,
    project_id: uuid.UUID,
    report_id: uuid.UUID | None,
    message: str,
    started: float | None,
) -> Task | None:
    db.rollback()
    if report_id is not None:
        _remove_report_files(storage, project_id, report_id)
    now = utcnow()
    failed_task = db.get(Task, task_id)
    if failed_task is None:
        return None
    failed_task.status = "failed"
    failed_task.error = {"code": "analysis_failed", "message": message}
    failed_task.completed_at = now
    failed_task.summary = {}
    failed_task.warnings = []
    _set_stage(failed_task, "failed")
    failed_task.result = empty_task_payload(failed_task)
    failed_task.updated_at = now
    failed_run = db.scalar(
        select(TaskRun)
        .where(TaskRun.task_id == task_id)
        .order_by(TaskRun.started_at.desc())
        .limit(1)
    )
    if failed_run is not None:
        failed_run.status = "failed"
        failed_run.finished_at = now
        if started is not None:
            failed_run.duration_ms = int((time.perf_counter() - started) * 1000)
        failed_run.details = {**(failed_run.details or {}), "error": message}
    record_audit_event(
        db,
        action="dxf.analysis_failed",
        entity_type="task",
        entity_id=str(task_id),
        project_id=failed_task.project_id,
        details={"error": message},
    )
    db.commit()
    db.refresh(failed_task)
    return failed_task


def run_analysis_task(
    db: Session,
    storage: ProjectStorage,
    task_id: uuid.UUID,
    settings: Settings | None = None,
    cancel_event: threading.Event | None = None,
) -> Task | None:
    """Ejecuta en segundo plano una tarea ``pending`` y persiste su resultado."""
    task = db.get(Task, task_id)
    if task is None:
        return None
    if task.status != "pending":
        return task
    if cancel_event is not None and cancel_event.is_set():
        return _finalize_cancelled(db, storage, task_id, task.project_id, None, None)

    record = db.get(StoredFile, task.file_id) if task.file_id else None
    project = get_project(db, task.project_id)
    if record is None:
        return _finalize_failed(
            db, storage, task_id, project.id, None, "Archivo no encontrado", None
        )
    raw_version = (task.input_data or {}).get("file_version")
    task_version = raw_version if isinstance(raw_version, int) else None
    working_path = resolve_working_path(db, storage, record, task_version)
    if not working_path.is_file():
        return _finalize_failed(
            db,
            storage,
            task_id,
            project.id,
            None,
            "Copia de trabajo del archivo no encontrada",
            None,
        )

    options = AnalyzeRequest.model_validate(task.options or {})
    report_id = uuid.uuid4()
    report_formats = list(
        (task.input_data or {}).get("report_formats") or _report_formats(options)
    )
    created_at = task.created_at
    started_at = utcnow()
    task.status = "running"
    task.completed_at = None
    task.error = None
    task.result = None
    _set_stage(task, "reading_dxf")
    task.updated_at = started_at
    run = TaskRun(
        task_id=task_id,
        status="running",
        started_at=started_at,
        details={"mode": "read_only", "parser": "ezdxf"},
    )
    db.add(run)
    db.commit()

    started = time.perf_counter()
    try:
        if cancel_event is not None and cancel_event.is_set():
            raise AnalysisCancelled
        data = read_dxf_inventory(working_path)
        if cancel_event is not None and cancel_event.is_set():
            raise AnalysisCancelled
        _set_stage(task, "analyzing_geometry")
        task.updated_at = utcnow()
        db.commit()
        analysis = _build_analysis(
            record=record,
            project=project,
            data=data,
            options=options,
            task_id=task_id,
            report_id=report_id,
            report_formats=report_formats,
            created_at=created_at,
            max_self_intersection_edges=(
                settings.analysis_max_self_intersection_edges
                if settings is not None
                else DEFAULT_MAX_SELF_INTERSECTION_EDGES
            ),
            max_overlap_contours=(
                settings.analysis_max_overlap_contours
                if settings is not None
                else DEFAULT_MAX_OVERLAP_CONTOURS
            ),
            max_overlap_edges=(
                settings.analysis_max_overlap_edges
                if settings is not None
                else DEFAULT_MAX_OVERLAP_EDGES
            ),
            should_cancel=(cancel_event.is_set if cancel_event is not None else None),
        )
        if cancel_event is not None and cancel_event.is_set():
            raise AnalysisCancelled
        _set_stage(task, "writing_reports")
        task.updated_at = utcnow()
        db.commit()
        completed_at = utcnow()
        analysis["completed_at"] = completed_at.isoformat()

        json_relative, csv_relative, xlsx_relative = _write_report_files(
            storage, project.id, report_id, analysis, options
        )
        if cancel_event is not None and cancel_event.is_set():
            raise AnalysisCancelled
        report = Report(
            id=report_id,
            project_id=project.id,
            file_id=record.id,
            task_id=task_id,
            report_type="area_report",
            title=f"Reporte de areas - {record.filename}"[:200],
            json_path=json_relative,
            csv_path=csv_relative,
            xlsx_path=xlsx_relative,
            report_metadata={
                "summary": analysis["summary"],
                "source": analysis["source"],
                "formats": report_formats,
            },
            created_at=completed_at,
        )
        db.add(report)

        task = db.get(Task, task_id) or task
        db.refresh(task)
        if (
            (cancel_event is not None and cancel_event.is_set())
            or task.status in {"cancelling", "cancelled"}
        ):
            raise AnalysisCancelled
        task.status = str(analysis["status"])
        task.summary = analysis["summary"]
        task.result = analysis
        task.warnings = analysis["warnings"]
        task.completed_at = completed_at
        task.error = None
        _set_stage(task, "done")
        task.updated_at = completed_at

        run = db.get(TaskRun, run.id) or run
        run.status = task.status
        run.finished_at = completed_at
        run.duration_ms = int((time.perf_counter() - started) * 1000)

        record_audit_event(
            db,
            action="dxf.analyzed",
            entity_type="task",
            entity_id=str(task_id),
            project_id=project.id,
            details={
                "file_id": str(record.id),
                "status": task.status,
                "summary": analysis["summary"],
                "report_id": str(report_id),
            },
        )
        record_audit_event(
            db,
            action="report.generated",
            entity_type="report",
            entity_id=str(report_id),
            project_id=project.id,
            details={"formats": report_formats, "task_id": str(task_id)},
        )
        db.commit()
        db.refresh(task)
        logger.info(
            "Analisis DXF completado tarea=%s archivo=%s estado=%s",
            task_id,
            record.id,
            task.status,
        )
        return task
    except AnalysisCancelled:
        logger.info("Analisis DXF cancelado tarea=%s", task_id)
        return _finalize_cancelled(db, storage, task_id, project.id, report_id, started)
    except Exception as exc:  # noqa: BLE001  (se registra y se devuelve error controlado)
        if cancel_event is not None and cancel_event.is_set():
            logger.info("Analisis DXF cancelado tras error tarea=%s", task_id)
            return _finalize_cancelled(
                db, storage, task_id, project.id, report_id, started
            )
        logger.exception("Fallo el analisis DXF de la tarea %s", task_id)
        _finalize_failed(
            db, storage, task_id, project.id, report_id, str(exc), started
        )
        if isinstance(exc, AppError):
            raise
        raise InvalidInputError(
            "No se pudo analizar el DXF",
            details={"task_id": str(task_id), "reason": str(exc)},
        ) from exc


def cancel_task(
    db: Session, task_id: uuid.UUID, runner: CancelHandle | None = None
) -> Task:
    """Cancela una tarea pendiente o solicita detener una en ejecucion."""
    task = get_task(db, task_id)
    if task.status == "cancelling":
        return task
    if task.status in TERMINAL_TASK_STATUSES:
        raise ConflictError(
            "La tarea ya termino y no se puede cancelar",
            details={"task_id": str(task.id), "status": task.status},
        )
    if task.status == "pending":
        if runner is not None:
            runner.request_cancel(task.id)
        now = utcnow()
        task.status = "cancelled"
        task.error = {
            "code": "cancelled",
            "message": "El analisis fue cancelado por el usuario.",
        }
        task.completed_at = now
        task.summary = {}
        task.warnings = []
        _set_stage(task, "cancelled")
        task.result = empty_task_payload(task)
        task.updated_at = now
        record_audit_event(
            db,
            action="task.cancelled",
            entity_type="task",
            entity_id=str(task.id),
            project_id=task.project_id,
            details={"action": task.action, "previous_status": "pending"},
        )
        db.commit()
        db.refresh(task)
        return task
    if task.status == "running":
        if runner is None or not runner.request_cancel(task.id):
            raise ConflictError(
                "La tarea no esta en ejecucion en este proceso",
                details={"task_id": str(task.id), "status": task.status},
            )
        db.refresh(task)
        if task.status != "running":
            return task
        task.status = "cancelling"
        _set_stage(task, "cancelling")
        task.updated_at = utcnow()
        record_audit_event(
            db,
            action="task.cancel_requested",
            entity_type="task",
            entity_id=str(task.id),
            project_id=task.project_id,
            details={"action": task.action},
        )
        db.commit()
        db.refresh(task)
        return task
    raise ConflictError(
        "La tarea no se puede cancelar en su estado actual",
        details={"task_id": str(task.id), "status": task.status},
    )


def task_response(task: Task) -> TaskResponse:
    payload = {**empty_task_payload(task), **(task.result or {})}
    payload["status"] = task.status
    payload["error"] = task.error
    payload["progress"] = (task.input_data or {}).get("progress")
    payload["completed_at"] = task.completed_at.isoformat() if task.completed_at else None
    return TaskResponse.model_validate(payload)
