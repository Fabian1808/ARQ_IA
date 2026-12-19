"""Vista previa geometrica de solo lectura para el visor 2D.

Recalcula la polilinea linealizada desde la copia de trabajo del DXF para no
guardar vertices en el resultado del analisis ni en los reportes. La geometria
sigue calculandose con codigo determinista; el limite de puntos y contornos
evita respuestas enormes en dibujos complejos.
"""

from __future__ import annotations

import math
import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError
from app.models.entities import StoredFile, Task
from app.schemas.analysis import LayerInfo, WarningItem
from app.schemas.geometry import (
    ContourPreview,
    GeometryBounds,
    GeometryPreview,
    PreviewPoint,
)
from app.services.files import resolve_working_path
from app.services.storage import ProjectStorage
from app.services.tasks import get_task
from packages.document_processing import read_dxf_inventory
from packages.geometry import TOLERANCE, linearize_polyline, unit_info

MAX_PREVIEW_POINTS_PER_CONTOUR = 2000
MAX_PREVIEW_CONTOURS = 200
COMPLETED_STATUSES = frozenset({"completed", "completed_with_warnings"})


def _rounded_point(x: float, y: float) -> PreviewPoint:
    return PreviewPoint(x=round(x, 6), y=round(y, 6))


def build_geometry_preview(
    db: Session, storage: ProjectStorage, task_id: uuid.UUID
) -> GeometryPreview:
    """Devuelve contornos y capas de una tarea de analisis completada."""
    task: Task = get_task(db, task_id)
    if task.action != "analyze_dxf":
        raise NotFoundError(
            "La tarea no corresponde a un analisis DXF",
            details={"task_id": str(task.id), "action": task.action},
        )
    if task.status not in COMPLETED_STATUSES:
        raise ConflictError(
            "El analisis no esta completado; no hay vista previa disponible",
            details={"task_id": str(task.id), "status": task.status},
        )
    if task.file_id is None:
        raise NotFoundError(
            "La tarea no tiene un archivo DXF asociado",
            details={"task_id": str(task.id)},
        )

    record = db.get(StoredFile, task.file_id)
    if record is None:
        raise NotFoundError(
            "Archivo del analisis no encontrado",
            details={"task_id": str(task.id), "file_id": str(task.file_id)},
        )
    raw_version = (task.input_data or {}).get("file_version")
    task_version = raw_version if isinstance(raw_version, int) else None
    working_path = resolve_working_path(db, storage, record, task_version)
    if not working_path.is_file():
        raise NotFoundError(
            "Copia de trabajo del archivo no encontrada",
            details={"file_id": str(record.id)},
        )

    data = read_dxf_inventory(working_path)
    unit = unit_info(data.units_code)
    results_by_handle: dict[str, dict[str, Any]] = {}
    source = (task.result or {}).get("source")
    source_info: dict[str, Any] = source if isinstance(source, dict) else {}
    for item in (task.result or {}).get("results", []):
        if isinstance(item, dict) and isinstance(item.get("handle"), str):
            results_by_handle[item["handle"]] = item

    contours: list[ContourPreview] = []
    min_x = min_y = math.inf
    max_x = max_y = -math.inf
    has_points = False
    for polyline in data.polylines[:MAX_PREVIEW_CONTOURS]:
        linearized = linearize_polyline(polyline.vertices, polyline.closed)
        truncated = len(linearized) > MAX_PREVIEW_POINTS_PER_CONTOUR
        if truncated:
            linearized = linearized[:MAX_PREVIEW_POINTS_PER_CONTOUR]
        points: list[PreviewPoint] = []
        for x, y in linearized:
            point = _rounded_point(x, y)
            points.append(point)
            min_x = min(min_x, point.x)
            min_y = min(min_y, point.y)
            max_x = max(max_x, point.x)
            max_y = max(max_y, point.y)
            has_points = True
        metrics = results_by_handle.get(polyline.handle, {})
        raw_issues = metrics.get("issues")
        issues = [str(issue) for issue in raw_issues] if isinstance(raw_issues, list) else []
        contours.append(
            ContourPreview(
                handle=polyline.handle,
                entity_type=polyline.entity_type,
                layer=polyline.layer,
                closed=polyline.closed,
                valid=bool(metrics.get("valid", False)),
                status=str(metrics.get("status", "unknown")),
                has_bulges=any(abs(vertex.bulge) > 1e-9 for vertex in polyline.vertices),
                points=points,
                area=metrics.get("area"),
                area_m2=metrics.get("area_m2"),
                perimeter=metrics.get("perimeter"),
                perimeter_m=metrics.get("perimeter_m"),
                issues=issues,
                truncated=truncated,
            )
        )

    bounds = (
        GeometryBounds(min_x=min_x, min_y=min_y, max_x=max_x, max_y=max_y)
        if has_points
        else None
    )
    layers = [
        LayerInfo(
            name=layer.name,
            color=layer.color,
            linetype=layer.linetype,
            entity_count=layer.entity_count,
            defined_in_table=layer.defined_in_table,
        )
        for layer in data.layers
    ]
    warnings = [
        WarningItem.model_validate(warning) for warning in (task.warnings or [])
    ]
    return GeometryPreview(
        task_id=task.id,
        file_id=record.id,
        filename=str(source_info.get("filename") or record.filename),
        file_hash=str(source_info.get("file_hash") or record.sha256),
        units=unit.name,
        units_label=unit.label,
        units_known=unit.to_meters is not None,
        tolerance=TOLERANCE,
        bounds=bounds,
        contours=contours,
        layers=layers,
        warnings=warnings,
        contours_truncated=len(data.polylines) > MAX_PREVIEW_CONTOURS,
    )
