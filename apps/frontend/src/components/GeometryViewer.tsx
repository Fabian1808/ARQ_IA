import { useEffect, useMemo, useState } from "react";

import { api, describeApiError } from "../api";
import type { ContourPreview, GeometryPreview } from "../types";

const PALETTE = [
  "#1c7c8c",
  "#7f5600",
  "#a83232",
  "#1f7a4d",
  "#5b4b8a",
  "#0f6b8a",
  "#8a4b2a",
  "#3a5f0b",
];

interface GeometryViewerProps {
  taskId: string;
}

interface MappedPoint {
  x: number;
  y: number;
}

function buildLayerColors(geometry: GeometryPreview): Record<string, string> {
  const names = new Set<string>();
  for (const layer of geometry.layers) {
    names.add(layer.name);
  }
  for (const contour of geometry.contours) {
    names.add(contour.layer);
  }
  const sorted = Array.from(names).sort((left, right) => left.localeCompare(right));
  const colors: Record<string, string> = {};
  sorted.forEach((name, index) => {
    colors[name] = PALETTE[index % PALETTE.length];
  });
  return colors;
}

function mapContourPoints(
  contour: ContourPreview,
  mapPoint: (x: number, y: number) => MappedPoint,
) {
  return contour.points.map((point) => mapPoint(point.x, point.y));
}

function centroid(points: MappedPoint[]): MappedPoint | null {
  if (points.length === 0) {
    return null;
  }
  let sumX = 0;
  let sumY = 0;
  for (const point of points) {
    sumX += point.x;
    sumY += point.y;
  }
  return { x: sumX / points.length, y: sumY / points.length };
}

