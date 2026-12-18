"""Contratos de la vista previa geometrica de solo lectura."""

import uuid

from pydantic import BaseModel, Field

from app.schemas.analysis import LayerInfo, WarningItem


class PreviewPoint(BaseModel):
    x: float
    y: float


class ContourPreview(BaseModel):
    handle: str
    entity_type: str
    layer: str
    closed: bool
    valid: bool
    status: str
    has_bulges: bool = False
    points: list[PreviewPoint] = Field(default_factory=list)
    area: float | None = None
    area_m2: float | None = None
    perimeter: float | None = None
    perimeter_m: float | None = None
    issues: list[str] = Field(default_factory=list)
    truncated: bool = False


class GeometryBounds(BaseModel):
    min_x: float
    min_y: float
    max_x: float
    max_y: float


class GeometryPreview(BaseModel):
    task_id: uuid.UUID
    file_id: uuid.UUID | None = None
    filename: str
    file_hash: str
    units: str
    units_label: str
    units_known: bool
    tolerance: float
    bounds: GeometryBounds | None = None
    contours: list[ContourPreview] = Field(default_factory=list)
    layers: list[LayerInfo] = Field(default_factory=list)
    warnings: list[WarningItem] = Field(default_factory=list)
    contours_truncated: bool = False
