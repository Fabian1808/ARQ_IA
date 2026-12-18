"""Pruebas de integracion del analisis DXF (Dias 6-8)."""

import io
import json
import math
from pathlib import Path

import openpyxl
import pytest
from conftest import sha256_of, wait_for_task
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = ROOT / "tests" / "fixtures" / "dxf"


def _upload_fixture(client: TestClient, project_id: str, name: str) -> dict:
    content = (FIXTURES / name).read_bytes()
    response = client.post(
        f"/api/v1/projects/{project_id}/files",
        files={"file": (name, content, "application/octet-stream")},
    )
    assert response.status_code == 201, response.text
    return response.json()


def _analyze(client: TestClient, file_id: str, payload: dict | None = None) -> dict:
    response = client.post(f"/api/v1/files/{file_id}/analyze", json=payload)
    assert response.status_code == 202, response.text
    body = response.json()
    assert body["status"] == "pending"
    return wait_for_task(client, body["task_id"])


def test_analyze_rectangle_generates_reports_and_downloads(
    client: TestClient, project_id: str
) -> None:
    uploaded = _upload_fixture(client, project_id, "fx01_rect_closed_m.dxf")
    body = _analyze(client, uploaded["id"])

    assert body["status"] == "completed"
    assert body["summary"] == {
        "detected": 1,
        "valid": 1,
        "open": 0,
        "invalid": 0,
        "warnings": 0,
        "entities_total": 1,
        "layers": 3,
        "texts": 0,
        "blocks_definitions": 0,
        "block_inserts": 0,
    }
    assert body["source"]["units"] == "m"
    assert body["source"]["units_known"] is True
    assert body["source"]["file_hash"] == sha256_of(
        (FIXTURES / "fx01_rect_closed_m.dxf").read_bytes()
    )
    result = body["results"][0]
    assert result["status"] == "valid"
    assert result["area"] == 20.0
    assert result["perimeter"] == 18.0
    assert result["area_m2"] == 20.0
    assert result["perimeter_m"] == 18.0
    assert result["closed"] is True
    assert result["has_bulges"] is False
    assert body["report_formats"] == ["json", "csv", "xlsx"]

    layers = {layer["name"]: layer for layer in body["inventory"]["layers"]}
    assert layers["MUROS"]["entity_count"] == 1
    assert layers["MUROS"]["defined_in_table"] is False
    assert layers["MUROS"]["color"] is None
    assert layers["0"]["defined_in_table"] is True

    task = client.get(f"/api/v1/tasks/{body['task_id']}")
    assert task.status_code == 200
    assert task.json()["status"] == "completed"
    assert task.json()["summary"]["valid"] == 1

    report = client.get(f"/api/v1/reports/{body['report_id']}")
    assert report.status_code == 200
    report_body = report.json()
    assert report_body["available_formats"] == ["json", "csv", "xlsx"]
    assert report_body["summary"]["valid"] == 1
    assert report_body["source"]["filename"] == "fx01_rect_closed_m.dxf"
    for file_format in ("json", "csv", "xlsx"):
        assert file_format in report_body["files"]

    json_download = client.get(f"/api/v1/reports/{body['report_id']}/download?format=json")
    assert json_download.status_code == 200
    payload = json.loads(json_download.content)
    assert payload["results"][0]["area"] == 20.0
    assert payload["source"]["file_hash"] == uploaded["sha256"]

    csv_download = client.get(f"/api/v1/reports/{body['report_id']}/download?format=csv")
    assert csv_download.status_code == 200
    csv_text = csv_download.content.decode("utf-8-sig")
    assert "fx01_rect_closed_m.dxf" in csv_text
    assert uploaded["sha256"] in csv_text
    assert "area_unidades" in csv_text
    assert "MUROS" in csv_text

    xlsx_download = client.get(f"/api/v1/reports/{body['report_id']}/download?format=xlsx")
    assert xlsx_download.status_code == 200
    workbook = openpyxl.load_workbook(io.BytesIO(xlsx_download.content), data_only=True)
    assert {"Resumen", "Areas", "Capas", "Advertencias", "Inventario"}.issubset(
        set(workbook.sheetnames)
    )
    areas_sheet = workbook["Areas"]
    headers = [cell.value for cell in areas_sheet[1]]
    assert "area_unidades" in headers
    area_column = headers.index("area_unidades") + 1
    assert areas_sheet.cell(row=2, column=area_column).value == 20.0


def test_analyze_open_polyline_has_warning_and_no_area(
    client: TestClient, project_id: str
) -> None:
    uploaded = _upload_fixture(client, project_id, "fx02_open_polyline_m.dxf")
    body = _analyze(client, uploaded["id"])

    assert body["status"] == "completed_with_warnings"
    assert body["summary"]["open"] == 1
    assert body["summary"]["valid"] == 0
    assert body["results"][0]["status"] == "open"
    assert body["results"][0]["area"] is None
    assert body["results"][0]["length"] == 8.0
    assert [warning["code"] for warning in body["warnings"]] == ["open_polyline"]


