"""Carga segura de archivos y metadatos."""

import hashlib
import logging
import shutil
import uuid
from typing import Any
from uuid import UUID

from fastapi import UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import ConflictError, NotFoundError, PayloadTooLargeError
from app.models.entities import FileVersion, StoredFile, Task, utcnow
from app.schemas.file import FileRead
from app.services.audit import record_audit_event
from app.services.projects import get_project
from app.services.storage import ProjectStorage
from app.services.validation import (
    sanitize_filename,
    validate_extension,
    validate_file_content,
)

logger = logging.getLogger(__name__)

CHUNK_SIZE = 1024 * 1024


def upload_file(
    db: Session,
    storage: ProjectStorage,
    settings: Settings,
    project_id: UUID,
    upload: UploadFile,
) -> StoredFile:
    """Valida, almacena y registra un archivo en ``originals/`` y ``working/``."""
    project = get_project(db, project_id)
    filename = sanitize_filename(upload.filename)
    extension, media_type = validate_extension(filename)

    base_dir = storage.create_project_structure(project_id)
    tmp_path = base_dir / "working" / f".upload-{uuid.uuid4().hex}.tmp"

    hasher = hashlib.sha256()
    size_bytes = 0
    max_bytes = settings.max_upload_bytes

    try:
        with tmp_path.open("wb") as target:
            while chunk := upload.file.read(CHUNK_SIZE):
                size_bytes += len(chunk)
                if size_bytes > max_bytes:
                    raise PayloadTooLargeError(
                        f"El archivo supera el limite de {settings.max_upload_mb} MB",
                        details={"max_upload_mb": settings.max_upload_mb},
                    )
                hasher.update(chunk)
                target.write(chunk)

        validate_file_content(tmp_path, extension)
        sha256 = hasher.hexdigest()

        existing = db.scalar(
            select(StoredFile)
            .where(StoredFile.project_id == project.id, StoredFile.sha256 == sha256)
            .order_by(StoredFile.created_at.asc(), StoredFile.id.asc())
            .limit(1)
        )
        if existing is not None:
            tmp_path.unlink(missing_ok=True)
            record_audit_event(
                db,
                action="file.deduplicated",
                entity_type="file",
                entity_id=str(existing.id),
                project_id=project.id,
                details={"filename": filename, "sha256": sha256, "size_bytes": size_bytes},
            )
            db.commit()
            logger.info(
                "Carga duplicada reutiliza archivo id=%s proyecto=%s sha256=%s",
                existing.id,
                project.id,
                sha256,
            )
            return existing

        file_id = uuid.uuid4()
        stored_name = f"{file_id}{extension}"
        original_path = storage.project_path(project_id, "originals", stored_name)
        working_path = storage.project_path(project_id, "working", stored_name)

        shutil.move(str(tmp_path), str(original_path))
        shutil.copy2(original_path, working_path)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise

    now = utcnow()
    original_rel = original_path.relative_to(storage.project_dir(project_id)).as_posix()
    working_rel = working_path.relative_to(storage.project_dir(project_id)).as_posix()

    manifest: dict[str, Any] = {
        "file_id": str(file_id),
        "project_id": str(project_id),
        "filename": filename,
        "extension": extension,
        "media_type": media_type,
        "size_bytes": size_bytes,
        "sha256": sha256,
        "version": 1,
        "status": "ready",
        "original_path": original_rel,
        "working_path": working_rel,
        "created_at": now.isoformat(),
    }
    storage.write_manifest(project_id, f"{file_id}.json", manifest)

    record = StoredFile(
        id=file_id,
        project_id=project.id,
        filename=filename,
        extension=extension,
        media_type=media_type,
        size_bytes=size_bytes,
        sha256=sha256,
        current_version=1,
        status="ready",
        created_at=now,
    )
    version = FileVersion(
        file_id=file_id,
        version_number=1,
        sha256=sha256,
        size_bytes=size_bytes,
        original_path=original_rel,
        working_path=working_rel,
        created_by="local_user",
        created_at=now,
    )
    record_audit_event(
        db,
        action="file.uploaded",
        entity_type="file",
        entity_id=str(file_id),
        project_id=project.id,
        details={"filename": filename, "sha256": sha256, "size_bytes": size_bytes},
    )
    db.add(record)
    db.add(version)
    try:
        db.commit()
    except Exception:
        db.rollback()
        original_path.unlink(missing_ok=True)
        working_path.unlink(missing_ok=True)
        manifest_path = storage.project_path(project_id, "manifests", f"{file_id}.json")
        manifest_path.unlink(missing_ok=True)
        raise
    db.refresh(record)
    logger.info("Archivo cargado id=%s proyecto=%s sha256=%s", file_id, project_id, sha256)
    return record


