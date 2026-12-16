"""Genera las fixtures DXF de referencia (Master Plan §9.4).

Uso:
    .\\.venv\\Scripts\\python.exe infrastructure/scripts/generate_dxf_fixtures.py

Cada fixture tiene un resultado esperado documentado en docs/TEST_PLAN.md.
Los archivos generados se guardan en tests/fixtures/dxf/.
"""

from pathlib import Path

import ezdxf

ROOT = Path(__file__).resolve().parents[2]
FIXTURES_DIR = ROOT / "tests" / "fixtures" / "dxf"

UNITS_METERS = 6
UNITS_MILLIMETERS = 4


def _new_document(units: int) -> ezdxf.document.Drawing:
    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = units
    return doc


def _rectangle(
    doc: ezdxf.document.Drawing,
    width: float,
    height: float,
    *,
    origin: tuple[float, float] = (0.0, 0.0),
    layer: str = "MUROS",
    closed: bool = True,
) -> None:
    x0, y0 = origin
    doc.modelspace().add_lwpolyline(
        [(x0, y0), (x0 + width, y0), (x0 + width, y0 + height), (x0, y0 + height)],
        close=closed,
        dxfattribs={"layer": layer},
    )


def fx01_rect_closed_m(path: Path) -> None:
    doc = _new_document(UNITS_METERS)
    _rectangle(doc, 5.0, 4.0)
    doc.saveas(path)


def fx02_open_polyline_m(path: Path) -> None:
    doc = _new_document(UNITS_METERS)
    doc.modelspace().add_lwpolyline(
        [(0.0, 0.0), (3.0, 0.0), (3.0, 2.0), (0.0, 2.0)],
        close=False,
        dxfattribs={"layer": "MUROS"},
    )
    doc.saveas(path)


def fx03_arc_bulge_m(path: Path) -> None:
    doc = _new_document(UNITS_METERS)
    # Rectangulo 4x4 con el lado inferior sustituido por un arco semicircular
    # exterior (bulge=1). Area = 16 + 2*pi; perimetro = 12 + 2*pi.
    doc.modelspace().add_lwpolyline(
        [(0.0, 0.0, 1.0), (4.0, 0.0, 0.0), (4.0, 4.0, 0.0), (0.0, 4.0, 0.0)],
        format="xyb",
        close=True,
        dxfattribs={"layer": "MUROS"},
    )
    doc.saveas(path)


def fx04_self_intersecting_m(path: Path) -> None:
    doc = _new_document(UNITS_METERS)
    doc.modelspace().add_lwpolyline(
        [(0.0, 0.0), (4.0, 4.0), (4.0, 0.0), (0.0, 4.0)],
        close=True,
        dxfattribs={"layer": "MUROS"},
    )
    doc.saveas(path)


def fx05_nested_blocks_m(path: Path) -> None:
    doc = _new_document(UNITS_METERS)
    block_a = doc.blocks.new(name="A")
    block_a.add_line((0.0, 0.0), (1.0, 0.0), dxfattribs={"layer": "DETALLE"})
    block_a.add_circle((0.5, 0.5), radius=0.25, dxfattribs={"layer": "DETALLE"})

    block_b = doc.blocks.new(name="B")
    block_b.add_blockref("A", (0.0, 0.0), dxfattribs={"layer": "DETALLE"})
    block_b.add_line((0.0, 0.0), (2.0, 2.0), dxfattribs={"layer": "DETALLE"})

    msp = doc.modelspace()
    msp.add_blockref("B", (0.0, 0.0), dxfattribs={"layer": "MOBILIARIO"})
    msp.add_blockref("B", (10.0, 0.0), dxfattribs={"layer": "MOBILIARIO"})
    doc.saveas(path)


def fx06_rect_closed_mm(path: Path) -> None:
    doc = _new_document(UNITS_MILLIMETERS)
    _rectangle(doc, 5000.0, 4000.0)
    doc.saveas(path)


def fx07_open_and_closed_m(path: Path) -> None:
    doc = _new_document(UNITS_METERS)
    _rectangle(doc, 2.0, 3.0)
    doc.modelspace().add_lwpolyline(
        [(10.0, 0.0), (13.0, 0.0), (13.0, 2.0), (10.0, 2.0)],
        close=False,
        dxfattribs={"layer": "MUROS"},
    )
    doc.saveas(path)


def fx08_duplicates_m(path: Path) -> None:
    doc = _new_document(UNITS_METERS)
    msp = doc.modelspace()
    for _ in range(2):
        msp.add_line((0.0, 0.0), (2.0, 0.0), dxfattribs={"layer": "LINEAS"})
    for _ in range(2):
        msp.add_lwpolyline(
            [(5.0, 0.0), (6.0, 0.0), (6.0, 1.0), (5.0, 1.0)],
            close=True,
            dxfattribs={"layer": "MUROS"},
        )
    doc.saveas(path)


def fx09_texts_out_of_bounds_m(path: Path) -> None:
    doc = _new_document(UNITS_METERS)
    msp = doc.modelspace()
    _rectangle(doc, 10.0, 10.0, layer="LIMITES")
    msp.add_text("Dentro", dxfattribs={"height": 0.25, "layer": "TEXTOS"}).set_placement(
        (2.0, 2.0)
    )
    msp.add_text("Fuera", dxfattribs={"height": 0.25, "layer": "TEXTOS"}).set_placement(
        (20.0, 5.0)
    )
    msp.add_mtext(
        "Texto interior",
        dxfattribs={"char_height": 0.25, "layer": "TEXTOS", "insert": (3.0, 3.0)},
    )
    doc.saveas(path)


def fx10_overlapping_contours_m(path: Path) -> None:
    doc = _new_document(UNITS_METERS)
    _rectangle(doc, 4.0, 4.0, origin=(0.0, 0.0))
    _rectangle(doc, 4.0, 4.0, origin=(2.0, 0.0))
    doc.saveas(path)


FIXTURES = (
    ("fx01_rect_closed_m.dxf", fx01_rect_closed_m),
    ("fx02_open_polyline_m.dxf", fx02_open_polyline_m),
    ("fx03_arc_bulge_m.dxf", fx03_arc_bulge_m),
    ("fx04_self_intersecting_m.dxf", fx04_self_intersecting_m),
    ("fx05_nested_blocks_m.dxf", fx05_nested_blocks_m),
    ("fx06_rect_closed_mm.dxf", fx06_rect_closed_mm),
    ("fx07_open_and_closed_m.dxf", fx07_open_and_closed_m),
    ("fx08_duplicates_m.dxf", fx08_duplicates_m),
    ("fx09_texts_out_of_bounds_m.dxf", fx09_texts_out_of_bounds_m),
    ("fx10_overlapping_contours_m.dxf", fx10_overlapping_contours_m),
)


def generate_all(target_dir: Path = FIXTURES_DIR) -> list[Path]:
    target_dir.mkdir(parents=True, exist_ok=True)
    generated: list[Path] = []
    for name, builder in FIXTURES:
        path = target_dir / name
        builder(path)
        generated.append(path)
    return generated


if __name__ == "__main__":
    for fixture_path in generate_all():
        print(f"generado: {fixture_path.relative_to(ROOT)}")
