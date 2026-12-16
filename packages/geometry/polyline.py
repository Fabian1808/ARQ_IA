"""Geometria determinista de polilineas 2D con soporte de arcos (bulges).

Convenciones:
- Un vertice ``Vertex(x, y, bulge)`` describe el segmento que parte de el
  hacia el siguiente vertice. ``bulge = tan(theta / 4)`` donde ``theta`` es
  el angulo incluido del arco (positivo = sentido antihorario).
- ``signed_polygon_area`` usa la formula del cordon (shoelace): positiva para
  poligonos en sentido antihorario.
- El area exacta con arcos se obtiene sumando a la del poligono de cuerdas
  el area del segmento circular de cada bulge:
  ``delta = 0.5 * R^2 * (theta - sin(theta))`` con ``theta`` con signo.
- Tolerancia numerica por defecto: ``1e-6`` en unidades del dibujo.
- Las intersecciones con arcos se evaluan linealizando cada arco con paso
  angular maximo de 5 grados; se documenta como aproximacion controlada.
"""

import math
from dataclasses import dataclass, field

TOLERANCE = 1e-6
_BULGE_EPS = 1e-12
_ARC_MAX_STEP_RADIANS = math.radians(5.0)
# Limite de aristas linealizadas para el chequeo O(n^2) de autointerseccion.
# Por encima de este umbral el chequeo se omite (issue
# ``self_intersection_check_skipped``) para no bloquear el analisis.
DEFAULT_MAX_SELF_INTERSECTION_EDGES = 2000


@dataclass(frozen=True)
class Vertex:
    x: float
    y: float
    bulge: float = 0.0


@dataclass(frozen=True)
class ArcInfo:
    center_x: float
    center_y: float
    radius: float
    start_angle: float
    sweep: float

    @property
    def arc_length(self) -> float:
        return self.radius * abs(self.sweep)

    @property
    def segment_area(self) -> float:
        """Area con signo comprendida entre el arco y su cuerda."""
        return 0.5 * (self.radius**2) * (self.sweep - math.sin(self.sweep))


@dataclass
class ContourMetrics:
    closed: bool
    valid: bool
    status: str  # "valid" | "open" | "invalid"
    vertex_count: int
    has_bulges: bool
    area: float | None = None
    area_signed: float | None = None
    perimeter: float | None = None
    length: float = 0.0
    self_intersecting: bool = False
    issues: list[str] = field(default_factory=list)


def arc_info(p1: Vertex, p2: Vertex, bulge: float) -> ArcInfo | None:
    """Calcula centro, radio, angulo inicial y barrido de un segmento con bulge."""
    if abs(bulge) <= _BULGE_EPS:
        return None

    dx = p2.x - p1.x
    dy = p2.y - p1.y
    chord = math.hypot(dx, dy)
    if chord <= 0.0:
        return None

    b = bulge
    theta = 4.0 * math.atan(b)
    radius = chord * (1.0 + b * b) / (4.0 * abs(b))
    # Desplazamiento del centro respecto al punto medio, sobre la normal izquierda.
    h = chord * (1.0 - b * b) / (4.0 * b)
    nx = -dy / chord
    ny = dx / chord
    cx = (p1.x + p2.x) / 2.0 + nx * h
    cy = (p1.y + p2.y) / 2.0 + ny * h
    start_angle = math.atan2(p1.y - cy, p1.x - cx)
    return ArcInfo(
        center_x=cx,
        center_y=cy,
        radius=radius,
        start_angle=start_angle,
        sweep=theta,
    )


def _linearize_segment(
    p1: Vertex,
    p2: Vertex,
    max_step: float = _ARC_MAX_STEP_RADIANS,
) -> list[tuple[float, float]]:
    """Devuelve puntos desde despues de ``p1`` hasta ``p2`` (incluido p2)."""
    info = arc_info(p1, p2, p1.bulge)
    if info is None:
        return [(p2.x, p2.y)]
    steps = max(2, int(math.ceil(abs(info.sweep) / max_step)))
    points: list[tuple[float, float]] = []
    for k in range(1, steps + 1):
        angle = info.start_angle + info.sweep * (k / steps)
        points.append(
            (
                info.center_x + info.radius * math.cos(angle),
                info.center_y + info.radius * math.sin(angle),
            )
        )
    return points


