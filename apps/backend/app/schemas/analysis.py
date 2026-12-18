"""Contratos de analisis DXF, tareas y resultados."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.common import ensure_utc


class AnalyzeRequest(BaseModel):
    calculate_area: bool = True
    calculate_perimeter: bool = True
    detect_open_boundaries: bool = True
    detect_self_intersections: bool = True
    detect_duplicates: bool = True
    detect_overlaps: bool = True
    check_text_bounds: bool = True
    export_csv: bool = True
    export_xlsx: bool = True


class WarningItem(BaseModel):
    code: str
    message: str
    severity: str = "warning"
    entity_handle: str | None = None
    layer: str | None = None
    details: dict[str, Any] | None = None


class PolylineResult(BaseModel):
    handle: str
    entity_type: str
    layer: str
    closed: bool
    valid: bool
    status: str
    vertex_count: int
    has_bulges: bool
    area: float | None = None
    area_signed: float | None = None
    perimeter: float | None = None
    length: float = 0.0
    area_m2: float | None = None
    perimeter_m: float | None = None
    self_intersecting: bool = False
    issues: list[str] = Field(default_factory=list)


class SourceInfo(BaseModel):
    file_id: uuid.UUID
    filename: str
    file_hash: str
    units_code: int
    units: str
    units_label: str
    units_known: bool
    dxf_version: str
    tolerance: float


class SummaryInfo(BaseModel):
    detected: int = 0
    valid: int = 0
    open: int = 0
    invalid: int = 0
    warnings: int = 0
    entities_total: int = 0
    layers: int = 0
    texts: int = 0
    blocks_definitions: int = 0
    block_inserts: int = 0


class LayerInfo(BaseModel):
    name: str
    color: int | None = None
    linetype: str | None = None
    entity_count: int
    defined_in_table: bool = True


class TextInfo(BaseModel):
    handle: str
    entity_type: str
    layer: str
    text: str
    x: float
    y: float
    out_of_bounds: bool


class BlockDefinitionInfo(BaseModel):
    name: str
    entity_count: int
    nested_blocks: list[str] = Field(default_factory=list)


class BlockInsertInfo(BaseModel):
    handle: str
    name: str
    layer: str
    x: float
    y: float
    container: str


class BlocksInfo(BaseModel):
    definitions: list[BlockDefinitionInfo] = Field(default_factory=list)
    inserts: list[BlockInsertInfo] = Field(default_factory=list)
    total_insert_entities: int = 0
    modelspace_inserts: int = 0


class DimensionInfo(BaseModel):
    handle: str
    layer: str
    dimtype: int
    text: str
    measurement: float | None = None


class InventoryInfo(BaseModel):
    entity_counts: dict[str, int] = Field(default_factory=dict)
    layers: list[LayerInfo] = Field(default_factory=list)
    texts: list[TextInfo] = Field(default_factory=list)
    blocks: BlocksInfo = Field(default_factory=BlocksInfo)
    dimensions: list[DimensionInfo] = Field(default_factory=list)


class TaskListItem(BaseModel):
    """Resumen de tarea para listados de proyecto."""

    task_id: uuid.UUID
    project_id: uuid.UUID
    file_id: uuid.UUID | None = None
    action: str
    status: str
    summary: SummaryInfo = Field(default_factory=SummaryInfo)
    report_id: uuid.UUID | None = None
    progress: str | None = None
    created_at: datetime
    completed_at: datetime | None = None

    @field_validator("created_at", "completed_at")
    @classmethod
    def _normalize_dates(cls, value: datetime | None) -> datetime | None:
        return ensure_utc(value) if value is not None else None


class TaskListResponse(BaseModel):
    items: list[TaskListItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 20
    offset: int = 0


class TaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    task_id: uuid.UUID
    project_id: uuid.UUID
    file_id: uuid.UUID | None = None
    agent_id: str
    action: str
    status: str
    execution_mode: str = "read_only"
    summary: SummaryInfo = Field(default_factory=SummaryInfo)
    results: list[PolylineResult] = Field(default_factory=list)
    inventory: InventoryInfo = Field(default_factory=InventoryInfo)
    warnings: list[WarningItem] = Field(default_factory=list)
    source: SourceInfo | None = None
    report_id: uuid.UUID | None = None
    report_formats: list[str] = Field(default_factory=list)
    progress: str | None = None
    error: dict[str, Any] | None = None
    created_at: datetime
    completed_at: datetime | None = None

    @field_validator("created_at", "completed_at")
    @classmethod
    def _normalize_dates(cls, value: datetime | None) -> datetime | None:
        return ensure_utc(value) if value is not None else None
