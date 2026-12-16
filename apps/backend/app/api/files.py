"""Endpoints de consulta de archivos."""

import uuid

from fastapi import APIRouter

from app.api.deps import DbSession
from app.schemas.file import FileRead
from app.services.files import get_file, to_file_read

router = APIRouter(prefix="/files", tags=["files"])


@router.get("/{file_id}", response_model=FileRead)
def get_file_endpoint(file_id: uuid.UUID, db: DbSession) -> FileRead:
    return to_file_read(get_file(db, file_id))
