"""Carga segura de archivos y metadatos."""

import hashlib
import logging
import shutil
import uuid
from pathlib import Path
from typing import Any
from uuid import UUID

from fastapi import UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import (
    ConflictError,
    InvalidInputError,
    NotFoundError,
    PayloadTooLargeError,
)
from app.models.entities import FileVersion, StoredFile, Task, utcnow
from app.schemas.file import FileRead, FileVersionRead
from app.services.audit import record_audit_event
from app.services.filters import clean_search
from app.services.projects import get_project
from app.services.storage import ProjectStorage
from app.services.validation import (
    sanitize_filename,
    validate_extension,
    validate_file_content,
)

logger = logging.getLogger(__name__)

CHUNK_SIZE = 1024 * 1024
ACTIVE_TASK_STATUSES = ("pending", "running", "cancelling")


def version_stored_name(file_id: UUID, extension: str, version_number: int) -> str:
    """Nombre estable en disco; la version 1 conserva el formato historico."""
    if version_number <= 1:
        return f"{file_id}{extension}"
    return f"{file_id}.v{version_number}{extension}"


def _assert_no_active_tasks(db: Session, file_id: UUID) -> None:
    active_tasks = (
        db.scalar(
            select(func.count())
            .select_from(Task)
            .where(
                Task.file_id == file_id,
                Task.status.in_(ACTIVE_TASK_STATUSES),
            )
        )
        or 0
    )
    if active_tasks:
        raise ConflictError(
            "No se puede modificar un archivo con analisis en curso",
            details={"file_id": str(file_id), "active_tasks": active_tasks},
        )


def _relative_project_path(storage: ProjectStorage, project_id: UUID, path: Path) -> str:
    return path.relative_to(storage.project_dir(project_id)).as_posix()


def _resolve_relative(storage: ProjectStorage, project_id: UUID, relative_path: str) -> Path | None:
    parts = relative_path.replace("\\", "/").split("/")
    if len(parts) != 2 or parts[0] not in {"originals", "working"}:
        return None
    try:
        return storage.project_path(project_id, parts[0], parts[1])
    except Exception:  # noqa: BLE001  (ruta invalida o fuera del proyecto)
        return None


def _get_version(
    db: Session, file_id: UUID, version_number: int
) -> FileVersion | None:
    return db.scalar(
        select(FileVersion).where(
            FileVersion.file_id == file_id,
            FileVersion.version_number == version_number,
        )
    )


def resolve_working_path(
    db: Session,
    storage: ProjectStorage,
    record: StoredFile,
    version_number: int | None = None,
) -> Path:
    """Devuelve la copia de trabajo de la version indicada o de la actual."""
    target = record.current_version if version_number is None else version_number
    version = _get_version(db, record.id, target)
    if version is not None:
        resolved = _resolve_relative(storage, record.project_id, version.working_path)
        if resolved is not None:
            return resolved
    return storage.project_path(
        record.project_id,
        "working",
        version_stored_name(record.id, record.extension, target),
    )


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


