"""Pruebas de respaldo y restauracion verificable de data/."""

from __future__ import annotations

import json
import sqlite3
import zipfile
from pathlib import Path

import pytest

from scripts.backup_restore import (
    BackupError,
    create_backup,
    main,
    restore_backup,
    verify_backup,
)


def _make_database(path: Path) -> None:
    connection = sqlite3.connect(str(path))
    try:
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("CREATE TABLE projects (id TEXT PRIMARY KEY, name TEXT NOT NULL)")
        connection.execute("INSERT INTO projects (id, name) VALUES ('p1', 'Vivienda')")
        connection.commit()
    finally:
        connection.close()


def _make_data_dir(base: Path) -> Path:
    data_dir = base / "data"
    project_dir = data_dir / "projects" / "p1" / "originals"
    project_dir.mkdir(parents=True)
    (project_dir / "plano.dxf").write_bytes(b"0\nSECTION\n2\nHEADER\n0\nEOF\n")
    (data_dir / "projects" / "p1" / "manifests").mkdir(parents=True)
    (data_dir / "projects" / "p1" / "manifests" / "project.json").write_text(
        json.dumps({"name": "Vivienda"}), encoding="utf-8"
    )
    _make_database(data_dir / "arqai_dev.db")
    return data_dir


def test_backup_and_restore_roundtrip(tmp_path: Path) -> None:
    data_dir = _make_data_dir(tmp_path)
    env_file = tmp_path / ".env"
    env_file.write_text(
        "DATABASE_URL=sqlite:///./data/arqai_dev.db\nAPI_TOKEN=no-debe-incluirse\n",
        encoding="utf-8",
    )

    archive = create_backup(data_dir, tmp_path / "backups", env_file=env_file)
    assert archive.is_file()
    assert archive.parent == tmp_path / "backups"

    manifest = verify_backup(archive)
    paths = {entry["path"] for entry in manifest["files"]}
    assert "data/arqai_dev.db" in paths
    assert "data/projects/p1/originals/plano.dxf" in paths
    assert "data/projects/p1/manifests/project.json" in paths
    assert not any(path.endswith(("-wal", "-shm", "-journal")) for path in paths)
    assert manifest["database_url_scheme"] == "sqlite"
    assert manifest["warnings"] == []
    assert manifest["databases"] == [
        {"path": "arqai_dev.db", "engine": "sqlite", "integrity": "ok"}
    ]
    assert manifest["total_files"] == len(manifest["files"]) == 3
    assert manifest["total_bytes"] == sum(entry["size_bytes"] for entry in manifest["files"])

    with zipfile.ZipFile(archive) as bundle:
        assert "manifest.json" in bundle.namelist()
        for name in bundle.namelist():
            if name.endswith(".env"):
                continue
            assert "API_TOKEN" not in bundle.read(name).decode("utf-8", "ignore")

    target = tmp_path / "restored"
    result = restore_backup(archive, target)
    assert result["restored_files"] == 3
    assert result["pre_restore_archive"] is None
    assert (target / "projects" / "p1" / "originals" / "plano.dxf").read_bytes().startswith(
        b"0\nSECTION"
    )
    connection = sqlite3.connect(str(target / "arqai_dev.db"))
    try:
        assert connection.execute("SELECT name FROM projects WHERE id = 'p1'").fetchone() == (
            "Vivienda",
        )
    finally:
        connection.close()
    assert not list(tmp_path.glob(".restored.restore-*"))


def test_backup_skips_old_sqlite_sidecars(tmp_path: Path) -> None:
    data_dir = _make_data_dir(tmp_path)
    (data_dir / "arqai_dev.db-wal").write_bytes(b"restos")
    archive = create_backup(data_dir, tmp_path / "backups", env_file=tmp_path / "missing.env")
    manifest = verify_backup(archive)
    paths = {entry["path"] for entry in manifest["files"]}
    assert "data/arqai_dev.db-wal" not in paths


