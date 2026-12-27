"""Endpoints de proyectos y carga de archivos."""

import uuid
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, File, Query, Response, UploadFile, status

from app.api.deps import AnalysisRunnerDep, AppSettings, DbSession, Storage
from app.schemas.audit import AuditEventRead, AuditListResponse
from app.schemas.file import FileListResponse, FileRead
from app.schemas.project import (
    DemoProjectResponse,
    ProjectCreate,
    ProjectListResponse,
    ProjectRead,
    ProjectUpdate,
)
from app.services.analysis import task_response
from app.services.audit import list_project_audit
from app.services.demo import create_demo_project
from app.services.files import list_project_files, to_file_read, upload_file
from app.services.projects import (
    create_project,
    delete_project,
    get_project,
    list_projects,
    update_project,
)

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
def create_project_endpoint(
    payload: ProjectCreate, db: DbSession, storage: Storage
) -> ProjectRead:
    project = create_project(db, storage, payload)
    return ProjectRead.model_validate(project)


@router.post("/demo", response_model=DemoProjectResponse, status_code=status.HTTP_201_CREATED)
def create_demo_project_endpoint(
    db: DbSession,
    storage: Storage,
    settings: AppSettings,
    runner: AnalysisRunnerDep,
) -> DemoProjectResponse:
    """Crea o reutiliza el proyecto de ejemplo con el DXF de referencia FX-01."""
    project, record, task, reused = create_demo_project(db, storage, settings, runner)
    return DemoProjectResponse(
        project=ProjectRead.model_validate(project),
        file=to_file_read(record),
        task=task_response(task),
        reused=reused,
    )


@router.get("", response_model=ProjectListResponse)
def list_projects_endpoint(
    db: DbSession,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    q: Annotated[str | None, Query(max_length=100)] = None,
    status_filter: Annotated[Literal["active", "archived"] | None, Query(alias="status")] = None,
    created_from: Annotated[date | None, Query()] = None,
    created_to: Annotated[date | None, Query()] = None,
) -> ProjectListResponse:
    items, total = list_projects(
        db,
        limit=limit,
        offset=offset,
        q=q,
        status=status_filter,
        created_from=created_from,
        created_to=created_to,
    )
    return ProjectListResponse(
        items=[ProjectRead.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{project_id}", response_model=ProjectRead)
def get_project_endpoint(project_id: uuid.UUID, db: DbSession) -> ProjectRead:
    return ProjectRead.model_validate(get_project(db, project_id))


@router.patch("/{project_id}", response_model=ProjectRead)
def update_project_endpoint(
    project_id: uuid.UUID, payload: ProjectUpdate, db: DbSession, storage: Storage
) -> ProjectRead:
    return ProjectRead.model_validate(update_project(db, storage, project_id, payload))


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project_endpoint(
    project_id: uuid.UUID, db: DbSession, storage: Storage
) -> Response:
    delete_project(db, storage, project_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{project_id}/audit", response_model=AuditListResponse)
def list_project_audit_endpoint(
    project_id: uuid.UUID,
    db: DbSession,
    action: Annotated[str | None, Query(max_length=100)] = None,
    entity_type: Annotated[str | None, Query(max_length=50)] = None,
    created_from: Annotated[date | None, Query()] = None,
    created_to: Annotated[date | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> AuditListResponse:
    events, total = list_project_audit(
        db,
        project_id,
        action=action,
        entity_type=entity_type,
        created_from=created_from,
        created_to=created_to,
        limit=limit,
        offset=offset,
    )
    return AuditListResponse(
        items=[AuditEventRead.model_validate(event) for event in events],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/{project_id}/files",
    response_model=FileRead,
    status_code=status.HTTP_201_CREATED,
)
def upload_file_endpoint(
    project_id: uuid.UUID,
    db: DbSession,
    storage: Storage,
    settings: AppSettings,
    file: Annotated[UploadFile, File()],
) -> FileRead:
    record = upload_file(db, storage, settings, project_id, file)
    return to_file_read(record)


@router.get("/{project_id}/files", response_model=FileListResponse)
def list_project_files_endpoint(
    project_id: uuid.UUID,
    db: DbSession,
    q: Annotated[str | None, Query(max_length=150)] = None,
) -> FileListResponse:
    items, total = list_project_files(db, project_id, q=q)
    return FileListResponse(items=[to_file_read(item) for item in items], total=total)
