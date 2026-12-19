"""Endpoints de reportes generados y descarga de archivos."""

import uuid
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Query, Response, status
from fastapi.responses import FileResponse

from app.api.deps import DbSession, Storage
from app.schemas.report import ReportListResponse, ReportRead
from app.services.reports import (
    delete_report,
    get_report,
    list_project_reports,
    report_file_path,
    report_to_read,
)

router = APIRouter(tags=["reports"])

_MEDIA_TYPES = {
    "json": "application/json",
    "csv": "text/csv; charset=utf-8",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}


@router.get("/reports/{report_id}", response_model=ReportRead)
def get_report_endpoint(report_id: uuid.UUID, db: DbSession) -> ReportRead:
    return report_to_read(get_report(db, report_id))


@router.delete("/reports/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_report_endpoint(report_id: uuid.UUID, db: DbSession, storage: Storage) -> Response:
    delete_report(db, storage, report_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/projects/{project_id}/reports", response_model=ReportListResponse)
def list_project_reports_endpoint(
    project_id: uuid.UUID,
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    q: Annotated[str | None, Query(max_length=150)] = None,
    created_from: Annotated[date | None, Query()] = None,
    created_to: Annotated[date | None, Query()] = None,
) -> ReportListResponse:
    reports, total = list_project_reports(
        db,
        project_id,
        limit=limit,
        offset=offset,
        q=q,
        created_from=created_from,
        created_to=created_to,
    )
    return ReportListResponse(
        items=[report_to_read(report) for report in reports],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/reports/{report_id}/download")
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