def test_restore_requires_force_and_keeps_pre_restore_backup(tmp_path: Path) -> None:
    data_dir = _make_data_dir(tmp_path)
    archive = create_backup(data_dir, tmp_path / "backups")

    target = tmp_path / "destino"
    target.mkdir()
    (target / "marca.txt").write_text("dato previo", encoding="utf-8")

    with pytest.raises(BackupError, match="--force"):
        restore_backup(archive, target)
    assert (target / "marca.txt").read_text(encoding="utf-8") == "dato previo"

    result = restore_backup(archive, target, force=True)
    assert result["pre_restore_archive"] is not None
    pre_restore = Path(result["pre_restore_archive"])
    assert pre_restore.is_file()
    assert pre_restore.parent == tmp_path / "backups" / "pre-restore"
    previous_manifest = verify_backup(pre_restore)
    previous_paths = {entry["path"] for entry in previous_manifest["files"]}
    assert "data/marca.txt" in previous_paths
    assert not (target / "marca.txt").exists()
    assert (target / "projects" / "p1" / "originals" / "plano.dxf").is_file()


def test_verify_rejects_corrupted_checksum(tmp_path: Path) -> None:
    data_dir = _make_data_dir(tmp_path)
    archive = create_backup(data_dir, tmp_path / "backups")
    corrupted = tmp_path / "corrupto.zip"

    with zipfile.ZipFile(archive) as source, zipfile.ZipFile(corrupted, "w") as target:
        for info in source.infolist():
            data = source.read(info.filename)
            if info.filename.endswith("plano.dxf"):
                data = data.replace(b"HEADER", b"MANIPULADO")
            target.writestr(info.filename, data)

    with pytest.raises(BackupError, match="Checksum invalido"):
        verify_backup(corrupted)

    destination = tmp_path / "destino-inalterado"
    with pytest.raises(BackupError):
        restore_backup(corrupted, destination)
    assert not destination.exists()


def test_verify_rejects_path_traversal_and_missing_files(tmp_path: Path) -> None:
    malicious = tmp_path / "malicioso.zip"
    manifest = {
        "format": 1,
        "files": [
            {"path": "data/../evil.txt", "size_bytes": 1, "sha256": "0" * 64},
        ],
        "databases": [],
    }
    with zipfile.ZipFile(malicious, "w") as bundle:
        bundle.writestr("manifest.json", json.dumps(manifest))
        bundle.writestr("data/../evil.txt", "x")

    with pytest.raises(BackupError, match="no permitida"):
        verify_backup(malicious)

    incomplete = tmp_path / "incompleto.zip"
    manifest = {
        "format": 1,
        "files": [{"path": "data/declarado.txt", "size_bytes": 1, "sha256": "0" * 64}],
        "databases": [],
    }
    with zipfile.ZipFile(incomplete, "w") as bundle:
        bundle.writestr("manifest.json", json.dumps(manifest))
        bundle.writestr("data/extra.txt", "x")

    with pytest.raises(BackupError, match="no coincide"):
        verify_backup(incomplete)


def test_backup_warns_when_database_is_postgresql(tmp_path: Path) -> None:
    data_dir = _make_data_dir(tmp_path)
    env_file = tmp_path / ".env"
    env_file.write_text(
        "DATABASE_URL=postgresql+psycopg://user:pass@localhost:5432/arqai\n",
        encoding="utf-8",
    )
    archive = create_backup(data_dir, tmp_path / "backups", env_file=env_file)
    manifest = verify_backup(archive)
    assert manifest["database_url_scheme"] == "postgresql"
    assert any("PostgreSQL" in warning for warning in manifest["warnings"])
    assert manifest["total_files"] == 3


def test_backup_rejects_output_inside_data_dir(tmp_path: Path) -> None:
    data_dir = _make_data_dir(tmp_path)
    with pytest.raises(BackupError, match="salida"):
        create_backup(data_dir, data_dir / "backups")


def test_cli_roundtrip(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    data_dir = _make_data_dir(tmp_path)
    output = tmp_path / "backups"
    assert (
        main(
            [
                "backup",
                "--data-dir",
                str(data_dir),
                "--output",
                str(output),
                "--env-file",
                str(tmp_path / "no-existe.env"),
                "--label",
                "prueba",
            ]
        )
        == 0
    )
    created = capsys.readouterr().out
    assert "Respaldo creado" in created
    archive = next(output.glob("arqai-backup-*-prueba.zip"))

    destination = tmp_path / "destino"
    assert main(["restore", str(archive), "--data-dir", str(destination)]) == 0
    assert "Restauracion completada" in capsys.readouterr().out
    assert (destination / "arqai_dev.db").is_file()

    assert main(["restore", str(archive), "--data-dir", str(destination)]) == 1
    assert "ERROR" in capsys.readouterr().err
