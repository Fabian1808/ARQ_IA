/** Glosario de advertencias emitidas por el motor determinista. */

export interface WarningHelpEntry {
  title: string;
  explanation: string;
}

export const WARNING_HELP: Record<string, WarningHelpEntry> = {
  open_polyline: {
    title: "Polilinea abierta",
    explanation:
      "No forma un contorno cerrado: no se calcula area y solo se reporta su longitud o perimetro.",
  },
  self_intersection: {
    title: "Contorno autointersectado",
    explanation: "El contorno se cruza a si mismo; el area no se considera valida.",
  },
  invalid_contour: {
    title: "Contorno invalido",
    explanation:
      "La polilinea no cumple las condiciones minimas del motor geometrico; revise el detalle y el handle.",
  },
  self_intersection_check_skipped: {
    title: "Verificacion de autointerseccion omitida",
    explanation:
      "La polilinea supera el limite de aristas linealizadas; el resultado no garantiza que el contorno sea simple.",
  },
  units_unknown: {
    title: "Unidades no declaradas",
    explanation:
      "El dibujo no define un $INSUNITS conocido. Las medidas quedan en unidades del dibujo y no se convierten a metros.",
  },
  duplicate_entities: {
    title: "Posibles duplicados",
    explanation:
      "Hay entidades con geometria coincidente; no se elimina nada automaticamente y conviene revisarlas en el CAD.",
  },
  overlapping_contours: {
    title: "Contornos superpuestos",
    explanation: "Dos contornos validos se superponen; no se fusionan ni se suman sus areas.",
  },
  overlap_check_skipped: {
    title: "Verificacion de superposicion omitida",
    explanation:
      "Hay demasiados contornos o aristas para comparar superposiciones; las areas individuales siguen siendo validas.",
  },
  text_out_of_bounds: {
    title: "Texto fuera de limites",
    explanation:
      "Un texto queda fuera de los limites del dibujo; puede ser una anotacion desplazada o un error de insercion.",
  },
  no_polylines: {
    title: "Sin polilineas",
    explanation: "El modelo no contiene polilineas; no hay areas ni perimetros que calcular.",
  },
};

export function warningHelpFor(code: string): WarningHelpEntry | null {
  return WARNING_HELP[code] ?? null;
}
