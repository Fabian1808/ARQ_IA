"""Motor geometrico determinista de ARQ-AI."""

from packages.geometry.polyline import (
    TOLERANCE,
    ArcInfo,
    ContourMetrics,
    Vertex,
    analyze_contour,
    arc_info,
    canonical_polyline_signature,
    contours_overlap,
    linearize_polyline,
    point_in_polygon_strict,
    polyline_self_intersects,
    signed_polygon_area,
)
from packages.geometry.units import (
    UNITLESS,
    UnitInfo,
    area_to_square_meters,
    length_to_meters,
    unit_info,
)

__all__ = [
    "TOLERANCE",
    "UNITLESS",
    "ArcInfo",
    "ContourMetrics",
    "UnitInfo",
    "Vertex",
    "analyze_contour",
    "arc_info",
    "area_to_square_meters",
    "canonical_polyline_signature",
    "contours_overlap",
    "length_to_meters",
    "linearize_polyline",
    "point_in_polygon_strict",
    "polyline_self_intersects",
    "signed_polygon_area",
    "unit_info",
]
