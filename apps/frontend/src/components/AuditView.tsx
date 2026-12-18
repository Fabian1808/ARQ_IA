import { formatDate, plural } from "../format";
import type { AuditEvent } from "../types";

interface AuditViewProps {
  events: AuditEvent[];
  total: number;
  loading: boolean;
  loadingMore: boolean;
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
  onLoadMore,
  onRefresh,
}: AuditViewProps) {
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

      {events.length === 0 ? (
        <div className="empty">
          <p className="muted">Aun no hay eventos de auditoria para este proyecto.</p>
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
