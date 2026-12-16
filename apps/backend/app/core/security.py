"""Utilidades de acceso: loopback, token opcional y cabeceras de seguridad."""

import hmac
import ipaddress

from fastapi import Request

_LOOPBACK_NAMES = {"localhost", "testclient"}
HEALTH_PATHS = {"/api/v1/health", "/api/v1/health/ready", "/api/v1/health/live"}


def is_loopback_host(host: str | None) -> bool:
    """True si el host del cliente es local (loopback) o un cliente de pruebas."""
    if not host:
        return False
    if host in _LOOPBACK_NAMES:
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def request_token(request: Request) -> str | None:
    """Lee el token de ``X-API-Token`` o de ``Authorization: Bearer``."""
    header = request.headers.get("x-api-token")
    if header:
        return header.strip()
    authorization = request.headers.get("authorization", "")
    if authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    return None


def token_matches(expected: str, provided: str | None) -> bool:
    """Compara tokens en tiempo constante."""
    if not provided:
        return False
    return hmac.compare_digest(expected.encode("utf-8"), provided.encode("utf-8"))


def requires_api_token(path: str) -> bool:
    """La API exige token salvo en los endpoints de salud (probes)."""
    return path.startswith("/api/v1") and path not in HEALTH_PATHS
