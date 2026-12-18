"""Prueba opt-in contra PostgreSQL real (job ``postgres`` de CI).

Requiere ``ARQAI_TEST_POSTGRES=1`` y ``DATABASE_URL`` apuntando a una base
PostgreSQL con las migraciones aplicadas (``alembic upgrade head``). No se
ejecuta por defecto para no exigir PostgreSQL en el entorno local.
"""

from __future__ import annotations

import os
import uuid
from pathlib import Path

import pytest
from app.core.config import Settings
from app.core.database import create_db_engine
from app.main import create_app
from conftest import wait_for_task
from fastapi.testclient import TestClient
from sqlalchemy import inspect

pytestmark = pytest.mark.skipif(
    os.environ.get("ARQAI_TEST_POSTGRES") != "1",
    reason=(
        "Prueba opt-in de PostgreSQL; defina ARQAI_TEST_POSTGRES=1 y "
        "DATABASE_URL de PostgreSQL con migraciones aplicadas."
    ),
)

FIXTURES = Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "dxf"
EXPECTED_TABLES = {
    "alembic_version",
    "projects",
    "files",
    "file_versions",
    "audit_events",
    "tasks",
    "task_runs",
    "reports",
    "chat_messages",
}


def test_postgres_migrations_and_analysis_flow(tmp_path: Path) -> None:
    database_url = os.environ.get("DATABASE_URL", "")
    assert database_url.startswith("postgresql"), (
        "DATABASE_URL debe apuntar a PostgreSQL (postgresql+psycopg://...)"
    )

    engine = create_db_engine(database_url)
    try:
        tables = set(inspect(engine).get_table_names())
    finally:
        engine.dispose()
    assert EXPECTED_TABLES <= tables, f"Faltan tablas migradas: {EXPECTED_TABLES - tables}"

    settings = Settings(
        app_env="test",
        database_url=database_url,
        storage_root=tmp_path / "data",
        log_level="WARNING",
        max_upload_mb=5,
        ai_enabled=False,
    )
    application = create_app(settings=settings, init_db=False)
    with TestClient(application) as client:
        ready = client.get("/api/v1/health/ready")
        assert ready.status_code == 200, ready.text
        assert ready.json()["checks"] == {"database": "ok", "storage": "ok"}

        created = client.post(
            "/api/v1/projects",
            json={
                "name": f"PG {uuid.uuid4().hex[:8]}",
                "description": "Prueba de humo sobre PostgreSQL",
            },
        )
        assert created.status_code == 201, created.text
        project_id = created.json()["id"]

        content = (FIXTURES / "fx01_rect_closed_m.dxf").read_bytes()
        uploaded = client.post(
            f"/api/v1/projects/{project_id}/files",
            files={"file": ("fx01_rect_closed_m.dxf", content, "application/octet-stream")},
        )
        assert uploaded.status_code == 201, uploaded.text
        file_id = uploaded.json()["id"]

        started = client.post(f"/api/v1/files/{file_id}/analyze", json={})
        assert started.status_code == 202, started.text
        task = wait_for_task(client, started.json()["task_id"], timeout=30.0)
        assert task["status"] == "completed", task
        assert task["summary"]["valid"] == 1
        assert task["summary"]["detected"] == 1

        reports = client.get(f"/api/v1/projects/{project_id}/reports")
        assert reports.status_code == 200, reports.text
        assert reports.json()["total"] == 1
        report_id = reports.json()["items"][0]["id"]

        downloaded = client.get(f"/api/v1/reports/{report_id}/download?format=xlsx")
        assert downloaded.status_code == 200, downloaded.text
        assert downloaded.content[:2] == b"PK"

        tasks = client.get(f"/api/v1/projects/{project_id}/tasks")
        assert tasks.status_code == 200, tasks.text
        assert tasks.json()["total"] == 1
