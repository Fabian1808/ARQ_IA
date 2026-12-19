import { formatDate, plural } from "../format";
import type { AuditEvent, AuditFilterValues } from "../types";

const DEFAULT_AUDIT_FILTERS: AuditFilterValues = {
  action: "",
  created_from: "",
  created_to: "",
};

const AUDIT_ACTIONS = [
  "project.created",
  "project.updated",
  "project.deleted",
  "file.uploaded",
  "file.version_created",
  "file.deleted",
  "file.deduplicated",
  "dxf.analysis_queued",
  "dxf.analyzed",
  "dxf.analysis_failed",
  "report.generated",
  "report.deleted",
  "task.cancelled",
  "task.cancel_requested",
  "task.approved",
  "task.interrupted",
  "assistant.chat",
  "assistant.chat_busy",
  "assistant.chat_failed",
  "retention.cleanup",
];

interface AuditViewProps {
  events: AuditEvent[];
  total: number;
  loading: boolean;
  loadingMore: boolean;
  filters: AuditFilterValues;
  onFiltersChange: (filters: AuditFilterValues) => void;
  onLoadMore: () => Promise<void>;
  onRefresh: () => void;
}

function summarizeDetails(details: Record<string, unknown>): string {
  const entries = Object.entries(details).filter(
    ([, value]) => value !== null && value !== undefined,
  );
  if (entries.length === 0) {
    return "Sin detalles";
  }
  return entries
    .map(([key, value]) => {
      const rendered =
        typeof value === "string" || typeof value === "number" || typeof value === "boolean"
          ? String(value)
          : JSON.stringify(value);
      return `${key}: ${rendered}`;
    })
    .join(" · ");
}

export function AuditView({
  events,
  total,
  loading,
  loadingMore,
  filters,
  onFiltersChange,
  onLoadMore,
  onRefresh,
}: AuditViewProps) {
  const filtersActive =
    filters.action !== "" || filters.created_from !== "" || filters.created_to !== "";
  return (
    <section className="card" aria-label="Auditoria del proyecto">
      <div className="panel-heading">
        <div>
          <h3>
            Registro de auditoria{" "}
            {total > events.length ? (
              <span className="muted">
                ({events.length} de {total})
              </span>
            ) : null}
          </h3>
          <p className="muted">
            Eventos locales de solo lectura: altas, cambios, analisis, reportes y eliminaciones.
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

      <div className="filters" role="search" aria-label="Filtros de auditoria">
        <label className="field field--grow">
          <span>Accion</span>
          <select
            value={filters.action}
            onChange={(event) => onFiltersChange({ ...filters, action: event.target.value })}
            aria-label="Accion de auditoria"
          >
            <option value="">Todas las acciones</option>
            {AUDIT_ACTIONS.map((action) => (
              <option key={action} value={action}>
                {action}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          <span>Desde</span>
          <input
            type="date"
            value={filters.created_from}
            onChange={(event) => onFiltersChange({ ...filters, created_from: event.target.value })}
            aria-label="Auditoria desde"
          />
        </label>
        <label className="field">
          <span>Hasta</span>
          <input
            type="date"
            value={filters.created_to}
            onChange={(event) => onFiltersChange({ ...filters, created_to: event.target.value })}
            aria-label="Auditoria hasta"
          />
        </label>
        {filtersActive ? (
          <button
            type="button"
            className="button button--ghost button--small filter-clear"
            onClick={() => onFiltersChange({ ...DEFAULT_AUDIT_FILTERS })}
          >
            Limpiar filtros
          </button>
        ) : null}
      </div>

      {events.length === 0 ? (
        <div className="empty">
          <p className="muted">
            {filtersActive
              ? "No hay eventos que coincidan con los filtros."
              : "Aun no hay eventos de auditoria para este proyecto."}
          </p>
        </div>
      ) : (
        <ul className="audit-list">
          {events.map((event) => (
            <li className="audit-item" key={event.id}>
              <div className="audit-item__head">
                <code className="audit-item__action">{event.action}</code>
                <span className="muted">{formatDate(event.created_at)}</span>
              </div>
              <p className="audit-item__meta">
                {event.entity_type} · <code>{event.entity_id}</code> · {event.actor}
              </p>
              <p className="audit-item__details muted">{summarizeDetails(event.details)}</p>
            </li>
          ))}
        </ul>
      )}
      {events.length < total ? (
        <div className="list-more">
          <button
            type="button"
            className="button button--ghost button--small"
            onClick={() => void onLoadMore()}
            disabled={loadingMore}
          >
            {loadingMore
              ? "Cargando…"
              : `Cargar mas eventos (${events.length} de ${total} ${plural(
                  total,
                  "evento",
                  "eventos",
                )})`}
          </button>
        </div>
      ) : null}
    </section>
  );
}
