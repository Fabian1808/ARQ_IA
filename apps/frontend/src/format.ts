/** Utilidades de presentacion con formato local (es-PE). */

const numberFormatter = new Intl.NumberFormat("es-PE", {
  maximumFractionDigits: 2,
});

const integerFormatter = new Intl.NumberFormat("es-PE", {
  maximumFractionDigits: 0,
});

export function formatNumber(value: number | null | undefined, digits = 2): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "—";
  }
  if (digits === 2) {
    return numberFormatter.format(value);
  }
  return new Intl.NumberFormat("es-PE", { maximumFractionDigits: digits }).format(value);
}

export function formatInteger(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "—";
  }
  return integerFormatter.format(value);
}

export function formatArea(value: number | null | undefined, units = "u"): string {
  if (value === null || value === undefined) {
    return "—";
  }
  return `${formatNumber(value)} ${units}²`;
}

export function formatLength(value: number | null | undefined, units = "u"): string {
  if (value === null || value === undefined) {
    return "—";
  }
  return `${formatNumber(value)} ${units}`;
}

export function formatDate(value: string | null | undefined): string {
  if (!value) {
    return "—";
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return date.toLocaleString("es-PE", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function formatBytes(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes < 0) {
    return "—";
  }
  if (bytes < 1024) {
    return `${bytes} B`;
  }
  const units = ["KB", "MB", "GB"];
  let value = bytes / 1024;
  let index = 0;
  while (value >= 1024 && index < units.length - 1) {
    value /= 1024;
    index += 1;
  }
  return `${formatNumber(value, 1)} ${units[index]}`;
}

export function shortHash(hash: string | null | undefined): string {
  if (!hash) {
    return "—";
  }
  return hash.length > 16 ? `${hash.slice(0, 12)}…${hash.slice(-4)}` : hash;
}

export function unitSymbol(units: string | null | undefined): string {
  if (!units || units === "unitless" || units === "unknown") {
    return "u";
  }
  return units;
}

export function statusLabel(status: string): string {
  const labels: Record<string, string> = {
    completed: "Completado",
    completed_with_warnings: "Completado con advertencias",
    failed: "Fallido",
    cancelled: "Cancelado",
    cancelling: "Cancelando",
    running: "En ejecucion",
    pending: "Pendiente",
    pending_approval: "Pendiente de aprobacion",
    approved: "Aprobado",
    valid: "Valido",
    open: "Abierto",
    invalid: "Invalido",
  };
  return labels[status] ?? status;
}

export function progressLabel(progress: string | null | undefined): string {
  const labels: Record<string, string> = {
    queued: "En cola",
    reading_dxf: "Leyendo DXF",
    analyzing_geometry: "Calculando geometria",
    writing_reports: "Generando reportes",
    done: "Completado",
    failed: "Fallido",
    cancelled: "Cancelado",
    cancelling: "Cancelando",
  };
  return progress ? (labels[progress] ?? progress) : "En cola";
}

export function progressPercent(progress: string | null | undefined): number {
  const percents: Record<string, number> = {
    queued: 10,
    reading_dxf: 35,
    analyzing_geometry: 65,
    writing_reports: 85,
    cancelling: 50,
    done: 100,
  };
  return progress ? (percents[progress] ?? 10) : 10;
}

export function severityLabel(severity: string): string {
  const labels: Record<string, string> = {
    info: "Informacion",
    warning: "Advertencia",
    error: "Error",
  };
  return labels[severity] ?? severity;
}

/** Elige singular o plural segun la cantidad, sin alterar el numero. */
export function plural(count: number, singular: string, pluralForm: string): string {
  return count === 1 ? singular : pluralForm;
}
