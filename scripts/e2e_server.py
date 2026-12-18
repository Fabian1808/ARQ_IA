"""Servidor aislado para pruebas E2E de ARQ-AI.

Crea un directorio temporal con SQLite y almacenamiento propios, aplica las
migraciones Alembic y levanta FastAPI en loopback sirviendo el build de la
interfaz. No lee ni modifica `data/` ni `.env` (las variables de entorno
tienen prioridad sobre el archivo `.env`).
"""

from __future__ import annotations

import argparse
import atexit
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND_PATH = ROOT / "apps" / "backend"


def _prepare_environment(temp_dir: Path) -> None:
    db_path = (temp_dir / "e2e.db").as_posix()
    storage_path = (temp_dir / "storage").as_posix()
    os.environ["DATABASE_URL"] = f"sqlite:///{db_path}"
    os.environ["STORAGE_ROOT"] = storage_path
    os.environ["APP_ENV"] = "e2e"
    os.environ["AI_ENABLED"] = "false"
    os.environ["ALLOW_REMOTE"] = "false"
    os.environ["API_TOKEN"] = ""
    os.environ["LOG_LEVEL"] = "WARNING"
    os.environ["ANALYSIS_MAX_WORKERS"] = "1"


def _run_migrations() -> None:
    from alembic import command
    from alembic.config import Config

    config = Config(str(ROOT / "alembic.ini"))
    command.upgrade(config, "head")


def main() -> int:
    parser = argparse.ArgumentParser(description="Servidor E2E aislado de ARQ-AI.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8010)
    args = parser.parse_args()

    temp_dir = Path(tempfile.mkdtemp(prefix="arqai-e2e-"))
    atexit.register(shutil.rmtree, temp_dir, ignore_errors=True)
    _prepare_environment(temp_dir)
    os.chdir(ROOT)
    for path in (ROOT, BACKEND_PATH):
        if str(path) not in sys.path:
            sys.path.insert(0, str(path))

    _run_migrations()

    import uvicorn

    uvicorn.run(
        "app.main:app",
        app_dir=str(BACKEND_PATH),
        host=args.host,
        port=args.port,
        log_level="warning",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
