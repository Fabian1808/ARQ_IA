"""Limpieza controlada de analisis y reportes antiguos de ARQ-AI.

Uso:
    .\\.venv\\Scripts\\python.exe scripts\\cleanup.py
    .\\.venv\\Scripts\\python.exe scripts\\cleanup.py --days 30
    .\\.venv\\Scripts\\python.exe scripts\\cleanup.py --apply

Por defecto solo simula (dry-run) y no modifica la base ni los archivos. Con
``--apply`` elimina tareas de analisis terminales antiguas, sus reportes y
archivos asociados, ademas de reportes/exportaciones huerfanos y temporales
de carga antiguos. Siempre conserva los ultimos ``RETENTION_KEEP_LATEST``
analisis por archivo (1 por defecto) y nunca toca ``originals/`` ni
manifiestos.

Antes de aplicar pide confirmacion interactiva escribiendo ``CONFIRMAR``;
``--yes`` la omite para automatizacion.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND_PATH = ROOT / "apps" / "backend"
for _path in (ROOT, BACKEND_PATH):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from app.core.config import Settings  # noqa: E402
from app.core.database import create_db_engine, create_session_factory  # noqa: E402
from app.services.retention import (  # noqa: E402
    CleanupPlan,
    apply_cleanup,
    plan_cleanup,
)
from app.services.storage import ProjectStorage  # noqa: E402


def _configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except OSError:
            pass


def _format_size(size: int) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024
    return f"{value:.1f} GB"


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Limpieza controlada de analisis y reportes antiguos de ARQ-AI."
    )
    parser.add_argument(
        "--days",
        type=int,
        default=None,
        help="Antiguedad minima en dias (por defecto RETENTION_DAYS)",
    )
    parser.add_argument(
        "--keep-latest",
        type=int,
        default=None,
        help="Analisis recientes a conservar por archivo (por defecto RETENTION_KEEP_LATEST)",
    )
    parser.add_argument("--database-url", default=None, help="Sobrescribe DATABASE_URL")
    parser.add_argument(
        "--storage-root", default=None, help="Sobrescribe STORAGE_ROOT (data/)"
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Elimina de verdad; sin esta opcion solo simula",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Confirma sin preguntar (requiere --apply)",
    )
    parser.add_argument("--json", action="store_true", help="Salida en JSON")
    return parser


def _print_plan(plan: CleanupPlan, *, apply_requested: bool) -> None:
    mode = "Aplicacion" if apply_requested else "Simulacion (sin cambios)"
    print(f"{mode}: antiguedad > {plan.older_than_days} dias; conservar ultimos "
          f"{plan.keep_latest} analisis por archivo.")
    print(f"Corte: {plan.cutoff.isoformat()}")
    print(f"Tareas de analisis a eliminar: {len(plan.task_ids)}")
    print(f"Reportes a eliminar: {len(plan.report_ids)}")
    print(
        f"Archivos de reporte a eliminar: {len(plan.files)} "
        f"({_format_size(plan.total_bytes)})"
    )
    print(
        f"Archivos huerfanos/temporales antiguos: {len(plan.orphan_files)} "
        f"({_format_size(sum(item.size_bytes for item in plan.orphan_files))})"
    )


def main(argv: list[str] | None = None) -> int:
    _configure_stdout()
    args = _build_parser().parse_args(argv)

    settings = Settings()
    if args.database_url:
        settings.database_url = args.database_url
    if args.storage_root:
        settings.storage_root = Path(args.storage_root)
    days = settings.retention_days if args.days is None else args.days
    keep_latest = (
        settings.retention_keep_latest if args.keep_latest is None else args.keep_latest
    )
    if days < 0:
        print("ERROR: --days debe ser >= 0", file=sys.stderr)
        return 2
    if keep_latest < 1:
        print("ERROR: --keep-latest debe ser >= 1", file=sys.stderr)
        return 2

    engine = create_db_engine(settings.database_url)
    session_factory = create_session_factory(engine)
    storage = ProjectStorage(settings.storage_root)
    try:
        with session_factory() as db:
            plan = plan_cleanup(
                db,
                storage,
                older_than_days=days,
                keep_latest=keep_latest,
            )
            if not args.apply:
                if args.json:
                    print(json.dumps(plan.as_dict(), ensure_ascii=False, indent=2))
                else:
                    _print_plan(plan, apply_requested=False)
                    if plan.task_ids or plan.total_files:
                        print("Use --apply para eliminar; se pedira confirmacion (o --yes).")
                return 0

            if not plan.task_ids and not plan.report_ids and not plan.total_files:
                if args.json:
                    print(
                        json.dumps(
                            {**plan.as_dict(), "applied": False, "message": "nada que limpiar"},
                            ensure_ascii=False,
                            indent=2,
                        )
                    )
                else:
                    print("Nada que limpiar.")
                return 0

            if not args.yes:
                if not args.json:
                    _print_plan(plan, apply_requested=True)
                try:
                    answer = input(
                        "Se eliminaran estos registros y archivos. "
                        "Escriba CONFIRMAR para continuar: "
                    )
                except EOFError:
                    answer = ""
                if answer.strip() != "CONFIRMAR":
                    print("Limpieza cancelada: no se confirmo.", file=sys.stderr)
                    return 1

            result = apply_cleanup(db, storage, plan)
            if args.json:
                print(
                    json.dumps(
                        {**plan.as_dict(), **result, "applied": True},
                        ensure_ascii=False,
                        indent=2,
                    )
                )
            else:
                _print_plan(plan, apply_requested=True)
                print(
                    f"Eliminado: {result['tasks_deleted']} tareas, "
                    f"{result['reports_deleted']} reportes, "
                    f"{result['files_deleted']} archivos "
                    f"({_format_size(int(result['freed_bytes']))} liberados)."
                )
                for warning in result["warnings"]:
                    print(f"ADVERTENCIA: {warning}", file=sys.stderr)
            return 0
    except Exception as exc:  # noqa: BLE001  (errores de BD/rutas en CLI)
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    finally:
        engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
