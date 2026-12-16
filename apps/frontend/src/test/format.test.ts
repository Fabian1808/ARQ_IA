import { describe, expect, it } from "vitest";

import {
  formatArea,
  formatBytes,
  formatInteger,
  formatLength,
  formatNumber,
  plural,
  shortHash,
  statusLabel,
  unitSymbol,
} from "../format";

describe("format", () => {
  it("formatea numeros y medidas sin inventar valores", () => {
    expect(formatNumber(20)).toBe("20");
    expect(formatNumber(1234.567)).toBe("1,234.57");
    expect(formatNumber(null)).toBe("—");
    expect(formatInteger(3)).toBe("3");
    expect(formatArea(20, "m")).toBe("20 m²");
    expect(formatArea(null, "m")).toBe("—");
    expect(formatLength(18, "m")).toBe("18 m");
  });

  it("normaliza unidades desconocidas y abrevia hashes", () => {
    expect(unitSymbol("m")).toBe("m");
    expect(unitSymbol("unitless")).toBe("u");
    expect(unitSymbol(null)).toBe("u");
    expect(shortHash("a".repeat(64))).toBe("aaaaaaaaaaaa…aaaa");
  });

  it("formatea tamanos de archivo", () => {
    expect(formatBytes(512)).toBe("512 B");
    expect(formatBytes(2048)).toBe("2 KB");
    expect(formatBytes(5 * 1024 * 1024)).toBe("5 MB");
  });

  it("traduce estados conocidos", () => {
    expect(statusLabel("completed_with_warnings")).toBe("Completado con advertencias");
    expect(statusLabel("otro")).toBe("otro");
  });

  it("elige singular o plural sin alterar el numero", () => {
    expect(plural(1, "archivo", "archivos")).toBe("archivo");
    expect(plural(0, "archivo", "archivos")).toBe("archivos");
    expect(plural(3, "archivo", "archivos")).toBe("archivos");
  });
});
