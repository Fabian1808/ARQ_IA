r"""Crea un proyecto de demostracion con un DXF de referencia y lo analiza.

Uso:
    .\.venv\Scripts\python.exe scripts\demo_seed.py
    .\.venv\Scripts\python.exe scripts\demo_seed.py --base-url http://127.0.0.1:8013
    .\.venv\Scripts\python.exe scripts\demo_seed.py --fixture RUTA\AL\PLANO.dxf

No usa dependencias externas: solo la biblioteca estandar.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import uuid
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FIXTURE = ROOT / "tests" / "fixtures" / "dxf" / "fx01_rect_closed_m.dxf"


def _configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except OSError:
            pass


def _request_json(
    method: str, url: str, payload: dict | None = None, timeout: float = 120.0
) -> dict:
    data = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = Request(url, data=data, headers=headers, method=method)
    with urlopen(request, timeout=timeout) as response:
        raw = response.read()
    return json.loads(raw.decode("utf-8")) if raw else {}


def _wait_for_task(api: str, task_id: str, timeout: float = 300.0) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        task = _request_json("GET", f"{api}/tasks/{task_id}", timeout=30.0)
        if task.get("status") not in {"pending", "running", "cancelling"}:
            return task
        time.sleep(0.2)
    raise TimeoutError(f"La tarea {task_id} no termino en {timeout:.0f} s")


def _upload_dxf(api: str, project_id: str, path: Path) -> dict:
    boundary = f"----arqai{uuid.uuid4().hex}"
    content = path.read_bytes()
    header = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{path.name}"\r\n'
        "Content-Type: application/dxf\r\n\r\n"
    ).encode()
    footer = f"\r\n--{boundary}--\r\n".encode()
    body = header + content + footer
    request = Request(
        f"{api}/projects/{project_id}/files",
        data=body,
        method="POST",
        headers={
            "Accept": "application/json",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
    )
    with urlopen(request, timeout=120.0) as response:
        return json.loads(response.read().decode("utf-8"))


def _find_project(api: str, name: str) -> dict | None:
    listing = _request_json("GET", f"{api}/projects?limit=100&offset=0")
    for project in listing.get("items", []):
        if project.get("name") == name:
            return project
    return None


def _number(value: object) -> str:
    if value is None:
        return "—"
    if isinstance(value, (int, float)):
        return f"{value:.2f}".rstrip("0").rstrip(".")
    return str(value)


def _plural(count: int, singular: str, plural: str) -> str:
    return singular if count == 1 else plural


def main() -> int:
    _configure_stdout()
    parser = argparse.ArgumentParser(description="Siembra un proyecto demo en ARQ-AI.")
    parser.add_argument(
        "--base-url",
        default="http://127.0.0.1:8000",
        help="URL del backend (por defecto http://127.0.0.1:8000).",
    )
    parser.add_argument(
        "--fixture",
        default=str(DEFAULT_FIXTURE),
        help="Ruta del DXF a cargar (por defecto FX-01).",
    )
    parser.add_argument(
        "--project-name",
        default="Demo FX-01",
        help="Nombre del proyecto (se reutiliza si ya existe).",
    )
    parser.add_argument(
        "--description",
        default="Proyecto de demostracion generado por scripts/demo_seed.py",
        help="Descripcion del proyecto.",
    )
    parser.add_argument(
        "--disciplines",
        default="ARQUITECTURA",
        help="Disciplinas separadas por coma.",
    )
    args = parser.parse_args()

    base = args.base_url.rstrip("/")
    if base.endswith("/api/v1"):
        api = base
        ui_base = base[: -len("/api/v1")]
    else:
        api = f"{base}/api/v1"
        ui_base = base

    fixture = Path(args.fixture)
    if not fixture.is_absolute():
        fixture = (ROOT / fixture).resolve()
    if not fixture.is_file():
        print(f"No se encontro el fixture: {fixture}", file=sys.stderr)
        return 2

    try:
        health = _request_json("GET", f"{api}/health")
    except (HTTPError, URLError, TimeoutError) as exc:
        print(f"No se pudo conectar al backend en {api}: {exc}", file=sys.stderr)
        print("Inicia el backend con: .\\scripts\\dev.ps1", file=sys.stderr)
        return 2

    print(f"Backend: {api} ({health.get('status', 'ok')})")

    project = _find_project(api, args.project_name)
    if project is None:
        disciplines = [item.strip() for item in args.disciplines.split(",") if item.strip()]
        project = _request_json(
            "POST",
            f"{api}/projects",
            {
                "name": args.project_name,
                "description": args.description,
                "disciplines": disciplines,
            },
        )
        print(f"Proyecto creado: {project['name']} ({project['id']})")
    else:
        print(f"Proyecto reutilizado: {project['name']} ({project['id']})")

    uploaded = _upload_dxf(api, project["id"], fixture)
    print(
        f"DXF cargado: {uploaded['filename']} v{uploaded['version']} "
        f"(SHA-256 {uploaded['sha256'][:12]}…)"
    )

    queued = _request_json("POST", f"{api}/files/{uploaded['id']}/analyze", {}, timeout=30.0)
    analysis = _wait_for_task(api, queued["task_id"])
    summary = analysis.get("summary", {})
    source = analysis.get("source", {}) or {}
    valid = int(summary.get("valid", 0) or 0)
    detected = int(summary.get("detected", 0) or 0)
    warnings = int(summary.get("warnings", 0) or 0)
    print(
        f"Analisis {analysis.get('status')}: "
        f"{valid} {_plural(valid, 'valida', 'validas')} de {detected} "
        f"{_plural(detected, 'polilinea', 'polilineas')}, "
        f"{warnings} {_plural(warnings, 'advertencia', 'advertencias')}."
    )
    print(
        f"Unidades: {source.get('units_label', 'desconocidas')} "
        f"(codigo {source.get('units_code')}); "
        f"tolerancia {source.get('tolerance')}"
    )

    for result in analysis.get("results", []):
        print(
            f"  - {result.get('handle')} [{result.get('layer')}] "
            f"estado={result.get('status')} "
            f"area={_number(result.get('area'))} "
            f"perimetro={_number(result.get('perimeter'))}"
        )

    for warning in analysis.get("warnings", []):
        print(f"  ! {warning.get('code')}: {warning.get('message')}")

    report_id = analysis.get("report_id")
    if report_id:
        formats = analysis.get("report_formats", [])
        print(f"Reporte {report_id}: {', '.join(formats)}")
        for fmt in formats:
            print(f"  {fmt.upper()}: {api}/reports/{report_id}/download?format={fmt}")

    print("")
    print(f"Interfaz integrada: {ui_base}/app/ (si existe apps/frontend/dist)")
    print("Desarrollo con Vite: http://127.0.0.1:5173/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
