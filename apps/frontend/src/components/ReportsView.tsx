import { reportDownloadUrl } from "../api";
import { formatDate, plural, shortHash } from "../format";
import type { Report, ReportFilterValues } from "../types";
import { useState } from "react";

const DEFAULT_REPORT_FILTERS: ReportFilterValues = {
  q: "",
  created_from: "",
  created_to: "",
};

interface ReportsViewProps {
  reports: Report[];
  reportsTotal: number;
  loading: boolean;
  loadingMore: boolean;
  filters: ReportFilterValues;
  onFiltersChange: (filters: ReportFilterValues) => void;
  onLoadMore: () => Promise<void>;
  onRefresh: () => void;
  onDeleteReport: (report: Report) => Promise<boolean>;
}

export function ReportsView({
  reports,
  reportsTotal,
  loading,
  loadingMore,
  filters,
  onFiltersChange,
  onLoadMore,
  onRefresh,
  onDeleteReport,
}: ReportsViewProps) {
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const filtersActive =
    filters.q.trim() !== "" || filters.created_from !== "" || filters.created_to !== "";

  const handleDelete = async (report: Report) => {
    const confirmed = window.confirm(
      `Eliminar el reporte "${report.title}"? Se borraran sus archivos JSON, CSV y Excel.`,
    );
    if (!confirmed) {
      return;
    }
    setDeletingId(report.id);
    try {
      await onDeleteReport(report);
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <section className="card" aria-label="Reportes del proyecto">
      <div className="panel-heading">
        <div>
          <h3>
            Reportes generados{" "}
            {reportsTotal > reports.length ? (
              <span className="muted">
                ({reports.length} de {reportsTotal})
              </span>
            ) : null}
          </h3>
          <p className="muted">
            Cada analisis genera JSON y, opcionalmente, CSV y Excel con fuente, unidades, tolerancia
            y advertencias.
          </p>
        </div>
        <button
          type="button"
          className="button button--ghost button--small"
          onClick={onRefresh}
          disabled={loading}
        >
          {loading ? "Actualizando…" : "Actualizar"}
        </button>
      </div>

      <div className="filters" role="search" aria-label="Filtros de reportes">
        <label className="field field--grow">
          <span>Buscar</span>
          <input
            type="search"
            value={filters.q}
            onChange={(event) => onFiltersChange({ ...filters, q: event.target.value })}
            maxLength={150}
            placeholder="Titulo del reporte"
            aria-label="Buscar reportes"
          />
        </label>
        <label className="field">
          <span>Desde</span>
          <input
            type="date"
            value={filters.created_from}
            onChange={(event) => onFiltersChange({ ...filters, created_from: event.target.value })}
            aria-label="Reportes desde"
          />
        </label>
        <label className="field">
          <span>Hasta</span>
          <input
            type="date"
            value={filters.created_to}
            onChange={(event) => onFiltersChange({ ...filters, created_to: event.target.value })}
            aria-label="Reportes hasta"
          />
        </label>
        {filtersActive ? (
          <button
            type="button"
            className="button button--ghost button--small filter-clear"
            onClick={() => onFiltersChange({ ...DEFAULT_REPORT_FILTERS })}
          >
            Limpiar filtros
          </button>
        ) : null}
      </div>

      {reports.length === 0 ? (
        <div className="empty">
          <p className="muted">
            {filtersActive
              ? "No hay reportes que coincidan con los filtros."
              : "Aun no hay reportes. Analice un archivo DXF para generarlos."}
          </p>
        </div>
      ) : (
        <ul className="report-list">
          {reports.map((report) => (
            <li className="report-card" key={report.id}>
              <div className="report-card__body">
                <h4>{report.title}</h4>
                <p className="muted">
                  {formatDate(report.created_at)} · tipo {report.report_type}
                </p>
                <p className="report-card__source">
                  <strong>{report.source.filename ?? "Archivo sin nombre"}</strong> ·{" "}
                  {report.source.units_label ?? "unidades desconocidas"} · SHA-256{" "}
                  <code title={report.source.file_hash}>{shortHash(report.source.file_hash)}</code>
                </p>
                <p className="report-card__summary">
                  {report.summary.valid ?? 0}{" "}
                  {plural(report.summary.valid ?? 0, "area valida", "areas validas")} ·{" "}
                  {report.summary.warnings ?? 0}{" "}
                  {plural(report.summary.warnings ?? 0, "advertencia", "advertencias")} ·{" "}
                  {report.summary.entities_total ?? 0}{" "}
                  {plural(report.summary.entities_total ?? 0, "entidad", "entidades")}
                </p>
              </div>
              <div className="download-row">
                {report.available_formats.map((format) => (
                  <a
                    className="button button--primary button--small"
                    key={format}
                    href={reportDownloadUrl(report.id, format)}
                    download
                  >
                    {format.toUpperCase()}
                  </a>
                ))}
                <button
                  type="button"
                  className="button button--small button--danger"
                  onClick={() => void handleDelete(report)}
                  disabled={deletingId === report.id}
                  aria-label={`Eliminar reporte ${report.title}`}
                >
                  {deletingId === report.id ? "Eliminando…" : "Eliminar"}
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
      {reports.length < reportsTotal ? (
        <div className="list-more">
          <button
            type="button"
            className="button button--ghost button--small"
            onClick={() => void onLoadMore()}
            disabled={loadingMore}
          >
            {loadingMore
              ? "Cargando…"
              : `Cargar mas reportes (${reports.length} de ${reportsTotal})`}
          </button>
        </div>
      ) : null}
    </section>
  );
}
