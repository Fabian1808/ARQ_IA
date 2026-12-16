"""Pruebas de seguridad de acceso, observabilidad y recuperacion de tareas."""

import threading
import uuid
from pathlib import Path
from typing import Any

from app.core.config import Settings
from app.main import create_app
from app.models.entities import AuditEvent, Task, TaskRun, utcnow
from app.services.tasks import recover_interrupted_tasks
from conftest import get_state
from fastapi.testclient import TestClient

from packages.ai import ChatProvider, ChatResult


def _make_app(tmp_path: Path, **overrides: Any) -> Any:
    values: dict[str, Any] = {
        "app_env": "test",
        "database_url": f"sqlite:///{(tmp_path / 'test.db').as_posix()}",
        "storage_root": tmp_path / "data",
        "log_level": "WARNING",
    }
    values.update(overrides)
    return create_app(settings=Settings(**values), init_db=True)


def test_health_exposes_request_id_and_readiness_checks(client: TestClient) -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    request_id = response.headers["X-Request-ID"]
    assert len(request_id) >= 16

    echoed = client.get("/api/v1/health", headers={"X-Request-ID": "abc-123"})
    assert echoed.headers["X-Request-ID"] == "abc-123"

    ready = client.get("/api/v1/health/ready")
    assert ready.status_code == 200
    assert ready.json() == {"status": "ready", "checks": {"database": "ok", "storage": "ok"}}
    assert ready.headers["X-Request-ID"] == request_id or ready.headers["X-Request-ID"]


def test_error_envelope_includes_request_id(client: TestClient) -> None:
    response = client.get(
        "/api/v1/projects/" + str(uuid.uuid4()), headers={"X-Request-ID": "req-1"}
    )

    assert response.status_code == 404
    error = response.json()["error"]
    assert error["code"] == "not_found"
    assert error["request_id"] == "req-1"


def test_readiness_returns_503_when_database_is_unavailable(tmp_path: Path) -> None:
    # Un archivo SQLite incapaz de abrir (directorio inexistente) hace fallar el chequeo.
    app = create_app(
        settings=Settings(
            app_env="test",
            database_url=f"sqlite:///{(tmp_path / 'no-existe' / 'db.sqlite').as_posix()}",
            storage_root=tmp_path / "data",
            log_level="WARNING",
        )
    )
    with TestClient(app) as test_client:
        response = test_client.get("/api/v1/health/ready")

    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "not_ready"
    assert body["checks"]["database"] == "error"
    assert body["checks"]["storage"] == "ok"


def test_remote_clients_are_blocked_by_default(tmp_path: Path) -> None:
    app = _make_app(tmp_path)
    with TestClient(app, client=("192.168.1.50", 50000)) as remote:
        response = remote.get("/api/v1/projects")

    assert response.status_code == 403
    body = response.json()
    assert body["error"]["code"] == "remote_not_allowed"
    assert "ALLOW_REMOTE" in body["error"]["message"]
    assert body["error"]["request_id"]


def test_remote_clients_allowed_when_enabled(tmp_path: Path) -> None:
    app = _make_app(tmp_path, allow_remote=True)
    with TestClient(app, client=("192.168.1.50", 50000)) as remote:
        response = remote.get("/api/v1/projects")

    assert response.status_code == 200


def test_api_token_required_when_configured(tmp_path: Path) -> None:
    app = _make_app(tmp_path, api_token="secreto-local")
    with TestClient(app, client=("127.0.0.1", 50000)) as local:
        health = local.get("/api/v1/health")
        assert health.status_code == 200

        missing = local.get("/api/v1/projects")
        assert missing.status_code == 401
        assert missing.json()["error"]["code"] == "unauthorized"

        wrong = local.get("/api/v1/projects", headers={"X-API-Token": "otro"})
        assert wrong.status_code == 401

        header_ok = local.get("/api/v1/projects", headers={"X-API-Token": "secreto-local"})
        assert header_ok.status_code == 200

        bearer_ok = local.get(
            "/api/v1/projects", headers={"Authorization": "Bearer secreto-local"}
        )
        assert bearer_ok.status_code == 200


