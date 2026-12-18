r"""Benchmark determinista de lectura DXF y geometria con contornos sinteticos.

Uso:
    .\.venv\Scripts\python.exe scripts\benchmark_dxf.py
    .\.venv\Scripts\python.exe scripts\benchmark_dxf.py --sizes 1000,10000,100000
    .\.venv\Scripts\python.exe scripts\benchmark_dxf.py --sizes 10000 --json

Genera DXFs temporales con rectangulos cerrados (nunca toca fixtures ni
``data/``), mide lectura con ``read_dxf_inventory`` y el calculo geometrico con
``analyze_contour``, e imprime tiempos, entidades y vertices por segundo.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import tempfile
import time
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import ezdxf  # noqa: E402

from packages.document_processing import read_dxf_inventory  # noqa: E402
from packages.geometry import analyze_contour  # noqa: E402

DEFAULT_SIZES = (1000, 10000)


@dataclass(frozen=True)
class BenchmarkResult:
    entities: int
    size_bytes: int
    read_ms: float
    geometry_ms: float
    total_ms: float
    contours: int
    vertices: int
    vertices_per_second: float
    contours_per_second: float
    valid_contours: int


def generate_synthetic_dxf(path: Path, entities: int) -> None:
    """Crea un DXF ASCII en metros con ``entities`` rectangulos cerrados."""
    if entities < 1:
        raise ValueError("entities debe ser >= 1")
    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = 6  # metros
    doc.layers.add("MUROS", color=7)
    msp = doc.modelspace()
    columns = math.ceil(math.sqrt(entities))
    for index in range(entities):
        col = index % columns
        row = index // columns
        x0 = col * 3.0
        y0 = row * 3.0
        msp.add_lwpolyline(
            [(x0, y0), (x0 + 2.0, y0), (x0 + 2.0, y0 + 2.0), (x0, y0 + 2.0)],
            close=True,
            dxfattribs={"layer": "MUROS"},
        )
    doc.saveas(path)


def run_benchmark(path: Path, entities: int) -> BenchmarkResult:
    """Mide lectura + geometria de un DXF sintetico ya generado."""
    started = time.perf_counter()
    data = read_dxf_inventory(path)
    read_seconds = time.perf_counter() - started

    started = time.perf_counter()
    valid = 0
    vertices = 0
    for polyline in data.polylines:
        metrics = analyze_contour(polyline.vertices, polyline.closed)
        vertices += metrics.vertex_count
        if metrics.valid:
            valid += 1
    geometry_seconds = time.perf_counter() - started

    total_seconds = read_seconds + geometry_seconds
    contours = len(data.polylines)
    return BenchmarkResult(
        entities=entities,
        size_bytes=path.stat().st_size,
        read_ms=round(read_seconds * 1000, 2),
        geometry_ms=round(geometry_seconds * 1000, 2),
        total_ms=round(total_seconds * 1000, 2),
        contours=contours,
        vertices=vertices,
        vertices_per_second=round(vertices / total_seconds) if total_seconds > 0 else 0,
        contours_per_second=round(contours / total_seconds) if total_seconds > 0 else 0,
        valid_contours=valid,
    )


def parse_sizes(raw: str) -> list[int]:
    sizes: list[int] = []
    for item in raw.split(","):
        value = item.strip()
        if not value:
            continue
        parsed = int(value)
        if parsed < 1:
            raise argparse.ArgumentTypeError("Los tamanos deben ser enteros positivos")
        sizes.append(parsed)
    if not sizes:
        raise argparse.ArgumentTypeError("Indique al menos un tamano")
    return sizes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Benchmark DXF y geometria de ARQ-AI")
    parser.add_argument(
        "--sizes",
        default=",".join(str(size) for size in DEFAULT_SIZES),
        help="Lista separada por comas de cantidades de entidades (por defecto 1000,10000)",
    )
    parser.add_argument("--json", action="store_true", help="Imprime el resultado como JSON")
    parser.add_argument(
        "--keep-dir",
        type=Path,
        default=None,
        help="Directorio donde conservar los DXF generados (por defecto temporal)",
    )
    args = parser.parse_args(argv)
    try:
        sizes = parse_sizes(args.sizes)
    except (ValueError, argparse.ArgumentTypeError) as exc:
        parser.error(str(exc))

    results: list[BenchmarkResult] = []
    if args.keep_dir is not None:
        args.keep_dir.mkdir(parents=True, exist_ok=True)
        for entities in sizes:
            path = args.keep_dir / f"bench_{entities}.dxf"
            generate_synthetic_dxf(path, entities)
            results.append(run_benchmark(path, entities))
    else:
        with tempfile.TemporaryDirectory(prefix="arqai-bench-") as tmp:
            for entities in sizes:
                path = Path(tmp) / f"bench_{entities}.dxf"
                generate_synthetic_dxf(path, entities)
                results.append(run_benchmark(path, entities))

    if args.json:
        print(json.dumps([asdict(result) for result in results], indent=2))
    else:
        print("entidades  bytes  lectura_ms  geometria_ms  total_ms  contornos  vertices  vert/s")
        for result in results:
            print(
                f"{result.entities:>9}  {result.size_bytes:>5}  {result.read_ms:>10}  "
                f"{result.geometry_ms:>12}  {result.total_ms:>8}  {result.contours:>9}  "
                f"{result.vertices:>8}  {result.vertices_per_second:>7}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
