"""Pruebas del endpoint y servicio de proyecto de ejemplo (FX-01)."""

from pathlib import Path

import pytest
from app.core.errors import NotFoundError
from app.services.demo import DEMO_PROJECT_NAME, create_demo_project
from conftest import get_state, wait_for_task
from fastapi.testclient import TestClient


def test_create_demo_project_analyzes_fx01_and_reuses_it(client: TestClient) -> None:
    response = client.post("/api/v1/projects/demo")
    assert response.status_code == 201, response.text
    payload = response.json()

    assert payload["reused"] is False
    assert payload["project"]["name"] == DEMO_PROJECT_NAME
    assert payload["file"]["filename"] == "fx01_rect_closed_m.dxf"
    assert payload["task"]["status"] in {
        "pending",
        "running",
        "completed",
        "completed_with_warnings",
    }

    task = wait_for_task(client, payload["task"]["task_id"])
    assert task["status"] == "completed"
    assert task["summary"]["valid"] == 1
    assert task["summary"]["detected"] == 1
    assert task["summary"]["warnings"] == 0
    assert task["source"]["units"] == "m"
    assert task["results"][0]["area"] == pytest.approx(20.0)
    assert task["results"][0]["perimeter"] == pytest.approx(18.0)

    second = client.post("/api/v1/projects/demo")
    assert second.status_code == 201, second.text
    second_payload = second.json()
    assert second_payload["reused"] is True
    assert second_payload["project"]["id"] == payload["project"]["id"]
    assert second_payload["file"]["id"] == payload["file"]["id"]
    assert second_payload["task"]["task_id"] == payload["task"]["task_id"]

    audit = client.get(
        f"/api/v1/projects/{payload['project']['id']}/audit",
        params={"action": "project.demo_requested"},
    )
    assert audit.status_code == 200, audit.text
    assert audit.json()["total"] == 2

    deleted = client.delete(f"/api/v1/projects/{payload['project']['id']}")
    assert deleted.status_code == 204, deleted.text

    recreated = client.post("/api/v1/projects/demo")
    assert recreated.status_code == 201, recreated.text
    recreated_payload = recreated.json()
    assert recreated_payload["reused"] is False
    assert recreated_payload["project"]["id"] != payload["project"]["id"]


def test_create_demo_project_missing_fixture_raises_not_found(
    client: TestClient, tmp_path: Path
) -> None:
    state = get_state(client)
    with state.session_factory() as db:
        with pytest.raises(NotFoundError):
            create_demo_project(
                db,
                state.storage,
                state.settings,
                state.analysis_runner,
                fixture_path=tmp_path / "missing.dxf",
            )
