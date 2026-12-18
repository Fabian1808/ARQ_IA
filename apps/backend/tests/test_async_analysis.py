"""Pruebas del analisis DXF asincrono, progreso y cancelacion."""

import threading
import uuid
from pathlib import Path
from typing import Any

import app.services.analysis as analysis_module
import pytest
from app.models.entities import AuditEvent, Task, TaskRun
from app.schemas.analysis import AnalyzeRequest
from app.services.analysis import cancel_task, create_analysis_task
from conftest import get_state, wait_for_task
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = ROOT / "tests" / "fixtures" / "dxf"


def _upload_fixture(client: TestClient, project_id: str, name: str) -> dict[str, Any]:
    content = (FIXTURES / name).read_bytes()
    response = client.post(
        f"/api/v1/projects/{project_id}/files",
        files={"file": (name, content, "application/octet-stream")},
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_analyze_returns_pending_task_and_completes_in_background(
    client: TestClient, project_id: str
) -> None:
    uploaded = _upload_fixture(client, project_id, "fx01_rect_closed_m.dxf")
    response = client.post(f"/api/v1/files/{uploaded['id']}/analyze", json={})

    assert response.status_code == 202, response.text
    queued = response.json()
    assert queued["status"] == "pending"
    assert queued["progress"] == "queued"
    assert queued["results"] == []
    assert queued["report_id"] is None

    completed = wait_for_task(client, queued["task_id"])
    assert completed["status"] == "completed"
    assert completed["progress"] == "done"
    assert completed["summary"]["valid"] == 1
    assert completed["results"][0]["area"] == 20.0
    assert completed["report_id"]

    state = get_state(client)
    with state.session_factory() as session:
        task = session.get(Task, uuid.UUID(queued["task_id"]))
        assert task is not None
        assert task.status == "completed"
        run = session.query(TaskRun).filter_by(task_id=task.id).one()
        assert run.status == "completed"
        assert run.duration_ms is not None
        actions = {event.action for event in session.query(AuditEvent).all()}
        assert {"dxf.analysis_queued", "dxf.analyzed", "report.generated"} <= actions


def test_analyze_background_failure_marks_task_failed_and_cleans_reports(
    client: TestClient, project_id: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    def _fail(_path: Path) -> Any:
        raise RuntimeError("lectura fallida de prueba")

    monkeypatch.setattr(analysis_module, "read_dxf_inventory", _fail)
    uploaded = _upload_fixture(client, project_id, "fx01_rect_closed_m.dxf")
    response = client.post(f"/api/v1/files/{uploaded['id']}/analyze", json={})
    assert response.status_code == 202, response.text

    failed = wait_for_task(client, response.json()["task_id"])
    assert failed["status"] == "failed"
    assert failed["error"]["code"] == "analysis_failed"
    assert "lectura fallida de prueba" in failed["error"]["message"]
    assert failed["progress"] == "failed"

    reports = client.get(f"/api/v1/projects/{project_id}/reports").json()
    assert reports["total"] == 0
    state = get_state(client)
    project_dir = state.storage.project_dir(uuid.UUID(project_id)) / "reports"
    assert list(project_dir.glob("*")) == []


def test_cancel_running_task_marks_it_cancelled(
    client: TestClient, project_id: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    started = threading.Event()
    release = threading.Event()
    original = analysis_module.read_dxf_inventory

    def _blocking_read(path: Path) -> Any:
        started.set()
        release.wait(timeout=5)
        return original(path)

    monkeypatch.setattr(analysis_module, "read_dxf_inventory", _blocking_read)
    uploaded = _upload_fixture(client, project_id, "fx01_rect_closed_m.dxf")
    try:
        response = client.post(f"/api/v1/files/{uploaded['id']}/analyze", json={})
        assert response.status_code == 202, response.text
        task_id = response.json()["task_id"]
        assert started.wait(timeout=3), "La tarea no comenzo en segundo plano"

        cancel = client.post(f"/api/v1/tasks/{task_id}/cancel")
        assert cancel.status_code == 200, cancel.text
        assert cancel.json()["status"] == "cancelling"
    finally:
        release.set()

    cancelled = wait_for_task(client, task_id)
    assert cancelled["status"] == "cancelled"
    assert cancelled["error"]["code"] == "cancelled"
    assert cancelled["progress"] == "cancelled"
    assert cancelled["report_id"] is None

    reports = client.get(f"/api/v1/projects/{project_id}/reports").json()
    assert reports["total"] == 0
    state = get_state(client)
    project_dir = state.storage.project_dir(uuid.UUID(project_id)) / "reports"
    assert list(project_dir.glob("*")) == []
    with state.session_factory() as session:
        run = session.query(TaskRun).filter_by(task_id=uuid.UUID(task_id)).one()
        assert run.status == "cancelled"
        actions = {event.action for event in session.query(AuditEvent).all()}
        assert {"task.cancel_requested", "task.cancelled"} <= actions


def test_cancel_pending_task_marks_it_cancelled(client: TestClient, project_id: str) -> None:
    uploaded = _upload_fixture(client, project_id, "fx01_rect_closed_m.dxf")
    state = get_state(client)
    with state.session_factory() as session:
        task = create_analysis_task(
            session,
            state.storage,
            uuid.UUID(uploaded["id"]),
            AnalyzeRequest(),
        )
        assert task.status == "pending"
        cancelled = cancel_task(session, task.id, None)
        assert cancelled.status == "cancelled"
        assert cancelled.error is not None
        assert cancelled.error["code"] == "cancelled"
        task_id = str(cancelled.id)

    fetched = client.get(f"/api/v1/tasks/{task_id}").json()
    assert fetched["status"] == "cancelled"
    assert fetched["progress"] == "cancelled"


def test_cancel_completed_task_returns_conflict(
    client: TestClient, project_id: str
) -> None:
    uploaded = _upload_fixture(client, project_id, "fx01_rect_closed_m.dxf")
    response = client.post(f"/api/v1/files/{uploaded['id']}/analyze", json={})
    assert response.status_code == 202, response.text
    completed = wait_for_task(client, response.json()["task_id"])
    assert completed["status"] == "completed"

    cancel = client.post(f"/api/v1/tasks/{completed['task_id']}/cancel")
    assert cancel.status_code == 409
    assert cancel.json()["error"]["code"] == "conflict"
