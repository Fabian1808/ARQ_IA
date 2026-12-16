import type { AIStatus } from "../types";

interface AiStatusBadgeProps {
  status: AIStatus | null;
  error?: string | null;
}

export function AiStatusBadge({ status, error }: AiStatusBadgeProps) {
  if (!status) {
    return (
      <span className="badge badge--neutral" title={error ?? "Consultando el estado de IA"}>
        <span className="badge__dot" aria-hidden="true" />
        IA: verificando
      </span>
    );
  }

  let label = "IA local no disponible";
  let tone = "danger";
  if (!status.enabled) {
    label = "IA deshabilitada";
    tone = "neutral";
  } else if (status.available && status.model_available) {
    label = "IA local lista";
    tone = "ok";
  } else if (status.available && !status.model_available) {
    label = "Modelo no instalado";
    tone = "warning";
  }

  const title = [
    `Proveedor: ${status.provider}`,
    `Modelo: ${status.model}`,
    `Endpoint: ${status.base_url}`,
    status.error ? `Detalle: ${status.error}` : "",
  ]
    .filter(Boolean)
    .join(" · ");

  return (
    <span className={`badge badge--${tone}`} title={title}>
      <span className="badge__dot" aria-hidden="true" />
      {label}
    </span>
  );
}