def test_analyze_arc_bulge_computes_exact_area(client: TestClient, project_id: str) -> None:
    uploaded = _upload_fixture(client, project_id, "fx03_arc_bulge_m.dxf")
    body = _analyze(client, uploaded["id"])

    result = body["results"][0]
    assert result["status"] == "valid"
    assert result["has_bulges"] is True
    assert result["area"] == pytest.approx(16.0 + 2.0 * math.pi)
    assert result["perimeter"] == pytest.approx(12.0 + 2.0 * math.pi)


def test_analyze_self_intersection_is_invalid(client: TestClient, project_id: str) -> None:
    uploaded = _upload_fixture(client, project_id, "fx04_self_intersecting_m.dxf")
    body = _analyze(client, uploaded["id"])

    result = body["results"][0]
    assert result["status"] == "invalid"
    assert result["valid"] is False
    assert result["area"] is None
    assert result["self_intersecting"] is True
    assert [warning["code"] for warning in body["warnings"]] == ["self_intersection"]


def test_analyze_nested_blocks_inventory(client: TestClient, project_id: str) -> None:
    uploaded = _upload_fixture(client, project_id, "fx05_nested_blocks_m.dxf")
    body = _analyze(client, uploaded["id"])

    blocks = body["inventory"]["blocks"]
    definitions = {definition["name"]: definition for definition in blocks["definitions"]}
    assert set(definitions) == {"A", "B"}
    assert definitions["B"]["nested_blocks"] == ["A"]
    assert blocks["total_insert_entities"] == 3
    assert blocks["modelspace_inserts"] == 2
    assert body["summary"]["blocks_definitions"] == 2
    assert body["summary"]["block_inserts"] == 3
    assert body["summary"]["detected"] == 0
    assert "no_polylines" in [warning["code"] for warning in body["warnings"]]


def test_analyze_millimeters_reports_explicit_conversion(
    client: TestClient, project_id: str
) -> None:
    uploaded = _upload_fixture(client, project_id, "fx06_rect_closed_mm.dxf")
    body = _analyze(client, uploaded["id"])

    assert body["source"]["units"] == "mm"
    result = body["results"][0]
    assert result["area"] == 20_000_000.0
    assert result["perimeter"] == 18_000.0
    assert result["area_m2"] == 20.0
    assert result["perimeter_m"] == 18.0


def test_analyze_mixed_open_and_closed(client: TestClient, project_id: str) -> None:
    uploaded = _upload_fixture(client, project_id, "fx07_open_and_closed_m.dxf")
    body = _analyze(client, uploaded["id"])

    assert body["summary"]["detected"] == 2
    assert body["summary"]["valid"] == 1
    assert body["summary"]["open"] == 1
    valid = [result for result in body["results"] if result["status"] == "valid"][0]
    assert valid["area"] == 6.0
    assert valid["perimeter"] == 10.0


def test_analyze_duplicates_are_reported_not_deleted(
    client: TestClient, project_id: str
) -> None:
    uploaded = _upload_fixture(client, project_id, "fx08_duplicates_m.dxf")
    body = _analyze(client, uploaded["id"])

    duplicate_warnings = [
        warning for warning in body["warnings"] if warning["code"] == "duplicate_entities"
    ]
    assert len(duplicate_warnings) == 2
    assert {warning["details"]["entity_type"] for warning in duplicate_warnings} == {
        "LINE",
        "LWPOLYLINE",
    }
    assert body["summary"]["detected"] == 2
    assert body["summary"]["valid"] == 2


def test_analyze_texts_out_of_bounds(client: TestClient, project_id: str) -> None:
    uploaded = _upload_fixture(client, project_id, "fx09_texts_out_of_bounds_m.dxf")
    body = _analyze(client, uploaded["id"])

    texts = body["inventory"]["texts"]
    assert len(texts) == 3
    out_of_bounds = [text for text in texts if text["out_of_bounds"]]
    assert len(out_of_bounds) == 1
    assert out_of_bounds[0]["text"] == "Fuera"
    assert "text_out_of_bounds" in [warning["code"] for warning in body["warnings"]]


def test_analyze_overlapping_contours_reported(client: TestClient, project_id: str) -> None:
    uploaded = _upload_fixture(client, project_id, "fx10_overlapping_contours_m.dxf")
    body = _analyze(client, uploaded["id"])

    assert body["summary"]["detected"] == 2
    assert body["summary"]["valid"] == 2
    overlap_warnings = [
        warning for warning in body["warnings"] if warning["code"] == "overlapping_contours"
    ]
    assert len(overlap_warnings) == 1
    assert len(overlap_warnings[0]["details"]["handles"]) == 2
    assert [result["area"] for result in body["results"]] == [16.0, 16.0]


