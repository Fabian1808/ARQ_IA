"""Fixtures comunes de pruebas del backend."""

import hashlib
import io
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import ezdxf
import pytest
from app.core.config import Settings
from app.main import create_app
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path: Path) -> Iterator[TestClient]:
    """Cliente HTTP contra una app aislada (SQLite y almacenamiento temporales)."""
    settings = Settings(
        app_env="test",
        database_url=f"sqlite:///{(tmp_path / 'test.db').as_posix()}",
        storage_root=tmp_path / "data",
        log_level="WARNING",
        max_upload_mb=5,
    )
    application = create_app(settings=settings, init_db=True)
    with TestClient(application) as test_client:
        yield test_client


def make_dxf_bytes(
    width: float = 5.0, height: float = 4.0, *, closed: bool = True
) -> bytes:
    """Genera un DXF ASCII valido con una polilinea rectangular."""
    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = 6  # metros
    msp = doc.modelspace()
    msp.add_lwpolyline(
        [(0.0, 0.0), (width, 0.0), (width, height), (0.0, height)],
        close=closed,
        dxfattribs={"layer": "MUROS"},
    )
    stream = io.StringIO()
    doc.write(stream)
    return stream.getvalue().encode("utf-8")


def sha256_of(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def get_state(client: TestClient) -> Any:
    """Accede a ``app.state`` sin depender del tipado interno de Starlette."""
    return client.app.state  # type: ignore[attr-defined]


def wait_for_task(
    client: TestClient, task_id: str, *, timeout: float = 10.0
) -> dict[str, Any]:
    """Espera a que una tarea asincrona salga de los estados activos."""
    deadline = time.monotonic() + timeout
    last: dict[str, Any] | None = None
    while time.monotonic() < deadline:
        response = client.get(f"/api/v1/tasks/{task_id}")
        assert response.status_code == 200, response.text
        last = response.json()
        if last["status"] not in {"pending", "running", "cancelling"}:
            return last
        time.sleep(0.02)
    raise AssertionError(f"La tarea {task_id} no termino en {timeout}s: {last}")


@pytest.fixture()
def project_id(client: TestClient) -> str:
    response = client.post(
        "/api/v1/projects",
        json={"name": "Proyecto de prueba", "description": "Vivienda unifamiliar"},
    )
    assert response.status_code == 201, response.text
    return str(response.json()["id"])