def linearize_polyline(
    vertices: list[Vertex] | tuple[Vertex, ...],
    closed: bool,
    max_step: float = _ARC_MAX_STEP_RADIANS,
) -> list[tuple[float, float]]:
    """Aproxima la polilinea (arcos incluidos) por una lista de puntos."""
    n = len(vertices)
    if n == 0:
        return []
    points: list[tuple[float, float]] = [(vertices[0].x, vertices[0].y)]
    segment_count = n if closed else n - 1
    for index in range(segment_count):
        current = vertices[index]
        nxt = vertices[(index + 1) % n]
        points.extend(_linearize_segment(current, nxt, max_step))
    if closed and len(points) > 1:
        # Elimina el punto final duplicado (cierre del poligono).
        if math.hypot(points[-1][0] - points[0][0], points[-1][1] - points[0][1]) <= 1e-9:
            points.pop()
    return points


def signed_polygon_area(points: list[tuple[float, float]]) -> float:
    """Area con signo por la formula del cordon (shoelace)."""
    n = len(points)
    if n < 3:
        return 0.0
    total = 0.0
    for index in range(n):
        x1, y1 = points[index]
        x2, y2 = points[(index + 1) % n]
        total += x1 * y2 - x2 * y1
    return 0.5 * total


def _orientation(
    a: tuple[float, float], b: tuple[float, float], c: tuple[float, float]
) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _on_segment(
    a: tuple[float, float],
    b: tuple[float, float],
    p: tuple[float, float],
    eps: float = 1e-9,
) -> bool:
    return (
        min(a[0], b[0]) - eps <= p[0] <= max(a[0], b[0]) + eps
        and min(a[1], b[1]) - eps <= p[1] <= max(a[1], b[1]) + eps
    )


def segments_intersect(
    p1: tuple[float, float],
    p2: tuple[float, float],
    p3: tuple[float, float],
    p4: tuple[float, float],
    eps: float = 1e-9,
) -> bool:
    """Interseccion cerrada entre dos segmentos (incluye toques y colineales)."""
    o1 = _orientation(p1, p2, p3)
    o2 = _orientation(p1, p2, p4)
    o3 = _orientation(p3, p4, p1)
    o4 = _orientation(p3, p4, p2)

    if ((o1 > eps and o2 < -eps) or (o1 < -eps and o2 > eps)) and (
        (o3 > eps and o4 < -eps) or (o3 < -eps and o4 > eps)
    ):
        return True

    if abs(o1) <= eps and _on_segment(p1, p2, p3, eps):
        return True
    if abs(o2) <= eps and _on_segment(p1, p2, p4, eps):
        return True
    if abs(o3) <= eps and _on_segment(p3, p4, p1, eps):
        return True
    if abs(o4) <= eps and _on_segment(p3, p4, p2, eps):
        return True
    return False


def _proper_crossing(
    p1: tuple[float, float],
    p2: tuple[float, float],
    p3: tuple[float, float],
    p4: tuple[float, float],
    eps: float = 1e-9,
) -> bool:
    """Cruce estricto de segmentos (sin contar toques en extremos)."""
    o1 = _orientation(p1, p2, p3)
    o2 = _orientation(p1, p2, p4)
    o3 = _orientation(p3, p4, p1)
    o4 = _orientation(p3, p4, p2)
    return (
        (o1 > eps and o2 < -eps) or (o1 < -eps and o2 > eps)
    ) and ((o3 > eps and o4 < -eps) or (o3 < -eps and o4 > eps))