def test_analyze_options_can_disable_exports(client: TestClient, project_id: str) -> None:
    uploaded = _upload_fixture(client, project_id, "fx01_rect_closed_m.dxf")
    body = _analyze(client, uploaded["id"], {"export_csv": False, "export_xlsx": False})

    assert body["report_formats"] == ["json"]
    report = client.get(f"/api/v1/reports/{body['report_id']}").json()
    assert report["available_formats"] == ["json"]
    csv_download = client.get(f"/api/v1/reports/{body['report_id']}/download?format=csv")
    assert csv_download.status_code == 404


def test_analyze_unknown_file_and_report(client: TestClient) -> None:
    import uuid

    missing_file = client.post(f"/api/v1/files/{uuid.uuid4()}/analyze", json={})
    assert missing_file.status_code == 404

    missing_task = client.get(f"/api/v1/tasks/{uuid.uuid4()}")
    assert missing_task.status_code == 404

    missing_report = client.get(f"/api/v1/reports/{uuid.uuid4()}")
    assert missing_report.status_code == 404


def test_task_approve_requires_pending_status(client: TestClient, project_id: str) -> None:
    uploaded = _upload_fixture(client, project_id, "fx01_rect_closed_m.dxf")
    body = _analyze(client, uploaded["id"])

    response = client.post(f"/api/v1/tasks/{body['task_id']}/approve")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"


def test_report_download_rejects_unknown_format(client: TestClient, project_id: str) -> None:
    uploaded = _upload_fixture(client, project_id, "fx01_rect_closed_m.dxf")
    body = _analyze(client, uploaded["id"])

    response = client.get(f"/api/v1/reports/{body['report_id']}/download?format=pdf")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_project_task_and_report_lists(client: TestClient, project_id: str) -> None:
    first = _analyze(client, _upload_fixture(client, project_id, "fx01_rect_closed_m.dxf")["id"])
    second = _analyze(client, _upload_fixture(client, project_id, "fx03_arc_bulge_m.dxf")["id"])

    tasks = client.get(f"/api/v1/projects/{project_id}/tasks")
    assert tasks.status_code == 200, tasks.text
    body = tasks.json()
    assert body["total"] == 2
    assert body["limit"] == 20
    assert body["offset"] == 0
    assert {item["task_id"] for item in body["items"]} == {first["task_id"], second["task_id"]}
    item = next(entry for entry in body["items"] if entry["task_id"] == first["task_id"])
    assert item["action"] == "analyze_dxf"
    assert item["status"] == "completed"
    assert item["summary"]["valid"] == 1
    assert item["report_id"] == first["report_id"]

    reports = client.get(f"/api/v1/projects/{project_id}/reports")
    assert reports.status_code == 200, reports.text
    report_body = reports.json()
    assert report_body["total"] == 2
    assert {entry["id"] for entry in report_body["items"]} == {
        first["report_id"],
        second["report_id"],
    }
    assert report_body["items"][0]["available_formats"] == ["json", "csv", "xlsx"]

    paged = client.get(f"/api/v1/projects/{project_id}/tasks?limit=1&offset=1").json()
    assert paged["total"] == 2
    assert len(paged["items"]) == 1


def test_project_activity_lists_are_scoped(client: TestClient, project_id: str) -> None:
    import uuid

    _analyze(client, _upload_fixture(client, project_id, "fx01_rect_closed_m.dxf")["id"])
    other = client.post("/api/v1/projects", json={"name": "Otro proyecto"})
    assert other.status_code == 201
    other_id = other.json()["id"]
    _analyze(client, _upload_fixture(client, other_id, "fx03_arc_bulge_m.dxf")["id"])

    assert client.get(f"/api/v1/projects/{project_id}/tasks").json()["total"] == 1
    assert client.get(f"/api/v1/projects/{other_id}/tasks").json()["total"] == 1

    missing = client.get(f"/api/v1/projects/{uuid.uuid4()}/tasks")
    assert missing.status_code == 404
    missing_reports = client.get(f"/api/v1/projects/{uuid.uuid4()}/reports")
    assert missing_reports.status_code == 404


def test_analysis_limits_emit_explicit_warnings_instead_of_blocking(
    client: TestClient, project_id: str
) -> None:
    from conftest import get_state

    settings = get_state(client).settings
    previous = (
        settings.analysis_max_self_intersection_edges,
        settings.analysis_max_overlap_contours,
    )
    settings.analysis_max_self_intersection_edges = 1
    settings.analysis_max_overlap_contours = 1
    try:
        uploaded = _upload_fixture(client, project_id, "fx10_overlapping_contours_m.dxf")
        body = _analyze(client, uploaded["id"])
    finally:
        settings.analysis_max_self_intersection_edges = previous[0]
        settings.analysis_max_overlap_contours = previous[1]

    codes = {warning["code"] for warning in body["warnings"]}
    assert "self_intersection_check_skipped" in codes
    assert "overlap_check_skipped" in codes
    skip_warning = next(
        warning
        for warning in body["warnings"]
        if warning["code"] == "overlap_check_skipped"
    )
    assert skip_warning["details"]["max_overlap_contours"] == 1
    # Las areas individuales se siguen reportando aunque no se verifique superposicion.
    assert all(result["valid"] for result in body["results"] if result["closed"])
