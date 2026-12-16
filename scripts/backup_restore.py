"""Respaldo y restauracion verificable de los datos locales de ARQ-AI.

Uso:
    .\\.venv\\Scripts\\python.exe scripts\\backup_restore.py backup
    .\\.venv\\Scripts\\python.exe scripts\\backup_restore.py restore RESPALDO.zip --force

El respaldo es un ZIP con:
- ``manifest.json``: fecha UTC, lista de archivos con tamano y SHA-256,
  bases SQLite incluidas y advertencias.
- ``data/...``: copia de los archivos de ``data/``. Las bases SQLite se
  copian con la API de respaldo en linea de ``sqlite3`` (consistente aunque
  el backend este en ejecucion) y se les verifica ``PRAGMA integrity_check``.

Reglas:
- No se incluyen secretos (``.env`` vive fuera de ``data/``).
- La restauracion valida rutas (sin ``..`` ni rutas absolutas), checksums e
  integridad SQLite antes de reemplazar nada. Si el destino tiene datos y no
  se usa ``--force``, se niega. Con ``--force`` crea antes un respaldo de
  seguridad en ``pre-restore/`` junto al archivo restaurado.
- PostgreSQL no se respalda con este script; el manifiesto lo advierte y
  corresponde usar ``pg_dump``/``pg_restore``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import uuid
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from typing import IO, Any

MANIFEST_NAME = "manifest.json"
ARCHIVE_FORMAT = 1
ARCHIVE_PREFIX = "data/"
SQLITE_SUFFIXES = {".db", ".sqlite", ".sqlite3"}
SQLITE_SIDE_SUFFIXES = ("-wal", "-shm", "-journal")
CHUNK_SIZE = 1024 * 1024


class BackupError(RuntimeError):
    """Error controlado de respaldo o restauracion."""


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(CHUNK_SIZE):
            digest.update(chunk)
    return digest.hexdigest()


def _hash_stream(stream: IO[bytes]) -> str:
    digest = hashlib.sha256()
    while chunk := stream.read(CHUNK_SIZE):
        digest.update(chunk)
    return digest.hexdigest()


def _timestamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%d-%H%M%S")


def _is_sqlite_sidecar(path: Path) -> bool:
    return path.name.endswith(SQLITE_SIDE_SUFFIXES)


def _is_sqlite_db(path: Path) -> bool:
    return path.suffix.lower() in SQLITE_SUFFIXES


def _read_database_url(env_file: Path | None) -> str | None:
    if env_file is None or not env_file.is_file():
        return None
    try:
        lines = env_file.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        if key.strip().upper() == "DATABASE_URL":
            return value.strip().strip('"').strip("'") or None
    return None


def _database_scheme(url: str | None) -> str | None:
    if not url or "://" not in url:
        return None
    prefix = url.split("://", 1)[0].strip().lower()
    return prefix.split("+", 1)[0] or None


def _sqlite_integrity(path: Path) -> str:
    """Devuelve el resultado de ``PRAGMA integrity_check`` o lanza BackupError."""
    try:
        uri = f"{path.resolve().as_uri()}?mode=ro"
        connection = sqlite3.connect(uri, uri=True, timeout=10)
    except sqlite3.Error as exc:
        raise BackupError(f"No se pudo abrir la base SQLite {path.name}: {exc}") from exc
    try:
        rows = connection.execute("PRAGMA integrity_check").fetchall()
    except sqlite3.Error as exc:
        raise BackupError(f"No se pudo verificar la base SQLite {path.name}: {exc}") from exc
    finally:
        connection.close()
    result = "; ".join(str(row[0]) for row in rows) if rows else "sin resultado"
    if result.lower() != "ok":
        raise BackupError(f"La base SQLite {path.name} no paso integrity_check: {result}")
    return result


def _snapshot_sqlite(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        source_connection = sqlite3.connect(str(source), timeout=10)
    except sqlite3.Error as exc:
        raise BackupError(f"No se pudo abrir la base SQLite {source.name}: {exc}") from exc
    try:
        target_connection = sqlite3.connect(str(destination))
        try:
            source_connection.backup(target_connection)
        finally:
            target_connection.close()
    except sqlite3.Error as exc:
        raise BackupError(f"No se pudo copiar la base SQLite {source.name}: {exc}") from exc
    finally:
        source_connection.close()
    _sqlite_integrity(destination)


def _entry(arcname: str, path: Path) -> dict[str, Any]:
    return {"path": arcname, "size_bytes": path.stat().st_size, "sha256": _sha256_file(path)}


def _validate_member_name(name: str) -> None:
    if name == MANIFEST_NAME:
        return
    if not name.startswith(ARCHIVE_PREFIX) or "\\" in name:
        raise BackupError(f"Entrada no permitida en el respaldo: {name!r}")
    parts = name.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise BackupError(f"Ruta no permitida en el respaldo: {name!r}")
    if len(parts) < 2:
        raise BackupError(f"Entrada de datos incompleta en el respaldo: {name!r}")


def create_backup(
    data_dir: Path | str,
    output_dir: Path | str,
    *,
    env_file: Path | str | None = None,
    label: str | None = None,
) -> Path:
    """Crea un ZIP de respaldo verificable y devuelve su ruta."""
    data_dir = Path(data_dir).resolve()
    output_dir = Path(output_dir).resolve()
    env_path = Path(env_file).resolve() if env_file is not None else None

    if not data_dir.is_dir():
        raise BackupError(f"No existe el directorio de datos: {data_dir}")
    if output_dir == data_dir or output_dir.is_relative_to(data_dir):
        raise BackupError("El directorio de salida no puede estar dentro del directorio de datos")

    scheme = _database_scheme(_read_database_url(env_path))
    warnings: list[str] = []
    if scheme == "postgresql":
        warnings.append(
            "DATABASE_URL apunta a PostgreSQL: este respaldo solo incluye archivos de data/. "
            "Use pg_dump/pg_restore para la base de datos."
        )
    elif scheme and scheme != "sqlite":
        warnings.append(
            f"Motor de base de datos no reconocido ({scheme}): solo se respaldan archivos de data/."
        )

    output_dir.mkdir(parents=True, exist_ok=True)
    stamp = _timestamp()
    safe_label = ""
    if label:
        cleaned = "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in label).strip("-")
        if cleaned:
            safe_label = f"-{cleaned[:40]}"
    archive = output_dir / f"arqai-backup-{stamp}{safe_label}.zip"
    suffix = 2
    while archive.exists():
        archive = output_dir / f"arqai-backup-{stamp}{safe_label}-{suffix}.zip"
        suffix += 1
    temporary_zip = archive.with_name(f".{archive.name}.tmp")

    files: list[dict[str, Any]] = []
    databases: list[dict[str, Any]] = []
    total_bytes = 0
    try:
        with (
            tempfile.TemporaryDirectory(prefix="arqai-backup-") as temp_dir,
            zipfile.ZipFile(temporary_zip, "w", zipfile.ZIP_DEFLATED) as bundle,
        ):
            temp_path = Path(temp_dir)
            for path in sorted(data_dir.rglob("*")):
                if not path.is_file() or _is_sqlite_sidecar(path):
                    continue
                relative = path.relative_to(data_dir).as_posix()
                arcname = f"{ARCHIVE_PREFIX}{relative}"
                if _is_sqlite_db(path):
                    snapshot = temp_path / relative
                    _snapshot_sqlite(path, snapshot)
                    bundle.write(snapshot, arcname)
                    files.append(_entry(arcname, snapshot))
                    databases.append({"path": relative, "engine": "sqlite", "integrity": "ok"})
                else:
                    bundle.write(path, arcname)
                    files.append(_entry(arcname, path))
                total_bytes += int(files[-1]["size_bytes"])

            manifest: dict[str, Any] = {
                "format": ARCHIVE_FORMAT,
                "tool": "ARQ-AI backup",
                "created_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
                "source_data_dir": data_dir.name,
                "database_url_scheme": scheme,
                "databases": databases,
                "warnings": warnings,
                "total_files": len(files),
                "total_bytes": total_bytes,
                "files": files,
            }
            bundle.writestr(
                MANIFEST_NAME,
                json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
            )
        os.replace(temporary_zip, archive)
    except Exception:
        temporary_zip.unlink(missing_ok=True)
        raise
    return archive


def verify_backup(archive: Path | str) -> dict[str, Any]:
    """Valida estructura, rutas y checksums de un respaldo y devuelve el manifiesto."""
    archive = Path(archive).resolve()
    if not archive.is_file():
        raise BackupError(f"No existe el archivo de respaldo: {archive}")
    try:
        with zipfile.ZipFile(archive) as bundle:
            names = bundle.namelist()
            if len(names) != len(set(names)):
                raise BackupError("El respaldo contiene entradas duplicadas")
            if MANIFEST_NAME not in names:
                raise BackupError("El respaldo no contiene manifest.json")
            for name in names:
                _validate_member_name(name)
            try:
                manifest = json.loads(bundle.read(MANIFEST_NAME).decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise BackupError("El manifiesto del respaldo no es JSON valido") from exc
            if not isinstance(manifest, dict) or manifest.get("format") != ARCHIVE_FORMAT:
                raise BackupError("Formato de respaldo no soportado")
            entries = manifest.get("files")
            if not isinstance(entries, list):
                raise BackupError("El manifiesto no declara la lista de archivos")

            declared: dict[str, dict[str, Any]] = {}
            for raw_entry in entries:
                if not isinstance(raw_entry, dict):
                    raise BackupError("Entrada de manifiesto invalida")
                path = raw_entry.get("path")
                if not isinstance(path, str) or path == MANIFEST_NAME:
                    raise BackupError("Entrada de manifiesto con ruta invalida")
                _validate_member_name(path)
                if path in declared:
                    raise BackupError(f"Archivo duplicado en el manifiesto: {path}")
                if not isinstance(raw_entry.get("sha256"), str):
                    raise BackupError(f"Falta SHA-256 para {path}")
                declared[path] = raw_entry

            actual = {name for name in names if name != MANIFEST_NAME}
            if actual != set(declared):
                missing = sorted(actual - set(declared))
                extra = sorted(set(declared) - actual)
                raise BackupError(
                    "El contenido del respaldo no coincide con el manifiesto "
                    f"(no declarados: {missing[:3]}, ausentes: {extra[:3]})"
                )

            for path, raw_entry in declared.items():
                with bundle.open(path) as stream:
                    digest = _hash_stream(stream)
                expected = str(raw_entry["sha256"])
                if digest != expected:
                    raise BackupError(f"Checksum invalido para {path}")
                size = raw_entry.get("size_bytes")
                if isinstance(size, int) and size != bundle.getinfo(path).file_size:
                    raise BackupError(f"Tamano invalido para {path}")
                declared[path] = raw_entry
    except zipfile.BadZipFile as exc:
        raise BackupError("El archivo de respaldo no es un ZIP valido") from exc

    manifest["files"] = entries
    return manifest


def restore_backup(
    archive: Path | str,
    data_dir: Path | str,
    *,
    force: bool = False,
    pre_restore_backup: bool = True,
    env_file: Path | str | None = None,
) -> dict[str, Any]:
    """Restaura un respaldo en ``data_dir`` tras validarlo por completo."""
    archive = Path(archive).resolve()
    data_dir = Path(data_dir).resolve()
    env_path = Path(env_file).resolve() if env_file is not None else None
    manifest = verify_backup(archive)

    if data_dir.exists() and not data_dir.is_dir():
        raise BackupError(f"El destino existe y no es un directorio: {data_dir}")
    has_data = data_dir.is_dir() and any(data_dir.iterdir())
    if has_data and not force:
        raise BackupError(
            f"El directorio de datos no esta vacio: {data_dir}. "
            "Use --force para reemplazarlo (se creara un respaldo previo)."
        )

    parent = data_dir.parent
    parent.mkdir(parents=True, exist_ok=True)
    pre_restore_archive: Path | None = None
    if has_data and pre_restore_backup:
        pre_restore_archive = create_backup(
            data_dir,
            archive.parent / "pre-restore",
            env_file=env_path,
            label="pre-restore",
        )

    temp_root = Path(tempfile.mkdtemp(prefix=f".{data_dir.name}.restore-", dir=parent))
    staged = temp_root / "data"
    staged.mkdir(parents=True, exist_ok=True)
    displaced: Path | None = None
    try:
        with zipfile.ZipFile(archive) as bundle:
            for raw_entry in manifest["files"]:
                path = str(raw_entry["path"])
                relative = path[len(ARCHIVE_PREFIX) :]
                target = (staged / relative).resolve()
                if not target.is_relative_to(staged.resolve()):
                    raise BackupError(f"Ruta fuera del destino: {path}")
                target.parent.mkdir(parents=True, exist_ok=True)
                digest = hashlib.sha256()
                with bundle.open(path) as source, target.open("wb") as destination:
                    while chunk := source.read(CHUNK_SIZE):
                        digest.update(chunk)
                        destination.write(chunk)
                if digest.hexdigest() != str(raw_entry["sha256"]):
                    raise BackupError(f"Checksum invalido al extraer {path}")

        for database in manifest.get("databases", []):
            if not isinstance(database, dict) or database.get("engine") != "sqlite":
                continue
            relative = str(database.get("path", ""))
            db_path = (staged / relative).resolve()
            if not db_path.is_relative_to(staged.resolve()) or not db_path.is_file():
                raise BackupError(f"Base SQLite declarada no encontrada en el respaldo: {relative}")
            _sqlite_integrity(db_path)

        if data_dir.exists():
            displaced = data_dir.with_name(f"{data_dir.name}.replaced-{uuid.uuid4().hex[:8]}")
            data_dir.rename(displaced)
        try:
            staged.rename(data_dir)
        except Exception:
            if displaced is not None and not data_dir.exists():
                displaced.rename(data_dir)
            raise
        if displaced is not None:
            shutil.rmtree(displaced, ignore_errors=True)
    except BackupError:
        raise
    except OSError as exc:
        raise BackupError(f"No se pudo restaurar el respaldo: {exc}") from exc
    finally:
        shutil.rmtree(temp_root, ignore_errors=True)

    return {
        "archive": str(archive),
        "data_dir": str(data_dir),
        "restored_files": len(manifest["files"]),
        "total_bytes": int(manifest.get("total_bytes", 0)),
        "databases": manifest.get("databases", []),
        "pre_restore_archive": str(pre_restore_archive) if pre_restore_archive else None,
        "warnings": manifest.get("warnings", []),
    }


def _format_size(total_bytes: int) -> str:
    value = float(total_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024
    return f"{total_bytes} B"


def _configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except OSError:
            pass


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Respaldo y restauracion verificable de datos locales de ARQ-AI."
    )
    commands = parser.add_subparsers(dest="command", required=True)

    backup = commands.add_parser("backup", help="Crear un respaldo ZIP de data/")
    backup.add_argument("--data-dir", default="data", help="Directorio de datos (data)")
    backup.add_argument("--output", default="backups", help="Directorio de salida (backups)")
    backup.add_argument("--env-file", default=".env", help="Archivo .env para detectar la BD")
    backup.add_argument("--label", default=None, help="Etiqueta opcional para el nombre")

    restore = commands.add_parser("restore", help="Restaurar un respaldo ZIP en data/")
    restore.add_argument("archive", help="Archivo ZIP de respaldo")
    restore.add_argument("--data-dir", default="data", help="Directorio de destino (data)")
    restore.add_argument(
        "--force",
        action="store_true",
        help="Reemplazar data/ si no esta vacio (crea respaldo previo)",
    )
    restore.add_argument(
        "--no-pre-restore-backup",
        action="store_true",
        help="No crear respaldo previo al reemplazar con --force",
    )
    restore.add_argument("--env-file", default=".env", help="Archivo .env para advertencias")
    return parser


def main(argv: list[str] | None = None) -> int:
    _configure_stdout()
    args = _build_parser().parse_args(argv)
    try:
        if args.command == "backup":
            archive = create_backup(
                args.data_dir,
                args.output,
                env_file=args.env_file,
                label=args.label,
            )
            manifest = verify_backup(archive)
            print(f"Respaldo creado: {archive}")
            print(
                f"Archivos: {manifest['total_files']} "
                f"({_format_size(int(manifest['total_bytes']))})"
            )
            databases = manifest.get("databases", [])
            if databases:
                print("Bases SQLite incluidas: " + ", ".join(str(db["path"]) for db in databases))
            for warning in manifest.get("warnings", []):
                print(f"ADVERTENCIA: {warning}")
            return 0

        result = restore_backup(
            args.archive,
            args.data_dir,
            force=bool(args.force),
            pre_restore_backup=not bool(args.no_pre_restore_backup),
            env_file=args.env_file,
        )
        print(f"Restauracion completada en: {result['data_dir']}")
        print(
            f"Archivos restaurados: {result['restored_files']} "
            f"({_format_size(int(result['total_bytes']))})"
        )
        if result["pre_restore_archive"]:
            print(f"Respaldo previo: {result['pre_restore_archive']}")
        for warning in result["warnings"]:
            print(f"ADVERTENCIA: {warning}")
        return 0
    except BackupError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
