"""Pruebas unitarias del motor geometrico determinista."""

import math

import pytest

from packages.geometry import (
    Vertex,
    analyze_contour,
    area_to_square_meters,
    canonical_polyline_signature,
    contours_overlap,
    length_to_meters,
    point_in_polygon_strict,
    unit_info,
)

RECT_5X4 = (
    Vertex(0.0, 0.0),
    Vertex(5.0, 0.0),
    Vertex(5.0, 4.0),
    Vertex(0.0, 4.0),
)


def test_units_are_explicit_and_never_assumed() -> None:
    meters = unit_info(6)
    millimeters = unit_info(4)
    unitless = unit_info(0)

    assert meters.name == "m"
    assert area_to_square_meters(20.0, meters) == pytest.approx(20.0)
    assert length_to_meters(18.0, meters) == pytest.approx(18.0)

    assert millimeters.name == "mm"
    assert area_to_square_meters(20_000_000.0, millimeters) == pytest.approx(20.0)
    assert length_to_meters(18_000.0, millimeters) == pytest.approx(18.0)

    assert unitless.name == "unitless"
    assert unitless.to_meters is None
    assert area_to_square_meters(20.0, unitless) is None
    assert length_to_meters(18.0, unitless) is None


def test_closed_rectangle_area_and_perimeter() -> None:
    metrics = analyze_contour(RECT_5X4, closed=True)

    assert metrics.valid is True
    assert metrics.status == "valid"
    assert metrics.area == pytest.approx(20.0)
    assert metrics.area_signed == pytest.approx(20.0)
    assert metrics.perimeter == pytest.approx(18.0)
    assert metrics.length == pytest.approx(18.0)
    assert metrics.has_bulges is False
    assert metrics.issues == []


def test_clockwise_rectangle_reports_absolute_area() -> None:
    clockwise = tuple(reversed(RECT_5X4))
    metrics = analyze_contour(clockwise, closed=True)

    assert metrics.valid is True
    assert metrics.area == pytest.approx(20.0)
    assert metrics.area_signed == pytest.approx(-20.0)


def test_open_polyline_is_not_an_area() -> None:
    vertices = (
        Vertex(0.0, 0.0),
        Vertex(3.0, 0.0),
        Vertex(3.0, 2.0),
        Vertex(0.0, 2.0),
    )
    metrics = analyze_contour(vertices, closed=False)

    assert metrics.valid is False
    assert metrics.status == "open"
    assert metrics.area is None
    assert metrics.perimeter is None
    assert metrics.length == pytest.approx(8.0)
    assert "open_polyline" in metrics.issues


def test_arc_bulge_area_and_perimeter() -> None:
    vertices = (
        Vertex(0.0, 0.0, 1.0),
        Vertex(4.0, 0.0),
        Vertex(4.0, 4.0),
        Vertex(0.0, 4.0),
    )
    metrics = analyze_contour(vertices, closed=True)

    assert metrics.valid is True
    assert metrics.has_bulges is True
    assert metrics.area == pytest.approx(16.0 + 2.0 * math.pi)
    assert metrics.perimeter == pytest.approx(12.0 + 2.0 * math.pi)


def test_negative_bulge_subtracts_segment_area() -> None:
    vertices = (
        Vertex(0.0, 0.0, -1.0),
        Vertex(4.0, 0.0),
        Vertex(4.0, 4.0),
        Vertex(0.0, 4.0),
    )
    metrics = analyze_contour(vertices, closed=True)

    assert metrics.valid is True
    assert metrics.area == pytest.approx(16.0 - 2.0 * math.pi)


def test_self_intersecting_contour_is_invalid() -> None:
    bowtie = (
        Vertex(0.0, 0.0),
        Vertex(4.0, 4.0),
        Vertex(4.0, 0.0),
        Vertex(0.0, 4.0),
    )
    metrics = analyze_contour(bowtie, closed=True)

    assert metrics.valid is False
    assert metrics.status == "invalid"
    assert metrics.self_intersecting is True
    assert metrics.area is None
    assert metrics.perimeter is None
    assert "self_intersection" in metrics.issues


