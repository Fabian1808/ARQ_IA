"""Pruebas de edicion, archivo y eliminacion de proyectos, archivos y reportes."""

from __future__ import annotations

import uuid

from app.models.entities import AuditEvent, Report, Task, utcnow
from conftest import get_state, make_dxf_bytes, wait_for_task
from fastapi.testclient import TestClient
from sqlalchemy import select


def _create_project(client: TestClient, name: str = "Proyecto CRUD") -> dict:
    response = client.post(
        "/api/v1/projects",
        json={"name": name, "description": "Original", "disciplines": ["ARQUITECTURA"]},
    )
    assert response.status_code == 201, response.text
    return response.json()


def _upload(client: TestClient, project_id: str) -> dict:
    response = client.post(
        f"/api/v1/projects/{project_id}/files",
        files={"file": ("plano.dxf", make_dxf_bytes(), "application/octet-stream")},
    )
    assert response.status_code == 201, response.text
    return response.json()


def _analyze(client: TestClient, file_id: str) -> dict:
    response = client.post(f"/api/v1/files/{file_id}/analyze", json={})
    assert response.status_code == 202, response.text
    task = wait_for_task(client, response.json()["task_id"])
    assert task["status"] in {"completed", "completed_with_warnings"}
    return task


def _audit_actions(client: TestClient) -> list[str]:
    state = get_state(client)
    with state.session_factory() as session:
        return list(session.scalars(select(AuditEvent.action)))


def test_update_project_metadata_and_archive(client: TestClient, project_id: str) -> None:
    response = client.patch(
        f"/api/v1/projects/{project_id}",
        json={
            "name": "  Vivienda actualizada  ",
            "description": "  Nueva descripcion  ",
            "disciplines": ["ARQUITECTURA", "SANITARIAS", "ARQUITECTURA"],
            "status": "archived",
        },
    )
    assert response.status_code == 200, response.text
    updated = response.json()
    assert updated["name"] == "Vivienda actualizada"
    assert updated["description"] == "Nueva descripcion"
    assert updated["disciplines"] == ["ARQUITECTURA", "SANITARIAS"]
    assert updated["status"] == "archived"

    state = get_state(client)
    manifest = state.storage.project_path(
        uuid.UUID(project_id), "manifests", "project.json"
    ).read_text(encoding="utf-8")
    assert "Vivienda actualizada" in manifest
    assert '"status": "archived"' in manifest
    assert "project.updated" in _audit_actions(client)

    # Sin campos o con estado invalido no se modifica nada.
    empty = client.patch(f"/api/v1/projects/{project_id}", json={})
    assert empty.status_code == 422
    invalid = client.patch(f"/api/v1/projects/{project_id}", json={"status": "deleted"})
    assert invalid.status_code == 422
    missing = client.patch(f"/api/v1/projects/{uuid.uuid4()}", json={"name": "X"})
    assert missing.status_code == 404


def test_delete_project_removes_data_storage_and_audits(client: TestClient) -> None:
    project = _create_project(client)
    project_id = project["id"]
    uploaded = _upload(client, project_id)
    task = _analyze(client, uploaded["id"])
    report_id = task["report_id"]
    assert report_id

    state = get_state(client)
    project_dir = state.storage.project_dir(uuid.UUID(project_id))
    assert project_dir.is_dir()

    response = client.delete(f"/api/v1/projects/{project_id}")
    assert response.status_code == 204, response.text
    assert client.get(f"/api/v1/projects/{project_id}").status_code == 404
    assert client.get(f"/api/v1/tasks/{task['task_id']}").status_code == 404
    assert client.get(f"/api/v1/reports/{report_id}").status_code == 404
    assert not project_dir.exists()
    assert "project.deleted" in _audit_actions(client)

    with state.session_factory() as session:
        event = session.scalar(
            select(AuditEvent).where(
                AuditEvent.action == "project.deleted",
                AuditEvent.entity_id == project_id,
            )
        )
        assert event is not None
        assert event.project_id is None
        assert event.details["name"] == project["name"]
    assert client.delete(f"/api/v1/projects/{project_id}").status_code == 404


