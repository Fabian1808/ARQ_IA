"""Utilidades comunes de esquemas."""

from datetime import UTC, datetime


def ensure_utc(value: datetime) -> datetime:
    """Normaliza fechas naive (SQLite) o con zona a UTC."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)
