"""Errores de aplicacion y respuestas consistentes."""

from typing import Any


class AppError(Exception):
    """Error de negocio con codigo HTTP, codigo interno y mensaje."""

    status_code: int = 400
    code: str = "bad_request"

    def __init__(self, message: str, *, details: Any | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"


class ConflictError(AppError):
    status_code = 409
    code = "conflict"


class PayloadTooLargeError(AppError):
    status_code = 413
    code = "payload_too_large"


class UnsupportedMediaTypeError(AppError):
    status_code = 415
    code = "unsupported_media_type"


class InvalidInputError(AppError):
    status_code = 422
    code = "invalid_input"


class PathSecurityError(AppError):
    status_code = 400
    code = "invalid_path"


class ServiceUnavailableError(AppError):
    status_code = 503
    code = "service_unavailable"


class AIUnavailableError(ServiceUnavailableError):
    code = "ai_unavailable"
