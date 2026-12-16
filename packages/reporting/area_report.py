"""Reporte de areas y perimetros en CSV y Excel.

Los reportes incluyen siempre: archivo fuente, hash SHA-256, unidades,
tolerancia, metodo, advertencias y la nota de alcance (area geometrica, no
area util arquitectonica). El redondeo de presentacion es a 4 decimales;
los calculos se realizan en doble precision.
"""

import csv
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter

DISCLAIMER = (
    "El area reportada es area geometrica calculada a partir de las entidades DXF. "
    "No es area util arquitectonica, no identifica habitaciones por si sola y no "
    "constituye una certificacion de cumplimiento normativo. Requiere revision profesional."
)

ROUND_DIGITS = 4

AREA_TABLE_HEADERS: tuple[str, ...] = (
    "handle",
    "tipo",
    "capa",
    "estado",
    "cerrada",
    "vertices",
    "bulges",
    "area_unidades",
    "unidad_area",
    "area_m2",
    "longitud_unidades",
    "perimetro_unidades",
    "unidad_longitud",
    "perimetro_m",
    "autointerseccion",
    "advertencias",
)


def _fmt(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "si" if value else "no"
    if isinstance(value, float):
        rounded = round(value, ROUND_DIGITS)
        return f"{rounded}"
    return str(value)


def _fmt_number(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return round(float(value), ROUND_DIGITS)
    return value


def _unit_labels(analysis: dict[str, Any]) -> tuple[str, str]:
    source = analysis.get("source", {})
    units = str(source.get("units", "unitless") or "unitless")
    if units in {"unitless", ""} or not source.get("units_known", False):
        return "unidades^2", "unidades"
    return f"{units}^2", units


def _row_from_result(result: dict[str, Any], area_unit: str, length_unit: str) -> list[Any]:
    issues = result.get("issues") or []
    return [
        result.get("handle", ""),
        result.get("entity_type", ""),
        result.get("layer", ""),
        result.get("status", ""),
        result.get("closed", False),
        result.get("vertex_count", 0),
        result.get("has_bulges", False),
        _fmt_number(result.get("area")),
        area_unit,
        _fmt_number(result.get("area_m2")),
        _fmt_number(result.get("length")),
        _fmt_number(result.get("perimeter")),
        length_unit,
        _fmt_number(result.get("perimeter_m")),
        "si" if result.get("self_intersecting") else "no",
        "; ".join(str(issue) for issue in issues),
    ]


def _warnings(analysis: dict[str, Any]) -> list[dict[str, Any]]:
    return list(analysis.get("warnings") or [])


def _write_csv_metadata(writer: Any, analysis: dict[str, Any]) -> None:
    source = analysis.get("source", {})
    summary = analysis.get("summary", {})
    rows = [
        ("Reporte de areas ARQ-AI", ""),
        ("Archivo", source.get("filename", "")),
        ("Archivo ID", source.get("file_id", "")),
        ("SHA-256", source.get("file_hash", "")),
        ("Version DXF", source.get("dxf_version", "")),
        ("Unidades del dibujo", f"{source.get('units', '')} ({source.get('units_label', '')})"),
        ("Tolerancia", source.get("tolerance", "")),
        ("Estado de la tarea", analysis.get("status", "")),
        (
            "Resumen",
            f"detectadas={summary.get('detected', 0)}; validas={summary.get('valid', 0)}; "
            f"abiertas={summary.get('open', 0)}; invalidas={summary.get('invalid', 0)}; "
            f"advertencias={summary.get('warnings', 0)}",
        ),
        (
            "Metodo",
            "Geometria determinista con soporte de arcos (bulge); shoelace + segmento circular.",
        ),
        ("Nota", DISCLAIMER),
    ]
    for key, value in rows:
        writer.writerow([f"# {key}: {value}"])


def export_area_csv(path: Path, analysis: dict[str, Any]) -> None:
    """Escribe el reporte CSV con metadatos y advertencias incluidas."""
    path.parent.mkdir(parents=True, exist_ok=True)
    area_unit, length_unit = _unit_labels(analysis)
    results = list(analysis.get("results") or [])

    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        _write_csv_metadata(writer, analysis)
        writer.writerow(AREA_TABLE_HEADERS)
        for result in results:
            writer.writerow(_row_from_result(result, area_unit, length_unit))

        warnings = _warnings(analysis)
        if warnings:
            writer.writerow([])
            writer.writerow(["# Advertencias"])
            for warning in warnings:
                writer.writerow(
                    [
                        f"# [{warning.get('code', '')}] {warning.get('message', '')} "
                        f"(handle={warning.get('entity_handle') or '-'}, "
                        f"capa={warning.get('layer') or '-'})"
                    ]
                )


def _autosize(worksheet: Any) -> None:
    for column_cells in worksheet.columns:
        max_length = 0
        letter = get_column_letter(column_cells[0].column)
        for cell in column_cells:
            value = "" if cell.value is None else str(cell.value)
            max_length = max(max_length, len(value))
        worksheet.column_dimensions[letter].width = min(max(12, max_length + 2), 80)


def _write_table(
    worksheet: Any, headers: tuple[str, ...] | list[str], rows: list[list[Any]]
) -> None:
    worksheet.append(list(headers))
    for cell in worksheet[1]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(vertical="center")
    for row in rows:
        worksheet.append(
            [_fmt_number(value) if not isinstance(value, str) else value for value in row]
        )
    worksheet.freeze_panes = "A2"
    _autosize(worksheet)


def export_area_xlsx(path: Path, analysis: dict[str, Any]) -> None:
    """Escribe un libro Excel con resumen, areas, capas, bloques, textos y advertencias."""
    path.parent.mkdir(parents=True, exist_ok=True)
    area_unit, length_unit = _unit_labels(analysis)
    source = analysis.get("source", {})
    summary = analysis.get("summary", {})
    inventory = analysis.get("inventory", {})
    results = list(analysis.get("results") or [])
    warnings = _warnings(analysis)

    workbook = Workbook()

    summary_sheet = workbook.active
    summary_sheet.title = "Resumen"
    summary_rows: list[tuple[str, Any]] = [
        ("Reporte", "Areas y perimetros ARQ-AI"),
        ("Generado (UTC)", analysis.get("completed_at") or datetime.now(UTC).isoformat()),
        ("Archivo", source.get("filename", "")),
        ("Archivo ID", source.get("file_id", "")),
        ("SHA-256", source.get("file_hash", "")),
        ("Version DXF", source.get("dxf_version", "")),
        ("Unidades", f"{source.get('units', '')} ({source.get('units_label', '')})"),
        ("Unidades conocidas", "si" if source.get("units_known") else "no"),
        ("Tolerancia (unidades del dibujo)", source.get("tolerance", "")),
        ("Estado", analysis.get("status", "")),
        ("Polilineas detectadas", summary.get("detected", 0)),
        ("Contornos cerrados validos", summary.get("valid", 0)),
        ("Polilineas abiertas", summary.get("open", 0)),
        ("Contornos invalidos", summary.get("invalid", 0)),
        ("Advertencias", summary.get("warnings", 0)),
        ("Entidades en modelo", summary.get("entities_total", 0)),
        ("Capas", summary.get("layers", 0)),
        ("Textos", summary.get("texts", 0)),
        ("Definiciones de bloque", summary.get("blocks_definitions", 0)),
        ("Inserciones de bloque (total)", summary.get("block_inserts", 0)),
        ("Metodo", "Geometria determinista con soporte de arcos (bulge)."),
        ("Nota", DISCLAIMER),
    ]
    for key, value in summary_rows:
        summary_sheet.append([key, value])
    for cell in summary_sheet["A"]:
        cell.font = Font(bold=True)
    summary_sheet.column_dimensions["A"].width = 36
    summary_sheet.column_dimensions["B"].width = 110
    for row in summary_sheet.iter_rows(
        min_row=1, max_row=summary_sheet.max_row, min_col=2, max_col=2
    ):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")

    areas_sheet = workbook.create_sheet("Areas")
    rows = [_row_from_result(result, area_unit, length_unit) for result in results]
    _write_table(areas_sheet, AREA_TABLE_HEADERS, rows)

    layers_sheet = workbook.create_sheet("Capas")
    layer_rows = [
        [
            layer.get("name", ""),
            layer.get("color", ""),
            layer.get("linetype", ""),
            layer.get("entity_count", 0),
            "si" if layer.get("defined_in_table", True) else "no",
        ]
        for layer in inventory.get("layers", [])
    ]
    _write_table(
        layers_sheet,
        ("capa", "color", "linetype", "entidades", "definida en tabla LAYER"),
        layer_rows,
    )

    blocks_sheet = workbook.create_sheet("Bloques")
    blocks = inventory.get("blocks", {}) or {}
    block_rows = [
        [
            definition.get("name", ""),
            definition.get("entity_count", 0),
            ", ".join(definition.get("nested_blocks", [])),
        ]
        for definition in blocks.get("definitions", [])
    ]
    _write_table(blocks_sheet, ("bloque", "entidades", "bloques_anidados"), block_rows)
    start_row = blocks_sheet.max_row + 2
    blocks_sheet.cell(row=start_row, column=1, value="Inserciones").font = Font(bold=True)
    insert_rows = [
        [
            insert.get("handle", ""),
            insert.get("name", ""),
            insert.get("layer", ""),
            insert.get("x", ""),
            insert.get("y", ""),
            insert.get("container", ""),
        ]
        for insert in blocks.get("inserts", [])
    ]
    for offset, row in enumerate(insert_rows, start=1):
        for column, value in enumerate(row, start=1):
            blocks_sheet.cell(row=start_row + offset, column=column, value=value)

    texts_sheet = workbook.create_sheet("Textos")
    text_rows = [
        [
            text.get("handle", ""),
            text.get("entity_type", ""),
            text.get("layer", ""),
            text.get("text", ""),
            text.get("x", ""),
            text.get("y", ""),
            "si" if text.get("out_of_bounds") else "no",
        ]
        for text in inventory.get("texts", [])
    ]
    _write_table(
        texts_sheet,
        ("handle", "tipo", "capa", "texto", "x", "y", "fuera_de_limites"),
        text_rows,
    )

    inventory_sheet = workbook.create_sheet("Inventario")
    entity_rows = [
        [name, count] for name, count in (inventory.get("entity_counts", {}) or {}).items()
    ]
    _write_table(inventory_sheet, ("tipo_entidad", "cantidad"), entity_rows)

    warnings_sheet = workbook.create_sheet("Advertencias")
    warning_rows = [
        [
            warning.get("code", ""),
            warning.get("severity", ""),
            warning.get("message", ""),
            warning.get("entity_handle", ""),
            warning.get("layer", ""),
        ]
        for warning in warnings
    ]
    _write_table(warnings_sheet, ("codigo", "severidad", "mensaje", "handle", "capa"), warning_rows)

    workbook.save(path)
