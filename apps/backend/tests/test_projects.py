"""Pruebas de gestion de proyectos."""

import uuid
from pathlib import Path

import pytest
from app.core.errors import PathSecurityError
from app.models import AuditEvent
from app.services.storage import PROJECT_SUBDIRS, ProjectStorage
from conftest import get_state
from fastapi.testclient import TestClient


def test_create_project_creates_structure_manifest_and_audit(client: TestClient) -> None:
    response = client.post(
        "/api/v1/projects",
        json={
            "name": "  Casa de campo  ",
            "description": "Proyecto academico",
            "disciplines": ["ARQUITECTURA", " sanitarias ", "ARQUITECTURA", ""],
        },
    )

    assert response.status_code == 201, response.text
    body = response.json()
    project_id = uuid.UUID(body["id"])
    assert body["name"] == "Casa de campo"
    assert body["disciplines"] == ["ARQUITECTURA", "sanitarias"]
    assert body["status"] == "active"
    assert body["created_at"].endswith(("Z", "+00:00"))
    assert body["updated_at"].endswith(("Z", "+00:00"))

    storage: ProjectStorage = get_state(client).storage
    project_dir = storage.project_dir(project_id)
    for subdir in PROJECT_SUBDIRS:
        assert (project_dir / subdir).is_dir(), subdir
    manifest = project_dir / "manifests" / "project.json"
    assert manifest.is_file()
    assert body["id"] in manifest.read_text(encoding="utf-8")

    session_factory = get_state(client).session_factory
    with session_factory() as session:
        events = session.query(AuditEvent).all()
    assert [(e.action, e.entity_id) for e in events] == [("project.created", body["id"])]


def test_create_project_rejects_blank_name(client: TestClient) -> None:
    response = client.post("/api/v1/projects", json={"name": "   "})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_list_projects_paginated(client: TestClient) -> None:
    for index in range(3):
        created = client.post("/api/v1/projects", json={"name": f"Proyecto {index}"})
        assert created.status_code == 201

    first_page = client.get("/api/v1/projects", params={"limit": 2, "offset": 0})
    assert first_page.status_code == 200
    body = first_page.json()
    assert body["total"] == 3
    assert body["limit"] == 2
    assert body["offset"] == 0
    assert len(body["items"]) == 2

    second_page = client.get("/api/v1/projects", params={"limit": 2, "offset": 2})
    assert second_page.status_code == 200
    body_second = second_page.json()
    assert body_second["total"] == 3
    assert len(body_second["items"]) == 1
    ids = {item["id"] for item in body["items"]} | {item["id"] for item in body_second["items"]}
    assert len(ids) == 3


def test_list_projects_rejects_invalid_pagination(client: TestClient) -> None:
    assert client.get("/api/v1/projects", params={"limit": 0}).status_code == 422
    assert client.get("/api/v1/projects", params={"limit": 101}).status_code == 422
    assert client.get("/api/v1/projects", params={"offset": -1}).status_code == 422


def test_get_project_and_not_found(client: TestClient, project_id: str) -> None:
    found = client.get(f"/api/v1/projects/{project_id}")
    assert found.status_code == 200
    assert found.json()["id"] == project_id

    missing_id = uuid.uuid4()
    missing = client.get(f"/api/v1/projects/{missing_id}")
    assert missing.status_code == 404
    error = missing.json()["error"]
    assert error["code"] == "not_found"
    assert error["details"]["project_id"] == str(missing_id)

    invalid = client.get("/api/v1/projects/no-es-un-uuid")
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "validation_error"


def test_storage_rejects_path_traversal(tmp_path: Path) -> None:
    storage = ProjectStorage(tmp_path)
    project_id = uuid.uuid4()
    storage.create_project_structure(project_id)

    with pytest.raises(PathSecurityError):
        storage.project_path(project_id, "originals", "../working/evil.dxf")
    with pytest.raises(PathSecurityError):
        storage.project_path(project_id, "originals", "sub/evil.dxf")
    with pytest.raises(PathSecurityError):
        storage.project_path(project_id, "no_permitida", "file.dxf")
    with pytest.raises(PathSecurityError):
        storage.project_path(project_id, "..", "file.dxf")
    with pytest.raises(PathSecurityError):
        storage.write_manifest(project_id, "../manifest.json", {})
