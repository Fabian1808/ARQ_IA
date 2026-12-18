"""Pruebas de la consulta de auditoria por proyecto (solo lectura)."""

from __future__ import annotations

import uuid

from conftest import make_dxf_bytes, wait_for_task
from fastapi.testclient import TestClient


def _create_project(client: TestClient, name: str) -> dict:
    response = client.post(
        "/api/v1/projects",
        json={"name": name, "description": "", "disciplines": []},
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_project_audit_lists_recent_events_with_filters(client: TestClient) -> None:
    project = _create_project(client, "Proyecto auditoria")
    project_id = project["id"]
    other = _create_project(client, "Otro proyecto")

    upload = client.post(
        f"/api/v1/projects/{project_id}/files",
        files={"file": ("plano.dxf", make_dxf_bytes(), "application/octet-stream")},
    )
    assert upload.status_code == 201, upload.text
    file_id = upload.json()["id"]
    analyze = client.post(f"/api/v1/files/{file_id}/analyze", json={})
    assert analyze.status_code == 202, analyze.text
    wait_for_task(client, analyze.json()["task_id"])
    assert client.patch(
        f"/api/v1/projects/{project_id}", json={"status": "archived"}
    ).status_code == 200

    response = client.get(f"/api/v1/projects/{project_id}/audit")
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["total"] == len(payload["items"])
    assert payload["limit"] == 20
    assert payload["offset"] == 0
    actions = [item["action"] for item in payload["items"]]
    assert actions[0] == "project.updated"
    assert "file.uploaded" in actions
    assert "dxf.analysis_queued" in actions
    assert "dxf.analyzed" in actions
    assert "report.generated" in actions
    assert all(item["project_id"] == project_id for item in payload["items"])
    assert all(item["id"] and item["created_at"] for item in payload["items"])

    # Los eventos de otro proyecto no se mezclan.
    other_events = client.get(f"/api/v1/projects/{other['id']}/audit").json()
    assert [item["action"] for item in other_events["items"]] == ["project.created"]

    # Filtros y paginacion.
    filtered = client.get(
        f"/api/v1/projects/{project_id}/audit", params={"action": "file.uploaded"}
    ).json()
    assert filtered["total"] == 1
    assert filtered["items"][0]["action"] == "file.uploaded"
    assert filtered["items"][0]["entity_type"] == "file"

    by_entity = client.get(
        f"/api/v1/projects/{project_id}/audit", params={"entity_type": "project"}
    ).json()
    assert {item["action"] for item in by_entity["items"]} == {
        "project.created",
        "project.updated",
    }

    page = client.get(
        f"/api/v1/projects/{project_id}/audit", params={"limit": 1, "offset": 1}
    ).json()
    assert page["total"] == payload["total"]
    assert len(page["items"]) == 1
    assert page["items"][0]["id"] == payload["items"][1]["id"]


def test_project_audit_validates_project_and_pagination(client: TestClient) -> None:
    missing = client.get(f"/api/v1/projects/{uuid.uuid4()}/audit")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "not_found"

    project = _create_project(client, "Proyecto paginacion")
    bad_limit = client.get(f"/api/v1/projects/{project['id']}/audit", params={"limit": 0})
    assert bad_limit.status_code == 422
    bad_offset = client.get(f"/api/v1/projects/{project['id']}/audit", params={"offset": -1})
    assert bad_offset.status_code == 422