def upload_file_version(
    db: Session,
    storage: ProjectStorage,
    settings: Settings,
    file_id: UUID,
    upload: UploadFile,
) -> StoredFile:
    """Agrega una nueva version del archivo sin sobrescribir las anteriores."""
    record = get_file(db, file_id)
    project = get_project(db, record.project_id)
    _assert_no_active_tasks(db, file_id)

    filename = sanitize_filename(upload.filename)
    extension, media_type = validate_extension(filename)
    if extension != record.extension:
        raise InvalidInputError(
            "La nueva version debe conservar la extension del archivo",
            details={"expected": record.extension, "received": extension},
        )

    base_dir = storage.create_project_structure(project.id)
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
        if sha256 == record.sha256:
            raise ConflictError(
                "El contenido es identico a la version actual",
                details={
                    "file_id": str(file_id),
                    "version": record.current_version,
                    "sha256": sha256,
                },
            )

        max_version = (
            db.scalar(
                select(func.max(FileVersion.version_number)).where(
                    FileVersion.file_id == file_id
                )
            )
            or record.current_version
        )
        version_number = max(record.current_version, max_version) + 1
        stored_name = version_stored_name(record.id, extension, version_number)
        original_path = storage.project_path(project.id, "originals", stored_name)
        working_path = storage.project_path(project.id, "working", stored_name)
        if original_path.exists() or working_path.exists():
            raise ConflictError(
                "Ya existe una copia local para la nueva version",
                details={"file_id": str(file_id), "version": version_number},
            )

        shutil.move(str(tmp_path), str(original_path))
        shutil.copy2(original_path, working_path)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise

    previous_sha256 = record.sha256
    previous_version = record.current_version
    now = utcnow()
    original_rel = _relative_project_path(storage, project.id, original_path)
    working_rel = _relative_project_path(storage, project.id, working_path)
    manifest_path = storage.project_path(project.id, "manifests", f"{file_id}.json")
    previous_manifest = (
        manifest_path.read_text(encoding="utf-8") if manifest_path.is_file() else None
    )
    manifest: dict[str, Any] = {
        "file_id": str(file_id),
        "project_id": str(project.id),
        "filename": filename,
        "extension": extension,
        "media_type": media_type,
        "size_bytes": size_bytes,
        "sha256": sha256,
        "version": version_number,
        "previous_sha256": previous_sha256,
        "status": "ready",
        "original_path": original_rel,
        "working_path": working_rel,
        "created_at": record.created_at.isoformat(),
        "version_created_at": now.isoformat(),
    }

    try:
        storage.write_manifest(project.id, f"{file_id}.json", manifest)
        record.filename = filename
        record.extension = extension
        record.media_type = media_type
        record.size_bytes = size_bytes
        record.sha256 = sha256
        record.current_version = version_number
        record.status = "ready"
        db.add(
            FileVersion(
                file_id=file_id,
                version_number=version_number,
                sha256=sha256,
                size_bytes=size_bytes,
                original_path=original_rel,
                working_path=working_rel,
                created_by="local_user",
                created_at=now,
            )
        )
        record_audit_event(
            db,
            action="file.version_created",
            entity_type="file",
            entity_id=str(file_id),
            project_id=project.id,
            details={
                "filename": filename,
                "previous_version": previous_version,
                "version": version_number,
                "previous_sha256": previous_sha256,
                "sha256": sha256,
                "size_bytes": size_bytes,
                "hash_changed": True,
            },
        )
        db.commit()
    except Exception:
        db.rollback()
        original_path.unlink(missing_ok=True)
        working_path.unlink(missing_ok=True)
        if previous_manifest is None:
            manifest_path.unlink(missing_ok=True)
        else:
            manifest_path.write_text(previous_manifest, encoding="utf-8")
        raise

    db.refresh(record)
    logger.info(
        "Nueva version de archivo id=%s proyecto=%s version=%s sha256=%s",
        file_id,
        project.id,
        version_number,
        sha256,
    )
    return record


def list_file_versions(
    db: Session, file_id: UUID
) -> tuple[list[FileVersionRead], int, int]:
    """Lista las versiones del archivo con la comparacion de hashes."""
    record = get_file(db, file_id)
    versions = list(
        db.scalars(
            select(FileVersion)
            .where(FileVersion.file_id == file_id)
            .order_by(FileVersion.version_number.asc())
        )
    )
    previous_sha256: dict[int, str] = {}
    for version in versions:
        previous_sha256[version.version_number] = version.sha256

    items: list[FileVersionRead] = []
    for version in reversed(versions):
        prior = previous_sha256.get(version.version_number - 1)
        items.append(
            FileVersionRead(
                id=version.id,
                file_id=version.file_id,
                version_number=version.version_number,
                sha256=version.sha256,
                size_bytes=version.size_bytes,
                created_by=version.created_by,
                created_at=version.created_at,
                is_current=version.version_number == record.current_version,
                previous_sha256=prior,
                hash_changed=None if prior is None else prior != version.sha256,
            )
        )
    return items, len(items), record.current_version


def delete_file(db: Session, storage: ProjectStorage, file_id: UUID) -> None:
    """Elimina un archivo, sus versiones y sus copias locales."""
    record = get_file(db, file_id)
    _assert_no_active_tasks(db, file_id)
    project_id = record.project_id
    filename = record.filename
    sha256 = record.sha256
    extension = record.extension
    versions = list(
        db.scalars(select(FileVersion).where(FileVersion.file_id == file_id))
    )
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

    paths: set[Path] = {
        storage.project_path(project_id, "originals", f"{file_id}{extension}"),
        storage.project_path(project_id, "working", f"{file_id}{extension}"),
    }
    for version in versions:
        for relative in (version.original_path, version.working_path):
            resolved = _resolve_relative(storage, project_id, relative)
            if resolved is not None:
                paths.add(resolved)
    paths.add(storage.project_path(project_id, "manifests", f"{file_id}.json"))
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


def list_project_files(
    db: Session, project_id: UUID, *, q: str | None = None
) -> tuple[list[StoredFile], int]:
    get_project(db, project_id)
    filters = [StoredFile.project_id == project_id]
    search = clean_search(q)
    if search:
        filters.append(StoredFile.filename.icontains(search, autoescape=True))
    total = db.scalar(select(func.count()).select_from(StoredFile).where(*filters)) or 0
    items = list(
        db.scalars(
            select(StoredFile)
            .where(*filters)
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
    "list_file_versions",
    "list_project_files",
    "resolve_working_path",
    "to_file_read",
    "upload_file",
    "upload_file_version",
    "version_stored_name",
]
