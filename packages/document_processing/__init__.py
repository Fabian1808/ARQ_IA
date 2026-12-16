"""Procesamiento de documentos tecnicos (DXF, y en fases posteriores PDF/Office)."""

from packages.document_processing.dxf_reader import (
    BlockDefinitionRecord,
    BlockInsertRecord,
    DimensionRecord,
    DuplicateGroup,
    DxfDocumentData,
    LayerRecord,
    RawPolyline,
    TextRecord,
    read_dxf_inventory,
)

__all__ = [
    "BlockDefinitionRecord",
    "BlockInsertRecord",
    "DimensionRecord",
    "DuplicateGroup",
    "DxfDocumentData",
    "LayerRecord",
    "RawPolyline",
    "TextRecord",
    "read_dxf_inventory",
]
