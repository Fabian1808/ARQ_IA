"""Pruebas de la vista previa geometrica de solo lectura."""

from __future__ import annotations

import io
import math
import uuid

import ezdxf
from app.models.entities import Task
from conftest import get_state, make_dxf_bytes, sha256_of, wait_for_task
from fastapi.testclient import TestClient


def _upload(client: TestClient, project_id: str, filename: str, content: bytes):
    response = client.post(
        f"/api/v1/projects/{project_id}/files",
        files={"file": (filename, content, "application/octet-stream")},
    )
    assert response.status_code == 201, response.text
    return response.json()


def _analyze(client: TestClient, file_id: str) -> dict:
    response = client.post(f"/api/v1/files/{file_id}/analyze", json={})
    assert response.status_code == 202, response.text
    return wait_for_task(client, response.json()["task_id"])


def test_geometry_preview_returns_contours_layers_and_bounds(
    client: TestClient, project_id: str
) -> None:
    content = make_dxf_bytes(width=5.0, height=4.0)
    uploaded = _upload(client, project_id, "fx01_rect_closed_m.dxf", content)
    task = _analyze(client, uploaded["id"])

    response = client.get(f"/api/v1/tasks/{task['task_id']}/geometry")
    assert response.status_code == 200, response.text
    preview = response.json()

    assert preview["task_id"] == task["task_id"]
    assert preview["file_id"] == uploaded["id"]
    assert preview["filename"] == "fx01_rect_closed_m.dxf"
    assert preview["file_hash"] == sha256_of(content)
    assert preview["units"] == "m"
    assert preview["units_label"] == task["source"]["units_label"]
    assert preview["units_known"] is True
    assert preview["tolerance"] == 1e-6
    assert preview["contours_truncated"] is False

    assert preview["bounds"] == {"min_x": 0.0, "min_y": 0.0, "max_x": 5.0, "max_y": 4.0}
    assert len(preview["contours"]) == 1
    contour = preview["contours"][0]
    assert contour["handle"] == task["results"][0]["handle"]
    assert contour["layer"] == "MUROS"
    assert contour["closed"] is True
    assert contour["valid"] is True
    assert contour["status"] == "valid"
    assert contour["area"] == 20.0
    assert contour["area_m2"] == 20.0
    assert contour["perimeter"] == 18.0
    assert contour["truncated"] is False
    assert len(contour["points"]) == 4
    assert {(point["x"], point["y"]) for point in contour["points"]} == {
        (0.0, 0.0),
        (5.0, 0.0),
        (5.0, 4.0),
        (0.0, 4.0),
    }

    layers = {layer["name"]: layer for layer in preview["layers"]}
    assert "MUROS" in layers
    assert layers["MUROS"]["defined_in_table"] is False
    assert layers["0"]["defined_in_table"] is True
    assert preview["warnings"] == task["warnings"]

    # La vista previa no modifica el original ni la copia de trabajo.
    project_dir = get_state(client).storage.project_dir(uuid.UUID(project_id))
    original = project_dir / "originals" / f"{uploaded['id']}.dxf"
    working = project_dir / "working" / f"{uploaded['id']}.dxf"
    assert original.read_bytes() == content
    assert working.read_bytes() == content


def test_geometry_preview_caps_points_and_marks_truncated(
    client: TestClient, project_id: str
) -> None:
    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = 6
    count = 2100
    points = [
        (10.0 * math.cos(2 * math.pi * index / count), 10.0 * math.sin(2 * math.pi * index / count))
        for index in range(count)
    ]
    doc.modelspace().add_lwpolyline(points, close=True, dxfattribs={"layer": "CIRCULO"})
    stream = io.StringIO()
    doc.write(stream)
    uploaded = _upload(
        client, project_id, "muchos_vertices.dxf", stream.getvalue().encode("utf-8")
    )
    task = _analyze(client, uploaded["id"])

    response = client.get(f"/api/v1/tasks/{task['task_id']}/geometry")
    assert response.status_code == 200, response.text
    preview = response.json()
    assert len(preview["contours"]) == 1
    contour = preview["contours"][0]
    assert contour["truncated"] is True
    assert len(contour["points"]) == 2000
    assert preview["bounds"] is not None


def test_geometry_preview_rejects_missing_or_unfinished_tasks(
    client: TestClient, project_id: str
) -> None:
    missing = client.get(f"/api/v1/tasks/{uuid.uuid4()}/geometry")
    assert missing.status_code == 404

    uploaded = _upload(client, project_id, "plano.dxf", make_dxf_bytes())
    started = client.post(f"/api/v1/files/{uploaded['id']}/analyze", json={})
    assert started.status_code == 202
    task_id = started.json()["task_id"]
    wait_for_task(client, task_id)

    state = get_state(client)
    with state.session_factory() as session:
        task = session.get(Task, uuid.UUID(task_id))
        assert task is not None
        task.status = "pending"
        session.commit()
    conflict = client.get(f"/api/v1/tasks/{task_id}/geometry")
    assert conflict.status_code == 409

    with state.session_factory() as session:
        task = session.get(Task, uuid.UUID(task_id))
        assert task is not None
        task.status = "completed"
        session.commit()
    project_dir = state.storage.project_dir(uuid.UUID(project_id))
    working = project_dir / "working" / f"{uploaded['id']}.dxf"
    working.unlink()
    gone = client.get(f"/api/v1/tasks/{task_id}/geometry")
    assert gone.status_code == 404
    assert "Copia de trabajo" in gone.json()["error"]["message"]
