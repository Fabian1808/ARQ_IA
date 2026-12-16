"""Punto de entrada de la aplicacion FastAPI de ARQ-AI."""

import logging
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.api.router import api_router
from app.core.config import Settings, get_settings
from app.core.database import Base, create_db_engine, create_session_factory
from app.core.handlers import register_exception_handlers
from app.core.logging import configure_logging
from app.services.ai import build_provider
from app.services.storage import ProjectStorage

logger = logging.getLogger(__name__)

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


def create_app(settings: Settings | None = None, *, init_db: bool = False) -> FastAPI:
    """Fabrica de aplicaciones (util para pruebas y despliegue)."""
    settings = settings or get_settings()
    configure_logging(settings)

    engine = create_db_engine(settings.database_url)
    session_factory = create_session_factory(engine)
    storage = ProjectStorage(settings.storage_root)

    if init_db:
        from app import models  # noqa: F401  (registra las tablas en Base.metadata)

        Base.metadata.create_all(engine)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        storage.ensure_root()
        logger.info(
            "ARQ-AI iniciado env=%s db=%s storage=%s",
            settings.app_env,
            settings.database_url.split("://", 1)[0],
            storage.root,
        )
        yield
        engine.dispose()

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Backend local de ARQ-AI. La geometria se calcula con codigo determinista; "
            "la IA no inventa datos ni modifica archivos originales."
        ),
        lifespan=lifespan,
    )
    application.state.settings = settings
    application.state.engine = engine
    application.state.session_factory = session_factory
    application.state.storage = storage
    application.state.ai_provider = build_provider(settings)

    application.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(application)

    @application.middleware("http")
    async def _log_requests(request: Request, call_next):  # type: ignore[no-untyped-def]
        started = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - started) * 1000
        logger.info(
            "%s %s -> %s (%.1f ms)",
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
        )
        return response

    application.include_router(api_router, prefix="/api/v1")

    # Interfaz web compilada (Dia 10). En desarrollo se usa Vite en el puerto 5173.
    if FRONTEND_DIST.is_dir():
        application.mount(
            "/app", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend"
        )

        @application.get("/", include_in_schema=False)
        def _frontend_redirect() -> RedirectResponse:
            return RedirectResponse(url="/app/")

    return application


app = create_app()
