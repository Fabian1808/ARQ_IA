import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { GeometryViewer } from "../components/GeometryViewer";
import { makeGeometryPreview } from "./fixtures";
import { installFetchMock } from "./mockApi";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("GeometryViewer", () => {
  it("muestra contornos, capas y permite ocultar capas y handles", async () => {
    const user = userEvent.setup();
    installFetchMock({
      "GET /tasks/t1/geometry": () => ({ body: makeGeometryPreview() }),
    });

    render(<GeometryViewer taskId="t1" />);

    const canvas = await screen.findByRole("img", { name: /Vista previa geometrica/ });
    expect(canvas).toBeInTheDocument();
    expect(screen.getByText("metros (m)")).toBeInTheDocument();
    expect(screen.getByText(/2 de 2 contornos visibles/)).toBeInTheDocument();
    expect(screen.getByText("2F")).toBeInTheDocument();
    expect(screen.getByText("3A")).toBeInTheDocument();

    await user.click(screen.getByRole("checkbox", { name: /Mostrar handles/ }));
    expect(screen.queryByText("2F")).not.toBeInTheDocument();

    await user.click(screen.getByRole("checkbox", { name: /MUROS/ }));
    expect(screen.queryByRole("img", { name: /Vista previa geometrica/ })).not.toBeInTheDocument();
    expect(screen.getByText(/Todas las capas estan ocultas/)).toBeInTheDocument();
  });

  it("avisa cuando la vista previa se trunco", async () => {
    installFetchMock({
      "GET /tasks/t1/geometry": () => ({
        body: makeGeometryPreview({ contours_truncated: true }),
      }),
    });

    render(<GeometryViewer taskId="t1" />);

    expect(await screen.findByText(/La vista previa se trunco por tamano/)).toBeInTheDocument();
  });

  it("muestra el error y permite reintentar la carga", async () => {
    const user = userEvent.setup();
    let attempts = 0;
    installFetchMock({
      "GET /tasks/t1/geometry": () => {
        attempts += 1;
        if (attempts === 1) {
          return {
            status: 404,
            body: { error: { code: "not_found", message: "Copia de trabajo no encontrada" } },
          };
        }
        return { body: makeGeometryPreview() };
      },
    });

    render(<GeometryViewer taskId="t1" />);

    expect(await screen.findByRole("alert")).toHaveTextContent(/Copia de trabajo no encontrada/);
    await user.click(screen.getByRole("button", { name: "Reintentar" }));
    await waitFor(() =>
      expect(screen.getByRole("img", { name: /Vista previa geometrica/ })).toBeInTheDocument(),
    );
    expect(attempts).toBe(2);
  });

  it("indica cuando el analisis no contiene polilineas", async () => {
    installFetchMock({
      "GET /tasks/t1/geometry": () => ({
        body: makeGeometryPreview({ contours: [], bounds: null }),
      }),
    });

    render(<GeometryViewer taskId="t1" />);

    expect(
      await screen.findByText("El analisis no contiene polilineas para mostrar."),
    ).toBeInTheDocument();
  });
});
