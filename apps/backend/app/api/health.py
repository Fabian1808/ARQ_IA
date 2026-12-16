"""Endpoints de salud y disponibilidad real (readiness)."""

import logging
import uuid
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.deps import AppSettings
from app.schemas.health import HealthResponse, ReadinessResponse

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health(settings: AppSettings) -> HealthResponse:
    return HealthResponse(
        status="ok",
        app=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
    )


@router.get("/health/live", response_model=HealthResponse)
def health_live(settings: AppSettings) -> HealthResponse:
    """Sonda de vida: el proceso responde (no toca base de datos ni disco)."""
    return health(settings)


@router.get("/health/ready", response_model=ReadinessResponse)
def health_ready(request: Request) -> JSONResponse:
    """Sonda de disponibilidad: comprueba base de datos y almacenamiento."""
    checks: dict[str, str] = {}

    engine = request.app.state.engine
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception:  # noqa: BLE001  (se reporta como no listo sin tumbar la API)
        logger.warning("Readiness: base de datos no disponible", exc_info=True)
        checks["database"] = "error"

    storage = request.app.state.storage
    try:
        storage.ensure_root()
        probe: Path = storage.root / f".ready-{uuid.uuid4().hex}.tmp"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        checks["storage"] = "ok"
    except Exception:  # noqa: BLE001
        logger.warning("Readiness: almacenamiento no escribible", exc_info=True)
        checks["storage"] = "error"

    ready = all(value == "ok" for value in checks.values())
    payload = ReadinessResponse(status="ready" if ready else "not_ready", checks=checks)
    return JSONResponse(status_code=200 if ready else 503, content=payload.model_dump())
