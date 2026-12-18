"""Pruebas de retencion, limpieza controlada y deduplicacion por hash."""

from __future__ import annotations

import json
import os
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from app.models.entities import AuditEvent, ChatMessage, Report, Task
from app.services.retention import apply_cleanup, plan_cleanup
from app.services.storage import ProjectStorage
from conftest import get_state, wait_for_task
from fastapi.testclient import TestClient
from sqlalchemy import select

from scripts.cleanup import main as cleanup_main

FIXTURES = Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "dxf"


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


def _backdate(
    client: TestClient,
    task_id: str,
    report_id: str,
    *,
    days: int,
) -> None:
    moment = datetime.now(UTC) - timedelta(days=days)
    state = get_state(client)
    with state.session_factory() as session:
        task = session.get(Task, uuid.UUID(task_id))
        assert task is not None
        task.created_at = moment
        task.updated_at = moment
        task.completed_at = moment
        report = session.get(Report, uuid.UUID(report_id))
        assert report is not None
        report.created_at = moment
        session.commit()


def test_plan_cleanup_is_dry_run_and_keeps_latest_per_file(
    client: TestClient, project_id: str
) -> None:
    uploaded = _upload_fixture(client, project_id, "fx01_rect_closed_m.dxf")
    older = _analyze(client, uploaded["id"])
    newer = _analyze(client, uploaded["id"])
    _backdate(client, older["task_id"], older["report_id"], days=60)
    _backdate(client, newer["task_id"], newer["report_id"], days=50)

    state = get_state(client)
    storage: ProjectStorage = state.storage
    project_uuid = uuid.UUID(project_id)
    project_dir = storage.project_dir(project_uuid)

    with state.session_factory() as session:
        plan = plan_cleanup(
            session,
            storage,
            older_than_days=30,
            keep_latest=1,
            now=datetime.now(UTC),
        )

    assert plan.task_ids == [uuid.UUID(older["task_id"])]
    assert plan.report_ids == [uuid.UUID(older["report_id"])]
    assert len(plan.files) == 3
    assert plan.total_files == 3
    assert plan.total_bytes > 0

    # La planificacion no borra nada.
    with state.session_factory() as session:
        assert session.get(Task, uuid.UUID(older["task_id"])) is not None
        assert session.get(Report, uuid.UUID(older["report_id"])) is not None
    for relative in (
        f"reports/{older['report_id']}.json",
        f"exports/{older['report_id']}.csv",
        f"exports/{older['report_id']}.xlsx",
    ):
        assert (project_dir / relative).is_file()


def test_apply_cleanup_removes_old_analysis_and_keeps_original_and_latest(
    client: TestClient, project_id: str
) -> None:
    uploaded = _upload_fixture(client, project_id, "fx01_rect_closed_m.dxf")
    older = _analyze(client, uploaded["id"])
    newer = _analyze(client, uploaded["id"])
    _backdate(client, older["task_id"], older["report_id"], days=60)
    _backdate(client, newer["task_id"], newer["report_id"], days=50)

    state = get_state(client)
    storage: ProjectStorage = state.storage
    project_uuid = uuid.UUID(project_id)
    project_dir = storage.project_dir(project_uuid)
    original = project_dir / "originals" / f"{uploaded['id']}.dxf"
    original_bytes = original.read_bytes()

    with state.session_factory() as session:
        session.add(
            ChatMessage(
                project_id=project_uuid,
                conversation_id=uuid.uuid4(),
                role="user",
                content="Pregunta asociada al analisis antiguo",
                context_task_id=uuid.UUID(older["task_id"]),
            )
        )
        session.commit()
        plan = plan_cleanup(
            session,
            storage,
            older_than_days=30,
            keep_latest=1,
            now=datetime.now(UTC),
        )
        result = apply_cleanup(session, storage, plan)

    assert result["tasks_deleted"] == 1
    assert result["reports_deleted"] == 1
    assert result["files_deleted"] == 3
    assert result["freed_bytes"] > 0
    assert result["warnings"] == []

    with state.session_factory() as session:
        assert session.get(Task, uuid.UUID(older["task_id"])) is None
        assert session.get(Report, uuid.UUID(older["report_id"])) is None
        assert session.get(Task, uuid.UUID(newer["task_id"])) is not None
        assert session.get(Report, uuid.UUID(newer["report_id"])) is not None
        chat = session.scalar(select(ChatMessage))
        assert chat is not None and chat.context_task_id is None
        audit = session.scalar(
            select(AuditEvent).where(AuditEvent.action == "retention.cleanup")
        )
        assert audit is not None
        assert audit.details["tasks_deleted"] == 1
        assert audit.details["reports_deleted"] == 1

    assert not (project_dir / f"reports/{older['report_id']}.json").exists()
    assert not (project_dir / f"exports/{older['report_id']}.csv").exists()
    assert not (project_dir / f"exports/{older['report_id']}.xlsx").exists()
    assert (project_dir / f"reports/{newer['report_id']}.json").is_file()
    assert (project_dir / f"exports/{newer['report_id']}.xlsx").is_file()
    assert original.read_bytes() == original_bytes