def _linearized_edges(
    vertices: list[Vertex] | tuple[Vertex, ...], closed: bool
) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    points = linearize_polyline(vertices, closed)
    edges: list[tuple[tuple[float, float], tuple[float, float]]] = []
    n = len(points)
    if n < 2:
        return edges
    segment_count = n if closed else n - 1
    for index in range(segment_count):
        a = points[index]
        b = points[(index + 1) % n]
        if math.hypot(b[0] - a[0], b[1] - a[1]) <= 1e-12:
            continue
        edges.append((a, b))
    return edges


def polyline_self_intersection_status(
    vertices: list[Vertex] | tuple[Vertex, ...],
    closed: bool,
    *,
    max_edges: int | None = DEFAULT_MAX_SELF_INTERSECTION_EDGES,
) -> str:
    """Estado de autointerseccion: ``clear``, ``intersects`` o ``skipped``.

    Con muchas aristas el chequeo por pares seria demasiado costoso; en ese
    caso se devuelve ``skipped`` para que el llamador lo reporte como
    advertencia en lugar de bloquear el analisis.
    """
    edges = _linearized_edges(vertices, closed)
    count = len(edges)
    if count < 3:
        return "clear"
    if max_edges is not None and count > max_edges:
        return "skipped"
    for i in range(count):
        a1, a2 = edges[i]
        for j in range(i + 1, count):
            adjacent = j == i + 1 or (closed and i == 0 and j == count - 1)
            if adjacent:
                continue
            b1, b2 = edges[j]
            if segments_intersect(a1, a2, b1, b2):
                return "intersects"
    return "clear"


def polyline_self_intersects(
    vertices: list[Vertex] | tuple[Vertex, ...],
    closed: bool,
    *,
    max_edges: int | None = DEFAULT_MAX_SELF_INTERSECTION_EDGES,
) -> bool:
    """Detecta autointersecciones entre segmentos no adyacentes."""
    return (
        polyline_self_intersection_status(vertices, closed, max_edges=max_edges) == "intersects"
    )


def _normalize_for_signature(value: float, decimals: int) -> float:
    rounded = round(value, decimals)
    return 0.0 if rounded == 0 else rounded


def canonical_polyline_signature(
    vertices: list[Vertex] | tuple[Vertex, ...],
    closed: bool,
    decimals: int = 6,
) -> tuple[tuple[float, float, float], ...]:
    """Forma canonica de una polilinea para detectar duplicados.

    Para contornos cerrados considera todas las rotaciones y ambos sentidos
    de recorrido (invirtiendo el signo de los bulges al revertir).
    """

    def norm(items: list[tuple[float, float, float]]) -> tuple[tuple[float, float, float], ...]:
        return tuple(
            (
                _normalize_for_signature(x, decimals),
                _normalize_for_signature(y, decimals),
                _normalize_for_signature(b, decimals),
            )
            for x, y, b in items
        )

    n = len(vertices)
    if n == 0:
        return ()

    raw = [(v.x, v.y, v.bulge) for v in vertices]
    if not closed:
        forward = norm(raw)
        reversed_raw: list[tuple[float, float, float]] = []
        for j in range(n):
            idx = n - 1 - j
            bulge = -raw[n - 2 - j][2] if j < n - 1 else 0.0
            reversed_raw.append((raw[idx][0], raw[idx][1], bulge))
        return min(forward, norm(reversed_raw))

    candidates: list[tuple[tuple[float, float, float], ...]] = []
    forward = norm(raw)
    for shift in range(n):
        candidates.append(forward[shift:] + forward[:shift])

    reversed_raw = [(raw[0][0], raw[0][1], -raw[-1][2])]
    for k in range(1, n):
        idx = (n - k) % n
        bulge_idx = (n - 1 - k) % n
        reversed_raw.append((raw[idx][0], raw[idx][1], -raw[bulge_idx][2]))
    reversed_norm = norm(reversed_raw)
    for shift in range(n):
        candidates.append(reversed_norm[shift:] + reversed_norm[:shift])
    return min(candidates)


