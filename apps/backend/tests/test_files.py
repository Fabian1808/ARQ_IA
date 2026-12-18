"""Pruebas de carga segura de archivos y metadatos."""

import json
import uuid
from pathlib import Path

from app.models import AuditEvent, FileVersion, StoredFile
from conftest import get_state, make_dxf_bytes, sha256_of
from fastapi.testclient import TestClient
from sqlalchemy import select


def _upload(client: TestClient, project_id: str, filename: str, content: bytes):
    return client.post(
        f"/api/v1/projects/{project_id}/files",
        files={"file": (filename, content, "application/octet-stream")},
    )


def test_upload_dxf_stores_original_working_copy_manifest_and_metadata(
    client: TestClient, project_id: str
) -> None:
    content = make_dxf_bytes()
    response = _upload(client, project_id, "plano_arquitectura.dxf", content)

    assert response.status_code == 201, response.text
    body = response.json()
    file_id = uuid.UUID(body["id"])
    assert body["project_id"] == project_id
    assert body["filename"] == "plano_arquitectura.dxf"
    assert body["extension"] == ".dxf"
    assert body["size_bytes"] == len(content)
    assert body["sha256"] == sha256_of(content)
    assert body["version"] == 1
    assert body["status"] == "ready"
    assert body["created_at"].endswith(("Z", "+00:00"))

    storage = get_state(client).storage
    project_dir: Path = storage.project_dir(uuid.UUID(project_id))
    original = project_dir / "originals" / f"{file_id}.dxf"
    working = project_dir / "working" / f"{file_id}.dxf"
    manifest_path = project_dir / "manifests" / f"{file_id}.json"

    assert original.read_bytes() == content
    assert working.read_bytes() == content
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["sha256"] == body["sha256"]
    assert manifest["file_id"] == str(file_id)
    assert manifest["original_path"] == f"originals/{file_id}.dxf"
    assert manifest["working_path"] == f"working/{file_id}.dxf"

    # Consulta de metadatos y listado por proyecto
    fetched = client.get(f"/api/v1/files/{file_id}")
    assert fetched.status_code == 200
    assert fetched.json()["sha256"] == body["sha256"]

    listed = client.get(f"/api/v1/projects/{project_id}/files")
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert listed.json()["items"][0]["id"] == str(file_id)
    assert "original_path" not in listed.json()["items"][0]

    # Persistencia: version registrada y auditoria
    session_factory = get_state(client).session_factory
    with session_factory() as session:
        stored = session.get(StoredFile, file_id)
        version = session.query(FileVersion).filter_by(file_id=file_id).one()
        actions = [event.action for event in session.query(AuditEvent).all()]
    assert stored is not None and stored.sha256 == body["sha256"]
    assert version.version_number == 1
    assert version.original_path == f"originals/{file_id}.dxf"
    assert "file.uploaded" in actions


def test_upload_to_unknown_project_returns_404(client: TestClient) -> None:
    response = _upload(client, str(uuid.uuid4()), "plano.dxf", make_dxf_bytes())

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_upload_rejects_unsupported_extension(client: TestClient, project_id: str) -> None:
    response = _upload(client, project_id, "programa.exe", b"MZ-contenido")

    assert response.status_code == 415
    error = response.json()["error"]
    assert error["code"] == "unsupported_media_type"
    assert error["details"]["extension"] == ".exe"

    project_dir = get_state(client).storage.project_dir(uuid.UUID(project_id))
    assert not list((project_dir / "originals").iterdir())
    assert not list((project_dir / "working").iterdir())


def test_upload_rejects_fake_dxf_content(client: TestClient, project_id: str) -> None:
    response = _upload(client, project_id, "falso.dxf", b"esto no es un dibujo DXF")

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_input"

    project_dir = get_state(client).storage.project_dir(uuid.UUID(project_id))
    assert not list((project_dir / "originals").iterdir())
    assert not list((project_dir / "working").iterdir())


def test_upload_rejects_empty_file(client: TestClient, project_id: str) -> None:
    response = _upload(client, project_id, "vacio.dxf", b"")

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_input"


def test_upload_rejects_file_over_size_limit(client: TestClient, project_id: str) -> None:
    oversized = b"0" * (5 * 1024 * 1024 + 1)
    response = _upload(client, project_id, "enorme.dxf", oversized)

    assert response.status_code == 413
    assert response.json()["error"]["code"] == "payload_too_large"

    project_dir = get_state(client).storage.project_dir(uuid.UUID(project_id))
    assert not list((project_dir / "originals").iterdir())
    assert not [p for p in (project_dir / "working").iterdir() if p.name.startswith(".upload-")]


def test_upload_sanitizes_path_traversal_filename(client: TestClient, project_id: str) -> None:
    content = make_dxf_bytes()
    response = _upload(client, project_id, "../../evil.dxf", content)

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["filename"] == "evil.dxf"

    project_dir = get_state(client).storage.project_dir(uuid.UUID(project_id))
    originals = list((project_dir / "originals").iterdir())
    assert len(originals) == 1
    assert originals[0].name == f"{body['id']}.dxf"
    assert not (project_dir.parent.parent / "evil.dxf").exists()


def test_upload_same_file_twice_reuses_record_by_hash(
    client: TestClient, project_id: str
) -> None:
    content = make_dxf_bytes()
    first = _upload(client, project_id, "plano.dxf", content)
    second = _upload(client, project_id, "copia.dxf", content)

    assert first.status_code == 201 and second.status_code == 201
    first_body, second_body = first.json(), second.json()
    assert first_body["id"] == second_body["id"]
    assert first_body["sha256"] == second_body["sha256"] == sha256_of(content)

    listed = client.get(f"/api/v1/projects/{project_id}/files").json()
    assert listed["total"] == 1

    project_dir = get_state(client).storage.project_dir(uuid.UUID(project_id))
    originals = list((project_dir / "originals").iterdir())
    assert len(originals) == 1
    assert originals[0].name == f"{first_body['id']}.dxf"
    assert originals[0].read_bytes() == content

    with get_state(client).session_factory() as session:
        actions = list(
            session.scalars(
                select(AuditEvent.action).where(AuditEvent.action == "file.deduplicated")
            )
        )
    assert actions == ["file.deduplicated"]


def test_upload_same_file_in_another_project_creates_new_record(
    client: TestClient, project_id: str
) -> None:
    content = make_dxf_bytes()
    first = _upload(client, project_id, "plano.dxf", content)
    other = client.post("/api/v1/projects", json={"name": "Otro proyecto"})
    assert other.status_code == 201
    second = _upload(client, other.json()["id"], "plano.dxf", content)

    assert first.status_code == 201 and second.status_code == 201
    assert first.json()["id"] != second.json()["id"]
    assert first.json()["sha256"] == second.json()["sha256"] == sha256_of(content)


def test_get_unknown_file_returns_404(client: TestClient) -> None:
    response = client.get(f"/api/v1/files/{uuid.uuid4()}")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"
