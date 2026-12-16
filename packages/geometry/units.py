"""Unidades DXF ($INSUNITS) y conversiones explicitas.

Regla: nunca se asume que un dibujo esta en metros. Si $INSUNITS es 0
(sin unidades) o desconocido, ``to_meters`` es ``None`` y no se convierten
resultados; los valores quedan en unidades del dibujo.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class UnitInfo:
    code: int
    name: str
    label: str
    to_meters: float | None


UNITLESS = UnitInfo(code=0, name="unitless", label="Sin unidades definidas", to_meters=None)

_UNITS: dict[int, UnitInfo] = {
    0: UNITLESS,
    1: UnitInfo(1, "in", "Pulgadas", 0.0254),
    2: UnitInfo(2, "ft", "Pies", 0.3048),
    3: UnitInfo(3, "mi", "Millas", 1609.344),
    4: UnitInfo(4, "mm", "Milimetros", 0.001),
    5: UnitInfo(5, "cm", "Centimetros", 0.01),
    6: UnitInfo(6, "m", "Metros", 1.0),
    7: UnitInfo(7, "km", "Kilometros", 1000.0),
    8: UnitInfo(8, "microin", "Micro pulgadas", 2.54e-8),
    9: UnitInfo(9, "mil", "Milesimas de pulgada", 2.54e-5),
    10: UnitInfo(10, "yd", "Yardas", 0.9144),
    11: UnitInfo(11, "angstrom", "Angstroms", 1e-10),
    12: UnitInfo(12, "nm", "Nanometros", 1e-9),
    13: UnitInfo(13, "um", "Micrones", 1e-6),
    14: UnitInfo(14, "dm", "Decimetros", 0.1),
    15: UnitInfo(15, "dam", "Decametros", 10.0),
    16: UnitInfo(16, "hm", "Hectometros", 100.0),
    21: UnitInfo(21, "ft_us", "Pies de agrimensura de EE. UU.", 1200.0 / 3937.0),
}


def unit_info(code: int | None) -> UnitInfo:
    """Devuelve la informacion de unidad para un codigo $INSUNITS."""
    if code is None:
        return UNITLESS
    try:
        numeric = int(code)
    except (TypeError, ValueError):
        return UnitInfo(-1, "unknown", "Unidad DXF desconocida", None)
    return _UNITS.get(
        numeric,
        UnitInfo(numeric, f"insunits_{numeric}", f"Unidad DXF no reconocida ({numeric})", None),
    )


def length_to_meters(length: float, unit: UnitInfo) -> float | None:
    """Convierte una longitud a metros si la unidad es conocida."""
    if unit.to_meters is None:
        return None
    return length * unit.to_meters


def area_to_square_meters(area: float, unit: UnitInfo) -> float | None:
    """Convierte un area a metros cuadrados si la unidad es conocida."""
    if unit.to_meters is None:
        return None
    return area * (unit.to_meters**2)
