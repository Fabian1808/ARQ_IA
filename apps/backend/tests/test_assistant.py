"""Pruebas del asistente IA local (Dia 9)."""

import os
import uuid
from pathlib import Path
from typing import Any

import pytest
from app.models import AuditEvent
from app.models.entities import ChatMessage as ChatMessageRecord
from conftest import get_state, wait_for_task
from fastapi.testclient import TestClient

from packages.ai import AIProviderError, ChatMessage, ChatResult

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = ROOT / "tests" / "fixtures" / "dxf"


class FakeProvider:
    """Proveedor determinista para probar el orquestador sin red."""

    name = "fake"
    model = "fake-1"

    def __init__(self, reply: str = "Respuesta de prueba.", error: Exception | None = None) -> None:
        self.reply = reply
        self.error = error
        self.calls: list[tuple[list[ChatMessage], float | None, int | None]] = []

    def chat(
        self,
        messages: Any,
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> ChatResult:
        self.calls.append((list(messages), temperature, max_tokens))
        if self.error is not None:
            raise self.error
        return ChatResult(
            content=self.reply,
            provider=self.name,
            model=self.model,
            duration_ms=12,
            prompt_tokens=100,
            completion_tokens=20,
        )

    def list_models(self) -> list[str]:
        return [self.model]

    def available(self) -> bool:
        return self.error is None


def _upload_fixture(client: TestClient, project_id: str, name: str) -> dict[str, Any]:
    content = (FIXTURES / name).read_bytes()
    response = client.post(
        f"/api/v1/projects/{project_id}/files",
        files={"file": (name, content, "application/octet-stream")},
    )
    assert response.status_code == 201, response.text
    return response.json()


def _analyze(client: TestClient, file_id: str) -> dict[str, Any]:
    response = client.post(f"/api/v1/files/{file_id}/analyze", json={})
    assert response.status_code == 202, response.text
    return wait_for_task(client, response.json()["task_id"])


def _analyze_fixture(client: TestClient, project_id: str, name: str) -> dict[str, Any]:
    uploaded = _upload_fixture(client, project_id, name)
    return _analyze(client, uploaded["id"])


def _chat(client: TestClient, project_id: str, payload: dict[str, Any]) -> Any:
    return client.post(f"/api/v1/projects/{project_id}/chat", json=payload)


def test_chat_uses_verified_summary_and_persists_history(
    client: TestClient, project_id: str
) -> None:
    analysis = _analyze_fixture(client, project_id, "fx01_rect_closed_m.dxf")
    fake = FakeProvider("El area geometrica calculada es 20 m2 y el perimetro 18 m.")
    get_state(client).ai_provider = fake

    response = _chat(
        client,
        project_id,
        {"message": "Que area se calculo?", "task_id": analysis["task_id"]},
    )
    assert response.status_code == 200, response.text
    body = response.json()

    assert body["reply"] == fake.reply
    assert body["provider"] == "fake"
    assert body["model"] == "fake-1"
    assert body["usage"] == {"prompt_tokens": 100, "completion_tokens": 20}
    assert body["context"]["task_id"] == analysis["task_id"]
    assert body["context"]["filename"] == "fx01_rect_closed_m.dxf"
    assert body["context"]["units"] == "m"
    assert body["context"]["summary"]["valid"] == 1
    assert body["context"]["auto_selected"] is False
    assert body["context"]["context_chars"] > 0
    assert body["warnings"] == []

    assert len(fake.calls) == 1
    sent_messages, temperature, max_tokens = fake.calls[0]
    system = sent_messages[0]
    assert system.role == "system"
    assert "CONTEXTO VERIFICADO" in system.content
    assert "fx01_rect_closed_m.dxf" in system.content
    assert "MUROS" in system.content
    assert "20" in system.content
    assert "SECTION" not in system.content
    assert "HEADER" not in system.content
    assert sent_messages[-1].role == "user"
    assert sent_messages[-1].content == "Que area se calculo?"
    assert temperature == pytest.approx(0.2)
    assert max_tokens == 700

    history = client.get(
        f"/api/v1/projects/{project_id}/chat/history",
        params={"conversation_id": body["conversation_id"]},
    )
    assert history.status_code == 200, history.text
    history_body = history.json()
    assert history_body["total"] == 2
    assert [item["role"] for item in history_body["items"]] == ["user", "assistant"]
    assert history_body["items"][0]["content"] == "Que area se calculo?"
    assert history_body["items"][1]["content"] == fake.reply
    assert history_body["items"][1]["provider"] == "fake"

    session_factory = get_state(client).session_factory
    with session_factory() as session:
        actions = [event.action for event in session.query(AuditEvent).all()]
        stored = session.query(ChatMessageRecord).all()
        assert "assistant.chat" in actions
        assert len(stored) == 2


def test_chat_continues_conversation_with_history(client: TestClient, project_id: str) -> None:
    analysis = _analyze_fixture(client, project_id, "fx01_rect_closed_m.dxf")
    fake = FakeProvider("Respuesta uno.")
    get_state(client).ai_provider = fake

    first = _chat(
        client, project_id, {"message": "Primera pregunta", "task_id": analysis["task_id"]}
    ).json()
    second = _chat(
        client,
        project_id,
        {
            "message": "Segunda pregunta",
            "task_id": analysis["task_id"],
            "conversation_id": first["conversation_id"],
        },
    )
    assert second.status_code == 200, second.text

    sent_messages = fake.calls[1][0]
    assert [message.role for message in sent_messages] == [
        "system",
        "user",
        "assistant",
        "user",
    ]
    assert sent_messages[1].content == "Primera pregunta"
    assert sent_messages[2].content == "Respuesta uno."
    assert sent_messages[3].content == "Segunda pregunta"

    history = client.get(
        f"/api/v1/projects/{project_id}/chat/history",
        params={"conversation_id": first["conversation_id"]},
    ).json()
    assert history["total"] == 4


def test_chat_auto_selects_latest_analysis(client: TestClient, project_id: str) -> None:
    analysis = _analyze_fixture(client, project_id, "fx03_arc_bulge_m.dxf")
    fake = FakeProvider("El area incluye el arco.")
    get_state(client).ai_provider = fake

    response = _chat(client, project_id, {"message": "Que area hay?"})
    assert response.status_code == 200, response.text
    body = response.json()

    assert body["context"]["auto_selected"] is True
    assert body["context"]["task_id"] == analysis["task_id"]
    assert body["context"]["filename"] == "fx03_arc_bulge_m.dxf"
    assert "22.28" in fake.calls[0][0][0].content


def test_chat_uses_report_context(client: TestClient, project_id: str) -> None:
    analysis = _analyze_fixture(client, project_id, "fx01_rect_closed_m.dxf")
    fake = FakeProvider("Reporte revisado.")
    get_state(client).ai_provider = fake

    response = _chat(
        client,
        project_id,
        {"message": "Resume el reporte", "report_id": analysis["report_id"]},
    )
    assert response.status_code == 200, response.text
    body = response.json()

    assert body["context"]["report_id"] == analysis["report_id"]
    assert body["context"]["task_id"] == analysis["task_id"]
    assert body["context"]["filename"] == "fx01_rect_closed_m.dxf"
    assert "CONTEXTO VERIFICADO" in fake.calls[0][0][0].content


def test_chat_without_analysis_does_not_invent_data(
    client: TestClient, project_id: str
) -> None:
    fake = FakeProvider("No hay analisis disponible.")
    get_state(client).ai_provider = fake

    response = _chat(client, project_id, {"message": "Cual es el area?"})
    assert response.status_code == 200, response.text
    body = response.json()

    assert body["context"]["task_id"] is None
    assert body["context"]["filename"] is None
    assert body["context"]["auto_selected"] is False
    system = fake.calls[0][0][0].content
    assert "no hay analisis DXF completado" in system
    assert "No invente areas" in system


def test_chat_can_disable_analysis_context(client: TestClient, project_id: str) -> None:
    _analyze_fixture(client, project_id, "fx01_rect_closed_m.dxf")
    fake = FakeProvider("Sin contexto.")
    get_state(client).ai_provider = fake

    response = _chat(
        client,
        project_id,
        {"message": "Hola", "include_analysis_context": False},
    )
    assert response.status_code == 200, response.text
    body = response.json()

    assert body["context"]["task_id"] is None
    assert body["context"]["summary"] == {}
    system = fake.calls[0][0][0].content
    assert "desactivo el contexto de analisis" in system
    assert "fx01_rect_closed_m.dxf" not in system


def test_chat_provider_failure_returns_503_and_audits(
    client: TestClient, project_id: str
) -> None:
    analysis = _analyze_fixture(client, project_id, "fx01_rect_closed_m.dxf")
    fake = FakeProvider(error=AIProviderError("ai_unavailable", "Sin conexion"))
    get_state(client).ai_provider = fake

    response = _chat(
        client, project_id, {"message": "Hola", "task_id": analysis["task_id"]}
    )
    assert response.status_code == 503
    body = response.json()
    assert body["error"]["code"] == "ai_unavailable"
    assert body["error"]["details"]["code"] == "ai_unavailable"
    assert body["error"]["details"]["provider"] == "fake"

    session_factory = get_state(client).session_factory
    with session_factory() as session:
        actions = [event.action for event in session.query(AuditEvent).all()]
        assert "assistant.chat_failed" in actions
        assert session.query(ChatMessageRecord).count() == 0


def test_chat_rejects_invalid_requests(client: TestClient, project_id: str) -> None:
    empty = _chat(client, project_id, {"message": "   "})
    assert empty.status_code == 422
    assert empty.json()["error"]["code"] == "validation_error"

    both = _chat(
        client,
        project_id,
        {"message": "Hola", "task_id": str(uuid.uuid4()), "report_id": str(uuid.uuid4())},
    )
    assert both.status_code == 422

    too_many = _chat(client, project_id, {"message": "Hola", "history_limit": 99})
    assert too_many.status_code == 422


def test_chat_rejects_task_from_another_project(client: TestClient, project_id: str) -> None:
    other = client.post("/api/v1/projects", json={"name": "Otro proyecto"})
    assert other.status_code == 201
    other_id = other.json()["id"]
    analysis = _analyze_fixture(client, other_id, "fx01_rect_closed_m.dxf")
    get_state(client).ai_provider = FakeProvider()

    response = _chat(
        client, project_id, {"message": "Hola", "task_id": analysis["task_id"]}
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_chat_disabled_returns_503(client: TestClient, project_id: str) -> None:
    get_state(client).ai_provider = FakeProvider()
    settings = get_state(client).settings
    settings.ai_enabled = False
    try:
        response = _chat(client, project_id, {"message": "Hola"})
    finally:
        settings.ai_enabled = True

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "ai_unavailable"
    assert response.json()["error"]["details"]["hint"]


def test_chat_accepts_ollama_provider_alias(client: TestClient, project_id: str) -> None:
    get_state(client).ai_provider = FakeProvider()
    settings = get_state(client).settings
    previous = settings.ai_provider
    settings.ai_provider = "ollama"
    try:
        response = _chat(client, project_id, {"message": "Hola"})
    finally:
        settings.ai_provider = previous

    assert response.status_code == 200, response.text
    assert response.json()["reply"]


def test_ai_status_reports_provider_and_models(client: TestClient) -> None:
    get_state(client).ai_provider = FakeProvider()

    response = client.get("/api/v1/ai/status")
    assert response.status_code == 200, response.text
    body = response.json()

    assert body["enabled"] is True
    assert body["provider"] == "local"
    assert body["model"] == "fake-1"
    assert body["available"] is True
    assert body["model_available"] is True
    assert body["models"] == ["fake-1"]
    assert body["think"] is False
    assert body["external_ai_enabled"] is False


@pytest.mark.skipif(
    os.environ.get("ARQAI_TEST_OLLAMA") != "1",
    reason="Prueba de integracion real; defina ARQAI_TEST_OLLAMA=1 para ejecutarla.",
)
def test_real_ollama_answers_from_summary(client: TestClient, project_id: str) -> None:
    analysis = _analyze_fixture(client, project_id, "fx01_rect_closed_m.dxf")

    response = _chat(
        client,
        project_id,
        {
            "message": "En una frase, que area y perimetro se calcularon?",
            "task_id": analysis["task_id"],
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["provider"] == "ollama"
    assert body["model"]
    assert len(body["reply"]) > 10
    assert "20" in body["reply"]
