import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { ErrorBoundary } from "../components/ErrorBoundary";

function Broken(): never {
  throw new Error("Fallo de prueba en el render");
}

describe("ErrorBoundary", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("muestra un mensaje claro y el diagnostico cuando falla el render", () => {
    vi.spyOn(console, "error").mockImplementation(() => undefined);

    render(
      <ErrorBoundary>
        <Broken />
      </ErrorBoundary>,
    );

    expect(screen.getByText("Algo salio mal en la interfaz")).toBeInTheDocument();
    expect(screen.getAllByText(/Fallo de prueba en el render/).length).toBeGreaterThan(0);
    expect(screen.getByRole("button", { name: "Recargar pagina" })).toBeInTheDocument();
    expect(screen.getByText("Detalle tecnico")).toBeInTheDocument();
  });

  it("copia el diagnostico al portapapeles", async () => {
    const user = userEvent.setup();
    vi.spyOn(console, "error").mockImplementation(() => undefined);
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", {
      value: { writeText },
      configurable: true,
    });

    render(
      <ErrorBoundary>
        <Broken />
      </ErrorBoundary>,
    );
    await user.click(screen.getByRole("button", { name: "Copiar diagnostico" }));

    expect(writeText).toHaveBeenCalledTimes(1);
    expect(String(writeText.mock.calls[0][0])).toContain("Fallo de prueba en el render");
    expect(await screen.findByRole("button", { name: "Diagnostico copiado" })).toBeInTheDocument();
  });
});
