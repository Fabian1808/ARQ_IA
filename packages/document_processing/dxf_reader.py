"""Lectura e inventario de archivos DXF con ezdxf (Nivel A, sin AutoCAD).

Este modulo solo lee; nunca modifica el archivo de entrada. Extrae:
unidades, capas, conteo de entidades, textos, bloques (incluidos anidados),
cotas, polilineas y posibles entidades duplicadas.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import ezdxf

from packages.geometry.polyline import Vertex, canonical_polyline_signature

_EXCLUDED_FROM_BOUNDS = {
    "TEXT",
    "MTEXT",
    "DIMENSION",
    "LEADER",
    "MLEADER",
    "ATTRIB",
    "ATTDEF",
    "POINT",
}


@dataclass(frozen=True)
class RawPolyline:
    handle: str
    entity_type: str
    layer: str
    closed: bool
    vertices: tuple[Vertex, ...]


@dataclass(frozen=True)
class LayerRecord:
    name: str
    color: int | None
    linetype: str | None
    entity_count: int
    defined_in_table: bool = True


@dataclass(frozen=True)
class TextRecord:
    handle: str
    entity_type: str
    layer: str
    text: str
    x: float
    y: float
    out_of_bounds: bool


@dataclass(frozen=True)
class BlockDefinitionRecord:
    name: str
    entity_count: int
    nested_blocks: tuple[str, ...]


@dataclass(frozen=True)
class BlockInsertRecord:
    handle: str
    name: str
    layer: str
    x: float
    y: float
    container: str


@dataclass(frozen=True)
class DimensionRecord:
    handle: str
    layer: str
    dimtype: int
    text: str
    measurement: float | None


@dataclass(frozen=True)
class DuplicateGroup:
    entity_type: str
    handles: tuple[str, ...]
    layers: tuple[str, ...]


@dataclass(frozen=True)
class DxfDocumentData:
    dxf_version: str
    units_code: int
    layers: tuple[LayerRecord, ...]
    entity_counts: dict[str, int]
    polylines: tuple[RawPolyline, ...]
    texts: tuple[TextRecord, ...]
    blocks: tuple[BlockDefinitionRecord, ...]
    block_inserts: tuple[BlockInsertRecord, ...]
    dimensions: tuple[DimensionRecord, ...]
    duplicate_groups: tuple[DuplicateGroup, ...]
    bounds: tuple[float, float, float, float] | None
    entities_total: int


def _handle_of(entity: Any) -> str:
    return str(entity.dxf.get("handle", "") or "")


def _layer_of(entity: Any) -> str:
    return str(entity.dxf.get("layer", "0") or "0")


def _extract_polylines(msp: Any) -> tuple[RawPolyline, ...]:
    result: list[RawPolyline] = []
    for entity in msp.query("LWPOLYLINE POLYLINE"):
        entity_type = entity.dxftype()
        vertices: list[Vertex] = []
        if entity_type == "LWPOLYLINE":
            for x, y, bulge in entity.get_points("xyb"):
                vertices.append(Vertex(float(x), float(y), float(bulge)))
            closed = bool(entity.closed)
        else:
            # POLYLINE 2D/3D: los vertices contienen ubicacion y bulge (2D).
            for vertex in entity.vertices:
                location = vertex.dxf.location
                bulge = 0.0
                if entity.is_2d_polyline:
                    bulge = float(vertex.dxf.get("bulge", 0.0) or 0.0)
                vertices.append(Vertex(float(location.x), float(location.y), bulge))
            closed = bool(entity.is_closed)
        result.append(
            RawPolyline(
                handle=_handle_of(entity),
                entity_type=entity_type,
                layer=_layer_of(entity),
                closed=closed,
                vertices=tuple(vertices),
            )
        )
    return tuple(result)


def _geometric_extents(msp: Any) -> Any:
    from ezdxf import bbox

    geometric = [entity for entity in msp if entity.dxftype() not in _EXCLUDED_FROM_BOUNDS]
    if not geometric:
        return None
    try:
        extents = bbox.extents(geometric)
    except Exception:
        return None
    if not getattr(extents, "has_data", False):
        return None
    return extents


def _is_out_of_bounds(
    x: float, y: float, bounds: tuple[float, float, float, float] | None, tolerance: float
) -> bool:
    if bounds is None:
        return False
    min_x, min_y, max_x, max_y = bounds
    return (
        x < min_x - tolerance
        or x > max_x + tolerance
        or y < min_y - tolerance
        or y > max_y + tolerance
    )


def _extract_texts(
    msp: Any, bounds: tuple[float, float, float, float] | None
) -> tuple[TextRecord, ...]:
    texts: list[TextRecord] = []
    for entity in msp.query("TEXT MTEXT"):
        entity_type = entity.dxftype()
        try:
            insert = entity.dxf.insert
            x, y = float(insert.x), float(insert.y)
        except Exception:
            x, y = 0.0, 0.0
        if entity_type == "MTEXT":
            text = entity.plain_text()
        else:
            text = str(entity.dxf.get("text", "") or "")
        texts.append(
            TextRecord(
                handle=_handle_of(entity),
                entity_type=entity_type,
                layer=_layer_of(entity),
                text=text,
                x=x,
                y=y,
                out_of_bounds=_is_out_of_bounds(x, y, bounds, 1e-6),
            )
        )
    return tuple(texts)


def _extract_blocks(
    doc: Any, msp: Any
) -> tuple[tuple[BlockDefinitionRecord, ...], tuple[BlockInsertRecord, ...]]:
    definitions: list[BlockDefinitionRecord] = []
    inserts: list[BlockInsertRecord] = []

    for block in doc.blocks:
        if block.is_any_layout:
            continue
        nested: set[str] = set()
        entities = list(block)
        for entity in entities:
            if entity.dxftype() == "INSERT":
                nested.add(str(entity.dxf.get("name", "")))
                insert_point = entity.dxf.insert
                inserts.append(
                    BlockInsertRecord(
                        handle=_handle_of(entity),
                        name=str(entity.dxf.get("name", "")),
                        layer=_layer_of(entity),
                        x=float(insert_point.x),
                        y=float(insert_point.y),
                        container=block.name,
                    )
                )
        definitions.append(
            BlockDefinitionRecord(
                name=block.name,
                entity_count=len(entities),
                nested_blocks=tuple(sorted(nested)),
            )
        )

    for entity in msp.query("INSERT"):
        insert_point = entity.dxf.insert
        inserts.append(
            BlockInsertRecord(
                handle=_handle_of(entity),
                name=str(entity.dxf.get("name", "")),
                layer=_layer_of(entity),
                x=float(insert_point.x),
                y=float(insert_point.y),
                container="modelspace",
            )
        )
    return tuple(definitions), tuple(inserts)


def _extract_dimensions(msp: Any) -> tuple[DimensionRecord, ...]:
    dimensions: list[DimensionRecord] = []
    for entity in msp.query("DIMENSION"):
        measurement: float | None
        try:
            measurement = float(entity.get_measurement())
        except Exception:
            measurement = None
        dimensions.append(
            DimensionRecord(
                handle=_handle_of(entity),
                layer=_layer_of(entity),
                dimtype=int(entity.dxf.get("dimtype", 0) or 0),
                text=str(entity.dxf.get("text", "") or ""),
                measurement=measurement,
            )
        )
    return tuple(dimensions)


def _entity_duplicate_key(entity: Any) -> tuple[Any, ...] | None:
    entity_type = entity.dxftype()
    decimals = 6

    def r(value: float) -> float:
        rounded = round(float(value), decimals)
        return 0.0 if rounded == 0 else rounded

    if entity_type == "LINE":
        start = entity.dxf.start
        end = entity.dxf.end
        p1 = (r(start.x), r(start.y), r(start.z))
        p2 = (r(end.x), r(end.y), r(end.z))
        return ("LINE",) + tuple(sorted((p1, p2)))
    if entity_type == "CIRCLE":
        center = entity.dxf.center
        return ("CIRCLE", r(center.x), r(center.y), r(center.z), r(entity.dxf.radius))
    if entity_type in {"LWPOLYLINE", "POLYLINE"}:
        if entity_type == "LWPOLYLINE":
            vertices = [
                Vertex(float(x), float(y), float(bulge)) for x, y, bulge in entity.get_points("xyb")
            ]
            closed = bool(entity.closed)
        else:
            vertices = []
            for vertex in entity.vertices:
                location = vertex.dxf.location
                bulge = (
                    float(vertex.dxf.get("bulge", 0.0) or 0.0) if entity.is_2d_polyline else 0.0
                )
                vertices.append(Vertex(float(location.x), float(location.y), bulge))
            closed = bool(entity.is_closed)
        if not closed and vertices:
            last = vertices[-1]
            vertices[-1] = Vertex(last.x, last.y, 0.0)
        signature = canonical_polyline_signature(vertices, closed, decimals=decimals)
        return ("POLYLINE", closed, signature)
    return None


def _find_duplicates(msp: Any) -> tuple[DuplicateGroup, ...]:
    grouped: dict[tuple[Any, ...], list[Any]] = defaultdict(list)
    for entity in msp:
        key = _entity_duplicate_key(entity)
        if key is not None:
            grouped[key].append(entity)

    groups: list[DuplicateGroup] = []
    for entities in grouped.values():
        if len(entities) < 2:
            continue
        entity_type = entities[0].dxftype()
        if entity_type == "POLYLINE":
            entity_type = "LWPOLYLINE" if entities[0].dxftype() == "LWPOLYLINE" else "POLYLINE"
        groups.append(
            DuplicateGroup(
                entity_type=entity_type,
                handles=tuple(sorted(_handle_of(e) for e in entities)),
                layers=tuple(_layer_of(e) for e in entities),
            )
        )
    groups.sort(key=lambda group: (group.entity_type, group.handles))
    return tuple(groups)


def read_dxf_inventory(path: Path | str) -> DxfDocumentData:
    """Lee un DXF y devuelve su inventario estructurado (solo lectura)."""
    file_path = Path(path)
    doc = ezdxf.readfile(file_path)
    msp = doc.modelspace()

    raw_units = doc.header.get("$INSUNITS", 0)
    try:
        units_code = int(raw_units)
    except (TypeError, ValueError):
        units_code = 0

    entities = list(msp)
    entity_counts = dict(sorted(Counter(entity.dxftype() for entity in entities).items()))

    layer_counts = Counter(_layer_of(entity) for entity in entities)
    table_layers = {str(layer.dxf.name): layer for layer in doc.layers}
    layers: list[LayerRecord] = []
    for name in sorted(set(table_layers) | set(layer_counts)):
        layer = table_layers.get(name)
        if layer is None:
            layers.append(
                LayerRecord(
                    name=name,
                    color=None,
                    linetype=None,
                    entity_count=layer_counts.get(name, 0),
                    defined_in_table=False,
                )
            )
            continue
        try:
            color: int | None = int(layer.color)
        except Exception:
            color = None
        linetype: str | None = str(layer.dxf.get("linetype", "")) or None
        layers.append(
            LayerRecord(
                name=name,
                color=color,
                linetype=linetype,
                entity_count=layer_counts.get(name, 0),
            )
        )

    extents = _geometric_extents(msp)
    bounds = (
        (
            float(extents.extmin.x),
            float(extents.extmin.y),
            float(extents.extmax.x),
            float(extents.extmax.y),
        )
        if extents is not None
        else None
    )

    polylines = _extract_polylines(msp)
    texts = _extract_texts(msp, bounds)
    blocks, block_inserts = _extract_blocks(doc, msp)
    dimensions = _extract_dimensions(msp)
    duplicates = _find_duplicates(msp)

    return DxfDocumentData(
        dxf_version=str(doc.dxfversion),
        units_code=units_code,
        layers=tuple(layers),
        entity_counts=entity_counts,
        polylines=polylines,
        texts=texts,
        blocks=blocks,
        block_inserts=block_inserts,
        dimensions=dimensions,
        duplicate_groups=duplicates,
        bounds=bounds,
        entities_total=len(entities),
    )