def _point_in_polygon_classification(
    point: tuple[float, float],
    polygon: list[tuple[float, float]],
    tolerance: float = 1e-9,
) -> str:
    n = len(polygon)
    if n < 3:
        return "outside"
    for index in range(n):
        a = polygon[index]
        b = polygon[(index + 1) % n]
        if abs(_orientation(a, b, point)) <= tolerance and _on_segment(a, b, point, tolerance):
            return "boundary"
    inside = False
    px, py = point
    for index in range(n):
        x1, y1 = polygon[index]
        x2, y2 = polygon[(index + 1) % n]
        if (y1 > py) != (y2 > py):
            x_intersect = x1 + (py - y1) * (x2 - x1) / (y2 - y1)
            if px < x_intersect:
                inside = not inside
    return "inside" if inside else "outside"


def point_in_polygon_strict(
    point: tuple[float, float],
    polygon: list[tuple[float, float]],
    tolerance: float = 1e-9,
) -> bool:
    """True solo si el punto esta estrictamente dentro (no en el borde)."""
    return _point_in_polygon_classification(point, polygon, tolerance) == "inside"


def _polygon_edges(
    points: list[tuple[float, float]],
) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """Aristas no degeneradas de un poligono cerrado ya linealizado."""
    edges: list[tuple[tuple[float, float], tuple[float, float]]] = []
    n = len(points)
    if n < 2:
        return edges
    for index in range(n):
        a = points[index]
        b = points[(index + 1) % n]
        if math.hypot(b[0] - a[0], b[1] - a[1]) <= 1e-12:
            continue
        edges.append((a, b))
    return edges


def linearized_contours_overlap(
    polygon_a: list[tuple[float, float]],
    polygon_b: list[tuple[float, float]],
    tolerance: float = TOLERANCE,
) -> bool:
    """Superposicion de interior entre dos contornos ya linealizados.

    Permite precalcular la linealizacion una sola vez por contorno cuando se
    comparan muchos pares. No considera superposicion el solo contacto de
    bordes (contornos adyacentes que comparten un muro).
    """
    if len(polygon_a) < 3 or len(polygon_b) < 3:
        return False

    for point in polygon_a:
        if point_in_polygon_strict(point, polygon_b, tolerance):
            return True
    for point in polygon_b:
        if point_in_polygon_strict(point, polygon_a, tolerance):
            return True

    edges_a = _polygon_edges(polygon_a)
    edges_b = _polygon_edges(polygon_b)

    # Puntos interiores de aristas: necesarios cuando los vertices caen sobre
    # el borde del otro contorno pero los interiores se solapan (p. ej. dos
    # rectangulos alineados parcialmente).
    for a1, a2 in edges_a:
        for t in (0.25, 0.5, 0.75):
            point = (a1[0] + (a2[0] - a1[0]) * t, a1[1] + (a2[1] - a1[1]) * t)
            if point_in_polygon_strict(point, polygon_b, tolerance):
                return True
    for b1, b2 in edges_b:
        for t in (0.25, 0.5, 0.75):
            point = (b1[0] + (b2[0] - b1[0]) * t, b1[1] + (b2[1] - b1[1]) * t)
            if point_in_polygon_strict(point, polygon_a, tolerance):
                return True
    for a1, a2 in edges_a:
        for b1, b2 in edges_b:
            if _proper_crossing(a1, a2, b1, b2):
                return True
    return False


def contours_overlap(
    vertices_a: list[Vertex] | tuple[Vertex, ...],
    vertices_b: list[Vertex] | tuple[Vertex, ...],
    tolerance: float = TOLERANCE,
) -> bool:
    """Detecta superposicion de interior entre dos contornos cerrados.

    No considera superposicion el solo contacto de bordes (contornos
    adyacentes que comparten un muro). Linealiza arcos con paso <= 5 grados.
    """
    polygon_a = linearize_polyline(vertices_a, closed=True)
    polygon_b = linearize_polyline(vertices_b, closed=True)
    return linearized_contours_overlap(polygon_a, polygon_b, tolerance)


