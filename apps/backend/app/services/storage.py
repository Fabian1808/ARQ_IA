"""Almacenamiento local confinado por proyecto.

Reglas (Master Plan §15):
- ``originals/`` es de solo lectura para la aplicacion (nunca se sobrescribe).
- ``working/`` contiene copias de trabajo.
- Los demas directorios guardan exportaciones, reportes, previsualizaciones,
  referencias y manifiestos.
- Toda ruta se valida y confina al directorio del proyecto.
"""

import json
from pathlib import Path
from typing import Any
from uuid import UUID

from app.core.errors import PathSecurityError

PROJECT_SUBDIRS: tuple[str, ...] = (
    "originals",
    "working",
    "exports",
    "reports",
    "previews",
    "references",
    "manifests",
)


class ProjectStorage:
    """Gestiona la estructura ``data/projects/<project_id>/``."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root).resolve()
        self.projects_root = (self.root / "projects").resolve()

    def ensure_root(self) -> None:
        self.projects_root.mkdir(parents=True, exist_ok=True)

    def project_dir(self, project_id: UUID) -> Path:
        candidate = (self.projects_root / str(project_id)).resolve()
        self._assert_within(self.projects_root, candidate)
        return candidate

    def create_project_structure(self, project_id: UUID) -> Path:
        base = self.project_dir(project_id)
        for subdir in PROJECT_SUBDIRS:
            (base / subdir).mkdir(parents=True, exist_ok=True)
        return base

    def project_path(self, project_id: UUID, kind: str, filename: str) -> Path:
        """Resuelve una ruta segura dentro de una subcarpeta permitida."""
        if kind not in PROJECT_SUBDIRS:
            raise PathSecurityError("Subcarpeta de proyecto no permitida")
        self._validate_plain_filename(filename)
        base = (self.project_dir(project_id) / kind).resolve()
        candidate = (base / filename).resolve()
        self._assert_within(base, candidate)
        return candidate

    def write_manifest(self, project_id: UUID, name: str, payload: dict[str, Any]) -> Path:
        self._validate_plain_filename(name)
        manifests_dir = self.project_dir(project_id) / "manifests"
        manifests_dir.mkdir(parents=True, exist_ok=True)
        target = (manifests_dir / name).resolve()
        self._assert_within(manifests_dir.resolve(), target)
        target.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True),
            encoding="utf-8",
        )
        return target

    @staticmethod
    def _validate_plain_filename(filename: str) -> None:
        if not filename or Path(filename).name != filename or filename in {".", ".."}:
            raise PathSecurityError("Nombre de archivo no permitido")
        if "/" in filename or "\\" in filename:
            raise PathSecurityError("Nombre de archivo no permitido")

    @staticmethod
    def _assert_within(base: Path, candidate: Path) -> None:
        if not candidate.is_relative_to(base):
            raise PathSecurityError("Ruta fuera del directorio autorizado del proyecto")
