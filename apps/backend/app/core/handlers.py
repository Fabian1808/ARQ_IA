"""Manejo centralizado de excepciones para la API."""

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.errors import AppError

logger = logging.getLogger(__name__)


def _request_id(request: Request | None) -> str | None:
    if request is None:
        return None
    value = getattr(request.state, "request_id", None)
    return str(value) if value else None


def error_envelope(
    status_code: int,
    code: str,
    message: str,
    details: Any | None = None,
    *,
    request_id: str | None = None,
) -> JSONResponse:
    """Construye la respuesta JSON uniforme ``{"error": {...}}``."""
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "details": details,
                "request_id": request_id,
            }
        },
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Registra manejadores que devuelven siempre ``{"error": {...}}``."""

    @app.exception_handler(AppError)
    async def _handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        return error_envelope(
            exc.status_code,
            exc.code,
            exc.message,
            exc.details,
            request_id=_request_id(request),
        )

    @app.exception_handler(RequestValidationError)
    async def _handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        details = [
            {
                "loc": ".".join(str(part) for part in error.get("loc", ())),
                "msg": str(error.get("msg", "Valor invalido")),
                "type": str(error.get("type", "value_error")),
            }
            for error in exc.errors()
        ]
        return error_envelope(
            422,
            "validation_error",
            "Solicitud invalida",
            details,
            request_id=_request_id(request),
        )

    @app.exception_handler(StarletteHTTPException)
    async def _handle_http_error(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        code = "not_found" if exc.status_code == 404 else "http_error"
        message = str(exc.detail) if exc.detail else "Error HTTP"
        return error_envelope(
            exc.status_code, code, message, request_id=_request_id(request)
        )

    @app.exception_handler(Exception)
    async def _handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Error no controlado: %s", exc)
        return error_envelope(
            500,
            "internal_error",
            "Error interno del servidor",
            request_id=_request_id(request),
        )