def test_delete_project_rejects_active_tasks(client: TestClient, project_id: str) -> None:
    uploaded = _upload(client, project_id)
    state = get_state(client)
    now = utcnow()
    with state.session_factory() as session:
        session.add(
            Task(
                id=uuid.uuid4(),
                project_id=uuid.UUID(project_id),
                file_id=uuid.UUID(uploaded["id"]),
                agent_id="cad_agent",
                action="analyze_dxf",
                status="running",
                execution_mode="read_only",
                input_data={"progress": "analyzing_geometry"},
                options={},
                summary={},
                warnings=[],
                created_at=now,
                updated_at=now,
            )
        )
        session.commit()

    blocked = client.delete(f"/api/v1/projects/{project_id}")
    assert blocked.status_code == 409
    assert blocked.json()["error"]["code"] == "conflict"
    assert blocked.json()["error"]["details"]["active_tasks"] == 1
    assert client.get(f"/api/v1/projects/{project_id}").status_code == 200


def test_delete_file_removes_storage_and_keeps_history(client: TestClient, project_id: str) -> None:
    uploaded = _upload(client, project_id)
    task = _analyze(client, uploaded["id"])
    report_id = task["report_id"]
    state = get_state(client)
    project_dir = state.storage.project_dir(uuid.UUID(project_id))
    original = project_dir / "originals" / f"{uploaded['id']}.dxf"
    working = project_dir / "working" / f"{uploaded['id']}.dxf"
    manifest = project_dir / "manifests" / f"{uploaded['id']}.json"
    assert original.is_file() and working.is_file() and manifest.is_file()

    response = client.delete(f"/api/v1/files/{uploaded['id']}")
    assert response.status_code == 204, response.text
    assert client.get(f"/api/v1/files/{uploaded['id']}").status_code == 404
    assert not original.exists() and not working.exists() and not manifest.exists()

    # El historial de analisis y el reporte se conservan sin archivo asociado.
    task_after = client.get(f"/api/v1/tasks/{task['task_id']}").json()
    assert task_after["file_id"] is None
    report_after = client.get(f"/api/v1/reports/{report_id}").json()
    assert report_after["file_id"] is None
    assert client.get(f"/api/v1/reports/{report_id}/download?format=json").status_code == 200
    assert "file.deleted" in _audit_actions(client)
    assert client.delete(f"/api/v1/files/{uploaded['id']}").status_code == 404


def test_delete_file_rejects_active_tasks(client: TestClient, project_id: str) -> None:
    uploaded = _upload(client, project_id)
    state = get_state(client)
    now = utcnow()
    with state.session_factory() as session:
        session.add(
            Task(
                id=uuid.uuid4(),
                project_id=uuid.UUID(project_id),
                file_id=uuid.UUID(uploaded["id"]),
                agent_id="cad_agent",
                action="analyze_dxf",
                status="pending",
                execution_mode="read_only",
                input_data={"progress": "queued"},
                options={},
                summary={},
                warnings=[],
                created_at=now,
                updated_at=now,
            )
        )
        session.commit()

    blocked = client.delete(f"/api/v1/files/{uploaded['id']}")
    assert blocked.status_code == 409
    assert client.get(f"/api/v1/files/{uploaded['id']}").status_code == 200


def test_delete_report_removes_files_and_clears_task_reference(
    client: TestClient, project_id: str
) -> None:
    uploaded = _upload(client, project_id)
    task = _analyze(client, uploaded["id"])
    report_id = task["report_id"]
    assert report_id
    state = get_state(client)
    project_dir = state.storage.project_dir(uuid.UUID(project_id))
    report_files = [
        project_dir / "reports" / f"{report_id}.json",
        project_dir / "exports" / f"{report_id}.csv",
        project_dir / "exports" / f"{report_id}.xlsx",
    ]
    assert all(path.is_file() for path in report_files)

    response = client.delete(f"/api/v1/reports/{report_id}")
    assert response.status_code == 204, response.text
    assert client.get(f"/api/v1/reports/{report_id}").status_code == 404
    assert client.get(f"/api/v1/reports/{report_id}/download?format=json").status_code == 404
    assert not any(path.exists() for path in report_files)

    task_after = client.get(f"/api/v1/tasks/{task['task_id']}").json()
    assert task_after["report_id"] is None
    assert task_after["report_formats"] == []
    listed = client.get(f"/api/v1/projects/{project_id}/reports").json()
    assert listed["total"] == 0
    assert "report.deleted" in _audit_actions(client)

    with state.session_factory() as session:
        assert session.get(Report, uuid.UUID(report_id)) is None
    assert client.delete(f"/api/v1/reports/{report_id}").status_code == 404
