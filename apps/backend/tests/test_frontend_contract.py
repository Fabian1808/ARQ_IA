"""Prueba de contrato entre los esquemas Pydantic y los tipos TypeScript.

No genera codigo: verifica que cada campo expuesto por la API en los
esquemas usados por la interfaz exista en ``apps/frontend/src/types.ts``.
Si un esquema cambia y el tipo manual no se actualiza, esta prueba falla.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
from app.main import create_app
from app.schemas import analysis, audit, chat, file, geometry, project, report
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parents[3]
TYPES_TS = ROOT / "apps" / "frontend" / "src" / "types.ts"

SCHEMA_TO_INTERFACE: dict[str, type[BaseModel]] = {
    "ProjectRead": project.ProjectRead,
    "ProjectCreate": project.ProjectCreate,
    "ProjectUpdate": project.ProjectUpdate,
    "DemoProjectResponse": project.DemoProjectResponse,
    "AuditEventRead": audit.AuditEventRead,
    "FileRead": file.FileRead,
    "FileVersionRead": file.FileVersionRead,
    "FileVersionListResponse": file.FileVersionListResponse,
    "SummaryInfo": analysis.SummaryInfo,
    "PolylineResult": analysis.PolylineResult,
    "WarningItem": analysis.WarningItem,
    "SourceInfo": analysis.SourceInfo,
    "LayerInfo": analysis.LayerInfo,
    "TextInfo": analysis.TextInfo,
    "BlockDefinitionInfo": analysis.BlockDefinitionInfo,
    "BlockInsertInfo": analysis.BlockInsertInfo,
    "BlocksInfo": analysis.BlocksInfo,
    "DimensionInfo": analysis.DimensionInfo,
    "InventoryInfo": analysis.InventoryInfo,
    "TaskResponse": analysis.TaskResponse,
    "TaskListItem": analysis.TaskListItem,
    "PreviewPoint": geometry.PreviewPoint,
    "ContourPreview": geometry.ContourPreview,
    "GeometryBounds": geometry.GeometryBounds,
    "GeometryPreview": geometry.GeometryPreview,
    "ReportRead": report.ReportRead,
    "ChatRequest": chat.ChatRequest,
    "ChatContextInfo": chat.ChatContextInfo,
    "ChatResponse": chat.ChatResponse,
    "ChatMessageRead": chat.ChatMessageRead,
    "ChatHistoryResponse": chat.ChatHistoryResponse,
    "AIStatus": chat.AIStatus,
}

INTERFACE_ALIASES: dict[str, str] = {
    "ProjectRead": "Project",
    "ProjectCreate": "CreateProjectPayload",
    "ProjectUpdate": "UpdateProjectPayload",
    "AuditEventRead": "AuditEvent",
    "FileRead": "StoredFile",
    "FileVersionRead": "FileVersion",
    "FileVersionListResponse": "FileVersionList",
    "TaskResponse": "Analysis",
    "ReportRead": "Report",
    "ChatRequest": "ChatPayload",
    "ChatContextInfo": "ChatContext",
    "ChatResponse": "ChatReply",
    "ChatMessageRead": "ChatHistoryItem",
    "ChatHistoryResponse": "ChatHistory",
}


def _interface_fields(source: str, interface: str) -> set[str]:
    match = re.search(
        rf"export interface {re.escape(interface)}\s*\{{(.*?)\n\}}", source, re.S
    )
    assert match is not None, f"No se encontro la interfaz {interface} en types.ts"
    fields: set[str] = set()
    for line in match.group(1).splitlines():
        field = re.match(r"\s*([A-Za-z_][A-Za-z0-9_]*)\??\s*:", line)
        if field:
            fields.add(field.group(1))
    return fields


@pytest.mark.parametrize(
    ("schema_name", "model"), list(SCHEMA_TO_INTERFACE.items())
)
def test_frontend_interface_covers_backend_schema_fields(
    schema_name: str, model: type[BaseModel]
) -> None:
    source = TYPES_TS.read_text(encoding="utf-8")
    interface = INTERFACE_ALIASES.get(schema_name, schema_name)
    ts_fields = _interface_fields(source, interface)
    missing = sorted(set(model.model_fields) - ts_fields)
    assert not missing, (
        f"La interfaz {interface} de types.ts no declara los campos {missing} "
        f"del esquema {schema_name}"
    )


def test_openapi_exposes_async_analysis_and_cancel() -> None:
    app = create_app(init_db=False)
    openapi: dict[str, Any] = app.openapi()
    paths = openapi["paths"]

    analyze = paths["/api/v1/files/{file_id}/analyze"]["post"]
    assert "202" in analyze["responses"]

    cancel = paths["/api/v1/tasks/{task_id}/cancel"]["post"]
    assert "200" in cancel["responses"]

    task_schema = openapi["components"]["schemas"]["TaskResponse"]["properties"]
    assert "progress" in task_schema
    assert "status" in task_schema

    geometry = paths["/api/v1/tasks/{task_id}/geometry"]["get"]
    assert "200" in geometry["responses"]

    demo = paths["/api/v1/projects/demo"]["post"]
    assert "201" in demo["responses"]