def analyze_contour(
    vertices: list[Vertex] | tuple[Vertex, ...],
    closed: bool,
    tolerance: float = TOLERANCE,
    *,
    max_self_intersection_edges: int | None = DEFAULT_MAX_SELF_INTERSECTION_EDGES,
) -> ContourMetrics:
    """Calcula area/perimetro y valida una polilinea (abierta o cerrada).

    ``max_self_intersection_edges`` limita el costo del chequeo de
    autointerseccion; si se supera, el chequeo se omite y se agrega el issue
    ``self_intersection_check_skipped`` (el resultado queda marcado como no
    verificado en ese aspecto).
    """
    n = len(vertices)
    has_bulges = any(abs(v.bulge) > _BULGE_EPS for v in vertices)
    issues: list[str] = []

    if n < 2:
        return ContourMetrics(
            closed=closed,
            valid=False,
            status="open" if not closed else "invalid",
            vertex_count=n,
            has_bulges=has_bulges,
            issues=["insufficient_vertices"],
        )

    length = 0.0
    shoelace = 0.0
    segment_area_delta = 0.0
    segment_count = n if closed else n - 1

    for index in range(segment_count):
        start = vertices[index]
        end = vertices[(index + 1) % n]
        dx = end.x - start.x
        dy = end.y - start.y
        chord = math.hypot(dx, dy)
        has_bulge = abs(start.bulge) > _BULGE_EPS

        if chord <= tolerance:
            if has_bulge:
                if "degenerate_segment" not in issues:
                    issues.append("degenerate_segment")
            else:
                if "zero_length_segment" not in issues:
                    issues.append("zero_length_segment")
            continue

        info = arc_info(start, end, start.bulge) if has_bulge else None
        if info is not None:
            length += info.arc_length
            segment_area_delta += info.segment_area
        else:
            length += chord

        if closed:
            shoelace += start.x * end.y - end.x * start.y

    if not closed:
        if n < 2:
            issues.append("insufficient_vertices")
        if "open_polyline" not in issues:
            issues.insert(0, "open_polyline")
        check_status = polyline_self_intersection_status(
            vertices, False, max_edges=max_self_intersection_edges
        )
        self_intersecting = check_status == "intersects"
        if self_intersecting:
            issues.append("self_intersection")
        elif check_status == "skipped":
            issues.append("self_intersection_check_skipped")
        return ContourMetrics(
            closed=False,
            valid=False,
            status="open",
            vertex_count=n,
            has_bulges=has_bulges,
            area=None,
            area_signed=None,
            perimeter=None,
            length=length,
            self_intersecting=self_intersecting,
            issues=issues,
        )

    structural_issues = [
        issue for issue in issues if issue in {"degenerate_segment", "zero_length_segment"}
    ]
    if n < 3 and "insufficient_vertices" not in issues:
        issues.append("insufficient_vertices")

    self_intersecting = False
    if not structural_issues and n >= 3:
        check_status = polyline_self_intersection_status(
            vertices, True, max_edges=max_self_intersection_edges
        )
        self_intersecting = check_status == "intersects"
        if self_intersecting:
            issues.append("self_intersection")
        elif check_status == "skipped":
            issues.append("self_intersection_check_skipped")

    if structural_issues or n < 3 or self_intersecting:
        return ContourMetrics(
            closed=True,
            valid=False,
            status="invalid",
            vertex_count=n,
            has_bulges=has_bulges,
            area=None,
            area_signed=None,
            perimeter=None,
            length=length,
            self_intersecting=self_intersecting,
            issues=issues,
        )

    area_signed = 0.5 * shoelace + segment_area_delta
    area = abs(area_signed)
    if area <= max(tolerance, 1e-12):
        issues.append("zero_area")
        return ContourMetrics(
            closed=True,
            valid=False,
            status="invalid",
            vertex_count=n,
            has_bulges=has_bulges,
            area=None,
            area_signed=None,
            perimeter=None,
            length=length,
            self_intersecting=False,
            issues=issues,
        )

    return ContourMetrics(
        closed=True,
        valid=True,
        status="valid",
        vertex_count=n,
        has_bulges=has_bulges,
        area=area,
        area_signed=area_signed,
        perimeter=length,
        length=length,
        self_intersecting=False,
        issues=issues,
    )
