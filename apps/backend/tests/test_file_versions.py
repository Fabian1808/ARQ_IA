"""Pruebas del versionado de archivos: historial, hashes y aislamiento."""

from __future__ import annotations

import json
import uuid

from app.models import AuditEvent, FileVersion, StoredFile, Task
from app.models.entities import utcnow
from conftest import get_state, make_dxf_bytes, sha256_of, wait_for_task
from fastapi.testclient import TestClient
from sqlalchemy import select


def _upload(client: TestClient, project_id: str, filename: str, content: bytes):
    return client.post(
        f"/api/v1/projects/{project_id}/files",
        files={"file": (filename, content, "application/octet-stream")},
    )


def _upload_version(client: TestClient, file_id: str, filename: str, content: bytes):
    return client.post(
        f"/api/v1/files/{file_id}/versions",
        files={"file": (filename, content, "application/octet-stream")},
    )


def _analyze(client: TestClient, file_id: str) -> dict:
    response = client.post(f"/api/v1/files/{file_id}/analyze", json={})
    assert response.status_code == 202, response.text
    return wait_for_task(client, response.json()["task_id"])


def test_new_version_preserves_history_and_compares_hashes(
    client: TestClient, project_id: str
) -> None:
    first_content = make_dxf_bytes(width=5.0, height=4.0)
    second_content = make_dxf_bytes(width=7.0, height=3.0)
    uploaded = _upload(client, project_id, "plano.dxf", first_content)
    assert uploaded.status_code == 201, uploaded.text
    file_id = uploaded.json()["id"]

    new_version = _upload_version(client, file_id, "plano_rev2.dxf", second_content)
    assert new_version.status_code == 201, new_version.text
    body = new_version.json()
    assert body["id"] == file_id
    assert body["filename"] == "plano_rev2.dxf"
    assert body["version"] == 2
    assert body["sha256"] == sha256_of(second_content)
    assert body["size_bytes"] == len(second_content)

    state = get_state(client)
    storage = state.storage
    project_dir = storage.project_dir(uuid.UUID(project_id))
    v1_original = project_dir / "originals" / f"{file_id}.dxf"
    v1_working = project_dir / "working" / f"{file_id}.dxf"
    v2_original = project_dir / "originals" / f"{file_id}.v2.dxf"
    v2_working = project_dir / "working" / f"{file_id}.v2.dxf"
    assert v1_original.read_bytes() == first_content
    assert v1_working.read_bytes() == first_content
    assert v2_original.read_bytes() == second_content
    assert v2_working.read_bytes() == second_content

    manifest = json.loads(
        (project_dir / "manifests" / f"{file_id}.json").read_text(encoding="utf-8")
    )
    assert manifest["version"] == 2
    assert manifest["sha256"] == sha256_of(second_content)
    assert manifest["previous_sha256"] == sha256_of(first_content)
    assert manifest["original_path"] == f"originals/{file_id}.v2.dxf"
    assert manifest["working_path"] == f"working/{file_id}.v2.dxf"

    versions = client.get(f"/api/v1/files/{file_id}/versions")
    assert versions.status_code == 200, versions.text
    payload = versions.json()
    assert payload["total"] == 2
    assert payload["current_version"] == 2
    current, previous = payload["items"]
    assert current["version_number"] == 2
    assert current["is_current"] is True
    assert current["sha256"] == sha256_of(second_content)
    assert current["previous_sha256"] == sha256_of(first_content)
    assert current["hash_changed"] is True
    assert previous["version_number"] == 1
    assert previous["is_current"] is False
    assert previous["sha256"] == sha256_of(first_content)
    assert previous["previous_sha256"] is None
    assert previous["hash_changed"] is None

    with state.session_factory() as session:
        stored = session.get(StoredFile, uuid.UUID(file_id))
        rows = list(
            session.scalars(
                select(FileVersion)
                .where(FileVersion.file_id == uuid.UUID(file_id))
                .order_by(FileVersion.version_number)
            )
        )
        audit = session.scalar(
            select(AuditEvent).where(AuditEvent.action == "file.version_created")
        )
    assert stored is not None and stored.current_version == 2
    assert [row.version_number for row in rows] == [1, 2]
    assert rows[0].original_path == f"originals/{file_id}.dxf"
    assert rows[1].original_path == f"originals/{file_id}.v2.dxf"
    assert audit is not None
    assert audit.details["previous_version"] == 1
    assert audit.details["version"] == 2
    assert audit.details["previous_sha256"] == sha256_of(first_content)
    assert audit.details["sha256"] == sha256_of(second_content)