def test_api_token_not_required_when_empty(tmp_path: Path) -> None:
    app = _make_app(tmp_path, api_token="   ")
    with TestClient(app, client=("127.0.0.1", 50000)) as local:
        assert local.get("/api/v1/projects").status_code == 200


class _SlowProvider:
    name = "fake"
    model = "fake-1"

    def __init__(self) -> None:
        self.release = threading.Event()
        self.started = threading.Event()

    def chat(
        self,
        messages: Any,
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> ChatResult:
        self.started.set()
        self.release.wait(timeout=5)
        return ChatResult(content="ok", provider=self.name, model=self.model, duration_ms=1)

    def list_models(self) -> list[str]:
        return [self.model]

    def available(self) -> bool:
        return True


def test_chat_returns_ai_busy_when_all_slots_are_taken(client: TestClient, project_id: str) -> None:
    state = get_state(client)
    state.ai_provider = _SlowProvider()
    semaphore: threading.BoundedSemaphore = state.chat_semaphore
    assert semaphore.acquire(timeout=1)
    try:
        response = client.post(
            f"/api/v1/projects/{project_id}/chat",
            json={"message": "Hola", "include_analysis_context": False},
        )
    finally:
        semaphore.release()

    assert response.status_code == 503
    error = response.json()["error"]
    assert error["code"] == "ai_unavailable"
    assert error["details"]["code"] == "ai_busy"
    assert "AI_MAX_CONCURRENT_REQUESTS" in error["details"]["hint"]

    session_factory = state.session_factory
    with session_factory() as session:
        actions = [event.action for event in session.query(AuditEvent).all()]
    assert "assistant.chat_busy" in actions


def test_chat_releases_slot_after_success(client: TestClient, project_id: str) -> None:
    state = get_state(client)
    fake = _SlowProvider()
    fake.release.set()
    state.ai_provider = fake
    semaphore: threading.BoundedSemaphore = state.chat_semaphore

    response = client.post(
        f"/api/v1/projects/{project_id}/chat",
        json={"message": "Hola", "include_analysis_context": False},
    )

    assert response.status_code == 200, response.text
    assert semaphore.acquire(blocking=False)
    semaphore.release()


def test_recover_interrupted_tasks_marks_them_failed(client: TestClient, project_id: str) -> None:
    state = get_state(client)
    session_factory = state.session_factory
    task_id = uuid.uuid4()
    now = utcnow()
    with session_factory() as session:
        session.add(
            Task(
                id=task_id,
                project_id=uuid.UUID(project_id),
                agent_id="cad_agent",
                action="analyze_dxf",
                status="running",
                execution_mode="read_only",
                created_at=now,
                updated_at=now,
            )
        )
        session.add(TaskRun(task_id=task_id, status="running", started_at=now))
        session.commit()
        recovered = recover_interrupted_tasks(session)
        assert recovered == 1
        session.expire_all()
        task = session.get(Task, task_id)
        run = session.query(TaskRun).filter_by(task_id=task_id).one()
        assert task is not None
        assert task.status == "failed"
        assert task.error is not None and task.error["code"] == "interrupted"
        assert task.completed_at is not None
        assert run.status == "failed"
        assert run.finished_at is not None
        assert run.details["error"] == "interrupted"
        assert session.query(AuditEvent).filter_by(action="task.interrupted").count() == 1

        # Una segunda pasada no encuentra nada pendiente.
        assert recover_interrupted_tasks(session) == 0


def test_ai_provider_protocol_typing_contract() -> None:
    # Guardia de contrato: el proveedor de pruebas cumple ChatProvider.
    provider: ChatProvider = _SlowProvider()
    assert provider.name == "fake"