export function GeometryViewer({ taskId }: GeometryViewerProps) {
  const [geometry, setGeometry] = useState<GeometryPreview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);
  const [hiddenLayers, setHiddenLayers] = useState<Set<string>>(new Set());
  const [showHandles, setShowHandles] = useState(true);

  useEffect(() => {
    let active = true;
    const load = async () => {
      try {
        const result = await api.getTaskGeometry(taskId);
        if (!active) {
          return;
        }
        setGeometry(result);
        setError(null);
      } catch (loadError) {
        if (active) {
          setError(describeApiError(loadError));
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    };
    void load();
    return () => {
      active = false;
    };
  }, [taskId, reloadKey]);

  const layerColors = useMemo(() => (geometry ? buildLayerColors(geometry) : {}), [geometry]);

  const layerNames = useMemo(() => {
    if (!geometry) {
      return [];
    }
    return Array.from(new Set(geometry.contours.map((contour) => contour.layer))).sort(
      (left, right) => left.localeCompare(right),
    );
  }, [geometry]);

  const layerCounts = useMemo(() => {
    const counts: Record<string, number> = {};
    if (!geometry) {
      return counts;
    }
    for (const contour of geometry.contours) {
      counts[contour.layer] = (counts[contour.layer] ?? 0) + 1;
    }
    return counts;
  }, [geometry]);

  const layerTable = useMemo(() => {
    const table: Record<string, boolean> = {};
    for (const layer of geometry?.layers ?? []) {
      table[layer.name] = layer.defined_in_table;
    }
    return table;
  }, [geometry]);

  const visibleContours = useMemo(() => {
    if (!geometry) {
      return [];
    }
    return geometry.contours.filter((contour) => !hiddenLayers.has(contour.layer));
  }, [geometry, hiddenLayers]);

  const view = useMemo(() => {
    const bounds = geometry?.bounds;
    if (!bounds) {
      return null;
    }
    const width = Math.max(bounds.max_x - bounds.min_x, 1e-9);
    const height = Math.max(bounds.max_y - bounds.min_y, 1e-9);
    const pad = Math.max(width, height) * 0.08;
    const viewWidth = width + pad * 2;
    const viewHeight = height + pad * 2;
    const mapPoint = (x: number, y: number): MappedPoint => ({
      x: x - bounds.min_x + pad,
      y: bounds.max_y - y + pad,
    });
    return {
      viewWidth,
      viewHeight,
      fontSize: Math.max(viewWidth, viewHeight) * 0.024,
      mapPoint,
    };
  }, [geometry]);

  const toggleLayer = (name: string, visible: boolean) => {
    setHiddenLayers((current) => {
      const next = new Set(current);
      if (visible) {
        next.delete(name);
      } else {
        next.add(name);
      }
      return next;
    });
  };

  const retry = () => {
    setLoading(true);
    setError(null);
    setReloadKey((current) => current + 1);
  };

  const truncated =
    geometry !== null &&
    (geometry.contours_truncated || geometry.contours.some((contour) => contour.truncated));

  return (
    <section className="viewer subsection" aria-label="Vista previa geometrica">
      <div className="panel-heading">
        <div>
          <h4>Vista previa geometrica</h4>
          <p className="muted">
            Solo lectura: contornos linealizados desde la copia de trabajo. No modifica el DXF
            original.
          </p>
        </div>
        {geometry ? (
          <span className="pill pill--neutral">
            {geometry.units_label} ({geometry.units})
          </span>
        ) : null}
      </div>

      {loading ? <p className="muted">Cargando vista previa…</p> : null}

      {error ? (
        <div className="inline-warning" role="alert">
          No se pudo cargar la vista previa: {error}{" "}
          <button type="button" className="button button--link" onClick={retry}>
            Reintentar
          </button>
        </div>
      ) : null}

      {geometry && !loading ? (
        geometry.contours.length === 0 ? (
          <p className="muted">El analisis no contiene polilineas para mostrar.</p>
        ) : (
          <>
            <div className="viewer__toolbar">
              <fieldset className="viewer__layers">
                <legend>Capas</legend>
                {layerNames.map((name) => (
                  <label className="viewer__layer" key={name}>
                    <input
                      type="checkbox"
                      checked={!hiddenLayers.has(name)}
                      onChange={(event) => toggleLayer(name, event.target.checked)}
                    />
                    <span
                      className="viewer__swatch"
                      style={{ backgroundColor: layerColors[name] }}
                      aria-hidden="true"
                    />
                    <span>{name}</span>
                    <span className="muted">({layerCounts[name] ?? 0})</span>
                    {layerTable[name] === false ? (
                      <span className="muted" title="Capa no definida en la tabla LAYER del DXF">
                        (implicita)
                      </span>
                    ) : null}
                  </label>
                ))}
              </fieldset>
              <label className="viewer__toggle">
                <input
                  type="checkbox"
                  checked={showHandles}
                  onChange={(event) => setShowHandles(event.target.checked)}
                />
                Mostrar handles
              </label>
            </div>

            {view && visibleContours.length > 0 ? (
              <div className="viewer__canvas">
                <svg
                  viewBox={`0 0 ${view.viewWidth} ${view.viewHeight}`}
                  role="img"
                  aria-label={`Vista previa geometrica de ${geometry.filename}: ${visibleContours.length} contornos visibles`}
                  preserveAspectRatio="xMidYMid meet"
                >
                  <title>Vista previa geometrica de {geometry.filename}</title>
                  <rect
                    x={0}
                    y={0}
                    width={view.viewWidth}
                    height={view.viewHeight}
                    className="viewer__background"
                  />
                  {visibleContours.map((contour) => {
                    const points = mapContourPoints(contour, view.mapPoint);
                    const pointList = points
                      .map((point) => `${point.x.toFixed(3)},${point.y.toFixed(3)}`)
                      .join(" ");
                    const color = layerColors[contour.layer] ?? PALETTE[0];
                    const labelPoint = showHandles ? centroid(points) : null;
                    const dashed = !contour.valid || !contour.closed;
                    return (
                      <g key={contour.handle} className="viewer__contour">
                        <polyline
                          points={pointList}
                          fill={contour.closed && contour.valid ? color : "none"}
                          fillOpacity={contour.closed && contour.valid ? 0.12 : 0}
                          stroke={color}
                          strokeWidth={2}
                          strokeDasharray={dashed ? "6 4" : undefined}
                          vectorEffect="non-scaling-stroke"
                        >
                          <title>
                            {`${contour.handle} · capa ${contour.layer} · estado ${contour.status}`}
                          </title>
                        </polyline>
                        {labelPoint ? (
                          <text
                            className="viewer__label"
                            x={labelPoint.x}
                            y={labelPoint.y}
                            textAnchor="middle"
                            dominantBaseline="middle"
                            fontSize={view.fontSize}
                            strokeWidth={view.fontSize * 0.22}
                          >
                            {contour.handle}
                          </text>
                        ) : null}
                      </g>
                    );
                  })}
                </svg>
              </div>
            ) : (
              <p className="muted">
                Todas las capas estan ocultas. Active al menos una capa para ver los contornos.
              </p>
            )}

            <p className="muted viewer__footer">
              {visibleContours.length} de {geometry.contours.length} contornos visibles. Las lineas
              discontinuas indican contornos abiertos o invalidos; los handles identifican cada
              polilinea.
            </p>
            {truncated ? (
              <p className="inline-warning">
                La vista previa se trunco por tamano (maximo 200 contornos o 2000 puntos por
                contorno). El analisis y los reportes conservan la geometria completa.
              </p>
            ) : null}
          </>
        )
      ) : null}
    </section>
  );
}