def test_analysis_and_preview_use_the_version_of_each_task(
    client: TestClient, project_id: str
) -> None:
    first_content = make_dxf_bytes(width=5.0, height=4.0)
    second_content = make_dxf_bytes(width=7.0, height=3.0)
    uploaded = _upload(client, project_id, "plano.dxf", first_content)
    assert uploaded.status_code == 201
    file_id = uploaded.json()["id"]
    old_task = _analyze(client, file_id)

    replaced = _upload_version(client, file_id, "plano_rev2.dxf", second_content)
    assert replaced.status_code == 201, replaced.text
    new_task = _analyze(client, file_id)
    assert new_task["status"] == "completed"
    assert new_task["source"]["file_hash"] == sha256_of(second_content)

    new_preview = client.get(f"/api/v1/tasks/{new_task['task_id']}/geometry")
    assert new_preview.status_code == 200
    assert new_preview.json()["bounds"]["max_x"] == 7.0
    assert new_preview.json()["file_hash"] == sha256_of(second_content)

    old_preview = client.get(f"/api/v1/tasks/{old_task['task_id']}/geometry")
    assert old_preview.status_code == 200, old_preview.text
    old_payload = old_preview.json()
    assert old_payload["filename"] == "plano.dxf"
    assert old_payload["file_hash"] == sha256_of(first_content)
    assert old_payload["bounds"]["max_x"] == 5.0

    current = client.get(f"/api/v1/files/{file_id}")
    assert current.status_code == 200
    assert current.json()["version"] == 2
    listed = client.get(f"/api/v1/projects/{project_id}/files").json()
    assert listed["total"] == 1
    assert listed["items"][0]["version"] == 2


def test_new_version_rejects_same_hash_extension_and_active_tasks(
    client: TestClient, project_id: str
) -> None:
    content = make_dxf_bytes()
    uploaded = _upload(client, project_id, "plano.dxf", content)
    assert uploaded.status_code == 201
    file_id = uploaded.json()["id"]

    same = _upload_version(client, file_id, "copia.dxf", content)
    assert same.status_code == 409
    assert same.json()["error"]["code"] == "conflict"
    assert same.json()["error"]["details"]["version"] == 1

    wrong_extension = _upload_version(client, file_id, "plano.txt", b"texto")
    assert wrong_extension.status_code == 415
    assert wrong_extension.json()["error"]["code"] == "unsupported_media_type"
    assert wrong_extension.json()["error"]["details"]["extension"] == ".txt"

    invalid_dxf = _upload_version(client, file_id, "roto.dxf", b"no es un dxf")
    assert invalid_dxf.status_code == 422
    project_dir = get_state(client).storage.project_dir(uuid.UUID(project_id))
    assert not (project_dir / "originals" / f"{file_id}.v2.dxf").exists()
    assert not (project_dir / "working" / f"{file_id}.v2.dxf").exists()
    assert not [p for p in (project_dir / "working").iterdir() if p.name.startswith(".upload-")]

    state = get_state(client)
    now = utcnow()
    with state.session_factory() as session:
        session.add(
            Task(
                id=uuid.uuid4(),
                project_id=uuid.UUID(project_id),
                file_id=uuid.UUID(file_id),
                agent_id="cad_agent",
                action="analyze_dxf",
                status="running",
                execution_mode="read_only",
                input_data={"progress": "reading_dxf"},
                options={},
                summary={},
                warnings=[],
                created_at=now,
                updated_at=now,
            )
        )
        session.commit()
    blocked = _upload_version(
        client, file_id, "revision.dxf", make_dxf_bytes(width=9.0, height=2.0)
    )
    assert blocked.status_code == 409
    assert blocked.json()["error"]["details"]["active_tasks"] == 1
    assert client.get(f"/api/v1/files/{file_id}").json()["version"] == 1


def test_new_version_on_unknown_file_returns_404(client: TestClient) -> None:
    response = _upload_version(
        client, str(uuid.uuid4()), "plano.dxf", make_dxf_bytes(width=6.0)
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_delete_file_removes_all_versions_and_manifest(
    client: TestClient, project_id: str
) -> None:
    uploaded = _upload(client, project_id, "plano.dxf", make_dxf_bytes(width=5.0))
    assert uploaded.status_code == 201
    file_id = uploaded.json()["id"]
    second = _upload_version(
        client, file_id, "plano_v2.dxf", make_dxf_bytes(width=6.0)
    )
    assert second.status_code == 201

    state = get_state(client)
    project_dir = state.storage.project_dir(uuid.UUID(project_id))
    paths = [
        project_dir / "originals" / f"{file_id}.dxf",
        project_dir / "working" / f"{file_id}.dxf",
        project_dir / "originals" / f"{file_id}.v2.dxf",
        project_dir / "working" / f"{file_id}.v2.dxf",
        project_dir / "manifests" / f"{file_id}.json",
    ]
    assert all(path.is_file() for path in paths)

    deleted = client.delete(f"/api/v1/files/{file_id}")
    assert deleted.status_code == 204
    assert all(not path.exists() for path in paths)
    assert client.get(f"/api/v1/files/{file_id}/versions").status_code == 404
