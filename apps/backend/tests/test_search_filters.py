"""Pruebas de busqueda y filtros en listados de proyectos, archivos, tareas y reportes."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from app.models.entities import AuditEvent, Project, Report, Task
from conftest import get_state, make_dxf_bytes, wait_for_task
from fastapi.testclient import TestClient
from sqlalchemy import select


def _create_project(
    client: TestClient, name: str, description: str = "", disciplines: list[str] | None = None
) -> dict:
    response = client.post(
        "/api/v1/projects",
        json={
            "name": name,
            "description": description,
            "disciplines": disciplines or ["ARQUITECTURA"],
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def _upload(client: TestClient, project_id: str, filename: str, width: float = 5.0) -> dict:
    response = client.post(
        f"/api/v1/projects/{project_id}/files",
        files={"file": (filename, make_dxf_bytes(width=width), "application/octet-stream")},
    )
    assert response.status_code == 201, response.text
    return response.json()


def _update_dates(client: TestClient, updates: list[tuple[type, uuid.UUID, datetime]]) -> None:
    state = get_state(client)
    with state.session_factory() as session:
        for model, row_id, moment in updates:
            row = session.get(model, row_id)
            assert row is not None, f"No existe {model.__name__} {row_id}"
            row.created_at = moment  # type: ignore[attr-defined]
        session.commit()


def test_projects_search_status_date_and_escaped_wildcards(client: TestClient) -> None:
    first = _create_project(client, "Vivienda Norte", description="Encargo 2026")
    second = _create_project(client, "Centro Comercial", description="Proyecto academico")
    third = _create_project(client, "Vivienda Sur_100%", description="")
    assert client.patch(
        f"/api/v1/projects/{second['id']}", json={"status": "archived"}
    ).status_code == 200

    _update_dates(
        client,
        [
            (Project, uuid.UUID(first["id"]), datetime(2026, 1, 10, 12, tzinfo=UTC)),
            (Project, uuid.UUID(second["id"]), datetime(2026, 2, 15, 12, tzinfo=UTC)),
            (Project, uuid.UUID(third["id"]), datetime(2026, 3, 20, 12, tzinfo=UTC)),
        ],
    )

    by_name = client.get("/api/v1/projects", params={"q": "  vivIENDA "}).json()
    assert {item["id"] for item in by_name["items"]} == {first["id"], third["id"]}
    assert by_name["total"] == 2

    by_description = client.get("/api/v1/projects", params={"q": "ACADEMICO"}).json()
    assert [item["id"] for item in by_description["items"]] == [second["id"]]
    assert by_description["total"] == 1

    wildcard = client.get("/api/v1/projects", params={"q": "%"}).json()
    assert [item["id"] for item in wildcard["items"]] == [third["id"]]
    assert wildcard["total"] == 1

    no_match = client.get("/api/v1/projects", params={"q": "%z%"}).json()
    assert no_match["items"] == []
    assert no_match["total"] == 0

    underscore = client.get("/api/v1/projects", params={"q": "Sur_1"}).json()
    assert [item["id"] for item in underscore["items"]] == [third["id"]]

    whitespace = client.get("/api/v1/projects", params={"q": "   "}).json()
    assert whitespace["total"] == 3

    archived = client.get("/api/v1/projects", params={"status": "archived"}).json()
    assert [item["id"] for item in archived["items"]] == [second["id"]]
    assert archived["total"] == 1

    active = client.get("/api/v1/projects", params={"status": "active"}).json()
    assert {item["id"] for item in active["items"]} == {first["id"], third["id"]}

    february = client.get(
        "/api/v1/projects",
        params={"created_from": "2026-02-01", "created_to": "2026-02-28"},
    ).json()
    assert [item["id"] for item in february["items"]] == [second["id"]]

    combined = client.get(
        "/api/v1/projects",
        params={
            "q": "vivienda",
            "status": "active",
            "created_from": "2026-03-01",
            "created_to": "2026-03-20",
        },
    ).json()
    assert [item["id"] for item in combined["items"]] == [third["id"]]
    assert combined["total"] == 1

    paged = client.get(
        "/api/v1/projects", params={"q": "vivienda", "limit": 1, "offset": 1}
    ).json()
    assert paged["total"] == 2
    assert len(paged["items"]) == 1
    assert paged["items"][0]["id"] == first["id"]

    bad_range = client.get(
        "/api/v1/projects",
        params={"created_from": "2026-03-01", "created_to": "2026-02-01"},
    )
    assert bad_range.status_code == 422
    assert bad_range.json()["error"]["code"] == "invalid_input"
    assert bad_range.json()["error"]["details"]["created_from"] == "2026-03-01"

    invalid_status = client.get("/api/v1/projects", params={"status": "deleted"})
    assert invalid_status.status_code == 422


def test_files_search_by_filename_is_case_insensitive_and_escapes_wildcards(
    client: TestClient, project_id: str
) -> None:
    _upload(client, project_id, "Planta_Baja.dxf", width=5.0)
    _upload(client, project_id, "planta_alta.dxf", width=6.0)
    _upload(client, project_id, "corte_100%.dxf", width=7.0)

    response = client.get(f"/api/v1/projects/{project_id}/files", params={"q": "PLANTA"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 2
    assert {item["filename"] for item in payload["items"]} == {
        "Planta_Baja.dxf",
        "planta_alta.dxf",
    }

    escaped = client.get(f"/api/v1/projects/{project_id}/files", params={"q": "100%"}).json()
    assert [item["filename"] for item in escaped["items"]] == ["corte_100%.dxf"]
    assert escaped["total"] == 1

    wildcard = client.get(f"/api/v1/projects/{project_id}/files", params={"q": "%"}).json()
    assert [item["filename"] for item in wildcard["items"]] == ["corte_100%.dxf"]
    assert wildcard["total"] == 1

    no_match = client.get(f"/api/v1/projects/{project_id}/files", params={"q": "%z%"}).json()
    assert no_match["items"] == []
    assert no_match["total"] == 0


def test_tasks_filter_by_status_date_and_validate_input(
    client: TestClient, project_id: str
) -> None:
    uploaded = _upload(client, project_id, "plano.dxf")
    state = get_state(client)
    base = datetime(2026, 1, 1, 12, tzinfo=UTC)
    task_ids: dict[str, uuid.UUID] = {}
    with state.session_factory() as session:
        for offset, status in enumerate(["completed", "failed", "cancelled", "running"]):
            task_id = uuid.uuid4()
            task_ids[status] = task_id
            session.add(
                Task(
                    id=task_id,
                    project_id=uuid.UUID(project_id),
                    file_id=uuid.UUID(uploaded["id"]),
                    agent_id="cad_agent",
                    action="analyze_dxf",
                    status=status,
                    execution_mode="read_only",
                    input_data={},
                    options={},
                    summary={},
                    warnings=[],
                    created_at=datetime(2026, 1, 10 + offset, 12, tzinfo=UTC),
                    updated_at=base,
                )
            )
        session.commit()

    filtered = client.get(
        f"/api/v1/projects/{project_id}/tasks",
        params=[("status", "completed"), ("status", "failed")],
    ).json()
    assert {item["task_id"] for item in filtered["items"]} == {
        str(task_ids["completed"]),
        str(task_ids["failed"]),
    }
    assert filtered["total"] == 2

    single = client.get(
        f"/api/v1/projects/{project_id}/tasks", params={"status": "running"}
    ).json()
    assert [item["task_id"] for item in single["items"]] == [str(task_ids["running"])]
    assert single["total"] == 1

    by_date = client.get(
        f"/api/v1/projects/{project_id}/tasks",
        params={"created_from": "2026-01-11", "created_to": "2026-01-12"},
    ).json()
    assert {item["task_id"] for item in by_date["items"]} == {
        str(task_ids["failed"]),
        str(task_ids["cancelled"]),
    }
    assert by_date["total"] == 2

    combined = client.get(
        f"/api/v1/projects/{project_id}/tasks",
        params={"status": "cancelled", "created_from": "2026-01-12", "created_to": "2026-01-12"},
    ).json()
    assert [item["task_id"] for item in combined["items"]] == [str(task_ids["cancelled"])]

    invalid_status = client.get(
        f"/api/v1/projects/{project_id}/tasks", params={"status": "unknown"}
    )
    assert invalid_status.status_code == 422

    bad_range = client.get(
        f"/api/v1/projects/{project_id}/tasks",
        params={"created_from": "2026-02-01", "created_to": "2026-01-01"},
    )
    assert bad_range.status_code == 422
    assert bad_range.json()["error"]["code"] == "invalid_input"


def test_reports_search_and_date_filter(client: TestClient, project_id: str) -> None:
    uploaded = _upload(client, project_id, "plano.dxf")
    analyze = client.post(f"/api/v1/files/{uploaded['id']}/analyze", json={})
    assert analyze.status_code == 202, analyze.text
    assert wait_for_task(client, analyze.json()["task_id"])["report_id"]

    state = get_state(client)
    extra_ids: list[uuid.UUID] = []
    with state.session_factory() as session:
        for index, title in enumerate(["Reporte final vivienda", "Reporte borrador 100%"]):
            report_id = uuid.uuid4()
            extra_ids.append(report_id)
            session.add(
                Report(
                    id=report_id,
                    project_id=uuid.UUID(project_id),
                    file_id=uuid.UUID(uploaded["id"]),
                    report_type="dxf_analysis",
                    title=title,
                    json_path=f"projects/{project_id}/reports/{report_id}.json",
                    report_metadata={},
                    created_at=datetime(2026, 2, 10 + index, 12, tzinfo=UTC),
                )
            )
        session.commit()

    search = client.get(
        f"/api/v1/projects/{project_id}/reports", params={"q": "VIVIENDA"}
    ).json()
    assert [item["id"] for item in search["items"]] == [str(extra_ids[0])]
    assert search["total"] == 1

    escaped = client.get(
        f"/api/v1/projects/{project_id}/reports", params={"q": "100%"}
    ).json()
    assert [item["id"] for item in escaped["items"]] == [str(extra_ids[1])]

    wildcard = client.get(
        f"/api/v1/projects/{project_id}/reports", params={"q": "%"}
    ).json()
    assert [item["id"] for item in wildcard["items"]] == [str(extra_ids[1])]
    assert wildcard["total"] == 1

    no_match = client.get(
        f"/api/v1/projects/{project_id}/reports", params={"q": "%z%"}
    ).json()
    assert no_match["items"] == []
    assert no_match["total"] == 0

    by_date = client.get(
        f"/api/v1/projects/{project_id}/reports",
        params={"created_from": "2026-02-10", "created_to": "2026-02-10"},
    ).json()
    assert [item["id"] for item in by_date["items"]] == [str(extra_ids[0])]
    assert by_date["total"] == 1

    bad_range = client.get(
        f"/api/v1/projects/{project_id}/reports",
        params={"created_from": "2026-03-01", "created_to": "2026-02-01"},
    )
    assert bad_range.status_code == 422
    assert bad_range.json()["error"]["code"] == "invalid_input"

    missing = client.get(f"/api/v1/projects/{uuid.uuid4()}/reports", params={"q": "x"})
    assert missing.status_code == 404


def test_audit_date_filter_and_validation(client: TestClient, project_id: str) -> None:
    state = get_state(client)
    with state.session_factory() as session:
        row = session.scalar(
            select(AuditEvent).where(AuditEvent.project_id == uuid.UUID(project_id))
        )
        assert row is not None
        row.created_at = datetime(2026, 4, 5, 9, tzinfo=UTC)
        session.commit()

    included = client.get(
        f"/api/v1/projects/{project_id}/audit",
        params={"created_from": "2026-04-05", "created_to": "2026-04-05"},
    ).json()
    assert included["total"] == 1
    assert included["items"][0]["action"] == "project.created"

    excluded = client.get(
        f"/api/v1/projects/{project_id}/audit",
        params={"created_from": "2026-04-06"},
    ).json()
    assert excluded["total"] == 0

    bad_range = client.get(
        f"/api/v1/projects/{project_id}/audit",
        params={"created_from": "2026-05-01", "created_to": "2026-04-01"},
    )
    assert bad_range.status_code == 422
    assert bad_range.json()["error"]["code"] == "invalid_input"