def test_degenerate_and_zero_area_contours_are_invalid() -> None:
    degenerate = (
        Vertex(0.0, 0.0),
        Vertex(0.0, 0.0),
        Vertex(2.0, 0.0),
        Vertex(0.0, 2.0),
    )
    metrics = analyze_contour(degenerate, closed=True)
    assert metrics.valid is False
    assert "zero_length_segment" in metrics.issues

    collinear = (
        Vertex(0.0, 0.0),
        Vertex(1.0, 0.0),
        Vertex(2.0, 0.0),
    )
    zero_area = analyze_contour(collinear, closed=True)
    assert zero_area.valid is False
    assert "zero_area" in zero_area.issues


def test_closed_signature_ignores_start_vertex_and_direction() -> None:
    rotated = (RECT_5X4[2], RECT_5X4[3], RECT_5X4[0], RECT_5X4[1])
    reversed_vertices = tuple(reversed(RECT_5X4))

    base = canonical_polyline_signature(RECT_5X4, closed=True)
    assert canonical_polyline_signature(rotated, closed=True) == base
    assert canonical_polyline_signature(reversed_vertices, closed=True) == base


def test_arc_signature_reversal_flips_bulge_sign() -> None:
    vertices = (
        Vertex(0.0, 0.0, 1.0),
        Vertex(4.0, 0.0),
        Vertex(4.0, 4.0),
        Vertex(0.0, 4.0),
    )
    reversed_vertices = (
        Vertex(0.0, 0.0, 0.0),
        Vertex(0.0, 4.0, 0.0),
        Vertex(4.0, 4.0, 0.0),
        Vertex(4.0, 0.0, -1.0),
    )
    assert canonical_polyline_signature(vertices, True) == canonical_polyline_signature(
        reversed_vertices, True
    )


def test_contours_overlap_only_when_interiors_intersect() -> None:
    left = (
        Vertex(0.0, 0.0),
        Vertex(4.0, 0.0),
        Vertex(4.0, 4.0),
        Vertex(0.0, 4.0),
    )
    right_overlapping = (
        Vertex(2.0, 0.0),
        Vertex(6.0, 0.0),
        Vertex(6.0, 4.0),
        Vertex(2.0, 4.0),
    )
    right_adjacent = (
        Vertex(4.0, 0.0),
        Vertex(8.0, 0.0),
        Vertex(8.0, 4.0),
        Vertex(4.0, 4.0),
    )
    contained = (
        Vertex(1.0, 1.0),
        Vertex(2.0, 1.0),
        Vertex(2.0, 2.0),
        Vertex(1.0, 2.0),
    )

    assert contours_overlap(left, right_overlapping) is True
    assert contours_overlap(left, right_adjacent) is False
    assert contours_overlap(left, contained) is True


def test_point_in_polygon_is_strict() -> None:
    square = [(0.0, 0.0), (4.0, 0.0), (4.0, 4.0), (0.0, 4.0)]
    assert point_in_polygon_strict((2.0, 2.0), square) is True
    assert point_in_polygon_strict((4.0, 2.0), square) is False
    assert point_in_polygon_strict((5.0, 2.0), square) is False


def test_self_intersection_check_is_skipped_above_edge_limit() -> None:
    metrics = analyze_contour(RECT_5X4, True, max_self_intersection_edges=2)

    assert metrics.valid is True
    assert metrics.self_intersecting is False
    assert metrics.area == pytest.approx(20.0)
    assert "self_intersection_check_skipped" in metrics.issues
    assert "self_intersection" not in metrics.issues


def test_self_intersection_is_detected_without_limit() -> None:
    bowtie = (
        Vertex(0.0, 0.0),
        Vertex(4.0, 4.0),
        Vertex(4.0, 0.0),
        Vertex(0.0, 4.0),
    )
    metrics = analyze_contour(bowtie, True)

    assert metrics.valid is False
    assert metrics.self_intersecting is True
    assert "self_intersection" in metrics.issues
