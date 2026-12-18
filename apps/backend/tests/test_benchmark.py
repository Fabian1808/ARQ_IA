"""Pruebas del benchmark sintetico de DXF y geometria (P2-13)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from scripts import benchmark_dxf


def test_generate_and_benchmark_synthetic_dxf(tmp_path: Path) -> None:
    path = tmp_path / "bench_50.dxf"
    benchmark_dxf.generate_synthetic_dxf(path, 50)
    assert path.is_file()
    assert path.stat().st_size > 0

    result = benchmark_dxf.run_benchmark(path, 50)
    assert result.entities == 50
    assert result.contours == 50
    assert result.valid_contours == 50
    assert result.vertices == 200
    assert result.read_ms >= 0
    assert result.geometry_ms >= 0
    assert result.total_ms >= 0
    assert result.contours_per_second > 0


def test_benchmark_cli_emits_json_and_validates_sizes(
    tmp_path: Path, capsys: object
) -> None:
    exit_code = benchmark_dxf.main(
        ["--sizes", "10", "--json", "--keep-dir", str(tmp_path)]
    )
    assert exit_code == 0
    payload = json.loads(capsys.readouterr().out)  # type: ignore[attr-defined]
    assert len(payload) == 1
    assert payload[0]["entities"] == 10
    assert payload[0]["contours"] == 10
    assert payload[0]["valid_contours"] == 10
    assert (tmp_path / "bench_10.dxf").is_file()

    assert benchmark_dxf.parse_sizes("100, 200") == [100, 200]
    try:
        benchmark_dxf.parse_sizes("0")
    except argparse.ArgumentTypeError:
        pass
    else:  # pragma: no cover - la validacion debe fallar
        raise AssertionError("parse_sizes debio rechazar un tamano no positivo")
