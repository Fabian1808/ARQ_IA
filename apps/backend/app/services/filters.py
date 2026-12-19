"""Utilidades comunes para busqueda y filtros de listados."""

from datetime import UTC, date, datetime, time, timedelta

from app.core.errors import InvalidInputError


def clean_search(value: str | None) -> str | None:
    """Normaliza un texto de busqueda; vacio o solo espacios equivale a sin filtro."""
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


def created_range(
    created_from: date | None, created_to: date | None
) -> tuple[datetime | None, datetime | None]:
    """Convierte un rango de fechas inclusivo (UTC) en limites [inicio, fin)."""
    if created_from is not None and created_to is not None and created_from > created_to:
        raise InvalidInputError(
            "El rango de fechas es invalido: la fecha inicial es posterior a la final",
            details={
                "created_from": created_from.isoformat(),
                "created_to": created_to.isoformat(),
            },
        )
    start = (
        datetime.combine(created_from, time.min, tzinfo=UTC)
        if created_from is not None
        else None
    )
    end = (
        datetime.combine(created_to + timedelta(days=1), time.min, tzinfo=UTC)
        if created_to is not None
        else None
    )
    return start, end
