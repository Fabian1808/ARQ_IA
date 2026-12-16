"""Endpoints de reportes generados y descarga de archivos."""

import uuid
from typing import Literal

from fastapi import APIRouter, Query
from fastapi.responses import FileResponse

from app.api.deps import DbSession, Storage
from app.schemas.report import ReportRead
from app.services.reports import get_report, report_file_path, report_to_read

router = APIRouter(prefix="/reports", tags=["reports"])

_MEDIA_TYPES = {
    "json": "application/json",
    "csv": "text/csv; charset=utf-8",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}


@router.get("/{report_id}", response_model=ReportRead)
def get_report_endpoint(report_id: uuid.UUID, db: DbSession) -> ReportRead:
    return report_to_read(get_report(db, report_id))


@router.get("/{report_id}/download")
def download_report_endpoint(
    report_id: uuid.UUID,
    db: DbSession,
    storage: Storage,
    file_format: Literal["json", "csv", "xlsx"] = Query(default="json", alias="format"),
) -> FileResponse:
    report = get_report(db, report_id)
    path, filename = report_file_path(storage, report, file_format)
    return FileResponse(
        path,
        media_type=_MEDIA_TYPES[file_format],
        filename=f"reporte_{report_id}.{file_format}",
    )