def delete_file(db: Session, storage: ProjectStorage, file_id: UUID) -> None:
    """Elimina un archivo, sus versiones y sus copias locales."""
    record = get_file(db, file_id)
    active_tasks = (
        db.scalar(
            select(func.count())
            .select_from(Task)
            .where(
                Task.file_id == file_id,
                Task.status.in_(("pending", "running", "cancelling")),
            )
        )
        or 0
    )
    if active_tasks:
        raise ConflictError(
            "No se puede eliminar un archivo con analisis en curso",
            details={"file_id": str(file_id), "active_tasks": active_tasks},
        )
    project_id = record.project_id
    filename = record.filename
    sha256 = record.sha256
    extension = record.extension
    record_audit_event(
        db,
        action="file.deleted",
        entity_type="file",
        entity_id=str(file_id),
        project_id=project_id,
        details={"filename": filename, "sha256": sha256},
    )
    try:
        tasks = list(db.scalars(select(Task).where(Task.file_id == file_id)))
        for task in tasks:
            if isinstance(task.result, dict) and task.result.get("file_id") == str(file_id):
                updated_result = dict(task.result)
                updated_result["file_id"] = None
                task.result = updated_result
        db.delete(record)
        db.commit()
    except Exception:
        db.rollback()
        raise

    stored_name = f"{file_id}{extension}"
    paths = (
        storage.project_path(project_id, "originals", stored_name),
        storage.project_path(project_id, "working", stored_name),
        storage.project_path(project_id, "manifests", f"{file_id}.json"),
    )
    for path in paths:
        try:
            path.unlink(missing_ok=True)
        except OSError:
            logger.warning("No se pudo eliminar el archivo local %s", path)
    logger.info("Archivo eliminado id=%s proyecto=%s", file_id, project_id)


def get_file(db: Session, file_id: UUID) -> StoredFile:
    record = db.get(StoredFile, file_id)
    if record is None:
        raise NotFoundError("Archivo no encontrado", details={"file_id": str(file_id)})
    return record


def list_project_files(db: Session, project_id: UUID) -> tuple[list[StoredFile], int]:
    get_project(db, project_id)
    total = (
        db.scalar(
            select(func.count()).select_from(StoredFile).where(StoredFile.project_id == project_id)
        )
        or 0
    )
    items = list(
        db.scalars(
            select(StoredFile)
            .where(StoredFile.project_id == project_id)
            .order_by(StoredFile.created_at.desc(), StoredFile.id)
        )
    )
    return items, total


def to_file_read(record: StoredFile) -> FileRead:
    """Convierte el ORM al contrato publico (sin exponer rutas internas)."""
    return FileRead(
        id=record.id,
        project_id=record.project_id,
        filename=record.filename,
        extension=record.extension,
        media_type=record.media_type,
        size_bytes=record.size_bytes,
        sha256=record.sha256,
        version=record.current_version,
        status=record.status,
        created_at=record.created_at,
    )


__all__ = [
    "FileVersion",
    "delete_file",
    "get_file",
    "list_project_files",
    "to_file_read",
    "upload_file",
]