def test_cleanup_removes_old_orphans_and_temp_uploads_only(
    client: TestClient, project_id: str
) -> None:
    _upload_fixture(client, project_id, "fx01_rect_closed_m.dxf")
    state = get_state(client)
    storage: ProjectStorage = state.storage
    project_uuid = uuid.UUID(project_id)
    project_dir = storage.project_dir(project_uuid)
    old_ts = (datetime.now(UTC) - timedelta(days=60)).timestamp()
    recent_ts = datetime.now(UTC).timestamp()

    old_orphan = project_dir / "reports" / "huerfano.json"
    old_orphan.write_text("{}", encoding="utf-8")
    os.utime(old_orphan, (old_ts, old_ts))
    old_temp = project_dir / "working" / ".upload-viejo.tmp"
    old_temp.write_bytes(b"tmp")
    os.utime(old_temp, (old_ts, old_ts))
    recent_orphan = project_dir / "exports" / "reciente.csv"
    recent_orphan.write_text("a,b", encoding="utf-8")
    os.utime(recent_orphan, (recent_ts, recent_ts))
    original = next((project_dir / "originals").iterdir())
    original_bytes = original.read_bytes()

    with state.session_factory() as session:
        plan = plan_cleanup(
            session, storage, older_than_days=30, keep_latest=1, now=datetime.now(UTC)
        )
        assert {(item.relative_path) for item in plan.orphan_files} == {
            "reports/huerfano.json",
            "working/.upload-viejo.tmp",
        }
        result = apply_cleanup(session, storage, plan)

    assert result["orphan_files_deleted"] == 2
    assert not old_orphan.exists()
    assert not old_temp.exists()
    assert recent_orphan.is_file()
    assert original.read_bytes() == original_bytes


def test_cleanup_cli_dry_run_requires_confirmation_and_applies_with_yes(
    client: TestClient,
    project_id: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    uploaded = _upload_fixture(client, project_id, "fx01_rect_closed_m.dxf")
    older = _analyze(client, uploaded["id"])
    newer = _analyze(client, uploaded["id"])
    _backdate(client, older["task_id"], older["report_id"], days=60)
    _backdate(client, newer["task_id"], newer["report_id"], days=50)

    state = get_state(client)
    db_url = state.settings.database_url
    storage_root = str(state.settings.storage_root)
    base_args = [
        "--days",
        "30",
        "--keep-latest",
        "1",
        "--database-url",
        db_url,
        "--storage-root",
        storage_root,
    ]

    # Dry-run por defecto.
    assert cleanup_main(base_args) == 0
    output = capsys.readouterr().out
    assert "Simulacion" in output
    with state.session_factory() as session:
        assert session.get(Task, uuid.UUID(older["task_id"])) is not None

    # --apply sin confirmacion no borra nada.
    monkeypatch.setattr("builtins.input", lambda _prompt: "NO")
    assert cleanup_main([*base_args, "--apply"]) == 1
    assert "cancelada" in capsys.readouterr().err
    with state.session_factory() as session:
        assert session.get(Task, uuid.UUID(older["task_id"])) is not None

    # --apply --yes elimina y reporta en JSON.
    assert cleanup_main([*base_args, "--apply", "--yes", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["applied"] is True
    assert payload["tasks_deleted"] == 1
    assert payload["reports_deleted"] == 1
    with state.session_factory() as session:
        assert session.get(Task, uuid.UUID(older["task_id"])) is None
        assert session.get(Task, uuid.UUID(newer["task_id"])) is not None


def test_cleanup_rejects_invalid_policy_values() -> None:
    with pytest.raises(ValueError):
        plan_cleanup(
            None,  # type: ignore[arg-type]
            ProjectStorage(Path("data")),
            older_than_days=-1,
            keep_latest=1,
        )
    with pytest.raises(ValueError):
        plan_cleanup(
            None,  # type: ignore[arg-type]
            ProjectStorage(Path("data")),
            older_than_days=30,
            keep_latest=0,
        )
