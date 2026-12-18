"""Punto de entrada de la aplicacion FastAPI de ARQ-AI."""

import logging
import threading
import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.api.router import api_router
from app.core.config import Settings, get_settings
from app.core.database import Base, create_db_engine, create_session_factory
from app.core.handlers import error_envelope, register_exception_handlers
from app.core.logging import configure_logging
from app.core.security import (
    is_loopback_host,
    request_token,
    requires_api_token,
    token_matches,
)
from app.services.ai import build_provider
from app.services.analysis_jobs import AnalysisJobRunner
from app.services.storage import ProjectStorage
from app.services.tasks import recover_interrupted_tasks

logger = logging.getLogger(__name__)

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
REQUEST_ID_HEADER = "X-Request-ID"


def create_app(settings: Settings | None = None, *, init_db: bool = False) -> FastAPI:
    """Fabrica de aplicaciones (util para pruebas y despliegue)."""
    settings = settings or get_settings()
    configure_logging(settings)

    engine = create_db_engine(settings.database_url)
    session_factory = create_session_factory(engine)
    storage = ProjectStorage(settings.storage_root)
    chat_semaphore = threading.BoundedSemaphore(max(1, settings.ai_max_concurrent_requests))
    analysis_runner = AnalysisJobRunner(session_factory, storage, settings)

    if init_db:
        from app import models  # noqa: F401  (registra las tablas en Base.metadata)

        Base.metadata.create_all(engine)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        storage.ensure_root()
        with session_factory() as session:
            try:
                recovered = recover_interrupted_tasks(session)
                if recovered:
                    logger.warning(
                        "Tareas interrumpidas marcadas como fallidas al iniciar: %s", recovered
                    )
            except Exception:  # noqa: BLE001  (tablas aun no migradas, p. ej. en pruebas)
                session.rollback()
                logger.debug("No se pudieron revisar tareas interrumpidas al iniciar")
        logger.info(
            "ARQ-AI iniciado env=%s db=%s storage=%s",
            settings.app_env,
            settings.database_url.split("://", 1)[0],
            storage.root,
        )
        try:
            yield
        finally:
            analysis_runner.shutdown()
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
    application.state.chat_semaphore = chat_semaphore
    application.state.analysis_runner = analysis_runner

    @application.middleware("http")
    async def _request_context(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        request_id = request.headers.get(REQUEST_ID_HEADER) or uuid.uuid4().hex
        request.state.request_id = request_id
        started = time.perf_counter()
        path = request.url.path

        client_host = request.client.host if request.client else None
        response: Response
        if not settings.allow_remote and not is_loopback_host(client_host):
            response = error_envelope(
                403,
                "remote_not_allowed",
                (
                    "Acceso remoto bloqueado. ARQ-AI solo acepta conexiones locales "
                    "(127.0.0.1 / ::1). Para habilitar la red local defina ALLOW_REMOTE=true "
                    "y, preferentemente, API_TOKEN."
                ),
                {"client_host": client_host, "allow_remote": False},
                request_id=request_id,
            )
        elif (
            settings.api_token_active
            and request.method != "OPTIONS"
            and requires_api_token(path)
            and not token_matches(settings.api_token or "", request_token(request))
        ):
            response = error_envelope(
                401,
                "unauthorized",
                (
                    "Token de acceso requerido o invalido. Envie la cabecera X-API-Token "
                    "(o Authorization: Bearer <token>)."
                ),
                {"header": "X-API-Token"},
                request_id=request_id,
            )
        else:
            response = await call_next(request)

        response.headers[REQUEST_ID_HEADER] = request_id
        elapsed_ms = (time.perf_counter() - started) * 1000
        logger.info(
            "request_id=%s %s %s -> %s (%.1f ms) host=%s",
            request_id,
            request.method,
            path,
            response.status_code,
            elapsed_ms,
            client_host,
        )
        return response

    # CORS se agrega al final para envolver al middleware anterior y que los
    # errores 401/403 tambien lleguen al navegador con cabeceras CORS.
    application.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=[REQUEST_ID_HEADER],
    )

    register_exception_handlers(application)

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
