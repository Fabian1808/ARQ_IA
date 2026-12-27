import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { App } from "../App";
import {
  makeAIStatus,
  makeAnalysis,
  makeChatReply,
  makeFile,
  makeFileVersion,
  makeGeometryPreview,
  makeProject,
  makeReport,
  makeTask,
} from "./fixtures";
import { installFetchMock } from "./mockApi";

const emptyList = { items: [], total: 0, limit: 50, offset: 0 };

function projectHandlers(
  projectId: string,
  data: {
    files?: unknown[];
    tasks?: unknown[];
    reports?: unknown[];
  } = {},
) {
  return {
    [`GET /projects/${projectId}/files`]: () => ({
      body: { items: data.files ?? [], total: data.files?.length ?? 0 },
    }),
    [`GET /projects/${projectId}/tasks`]: () => ({
      body: {
        items: data.tasks ?? [],
        total: data.tasks?.length ?? 0,
        limit: 20,
        offset: 0,
      },
    }),
    [`GET /projects/${projectId}/reports`]: () => ({
      body: {
        items: data.reports ?? [],
        total: data.reports?.length ?? 0,
        limit: 20,
        offset: 0,
      },
    }),
  };
}

beforeEach(() => {
  vi.unstubAllGlobals();
  window.localStorage.clear();
});

describe("App", () => {
  it("carga proyectos, actividad y estado de IA", async () => {
    installFetchMock({
      "GET /ai/status": () => ({ body: makeAIStatus() }),
      "GET /projects": () => ({
        body: { items: [makeProject()], total: 1, limit: 50, offset: 0 },
      }),
      ...projectHandlers("p1", { files: [makeFile()], tasks: [makeTask()] }),
    });

    render(<App />);

    expect(await screen.findByText("IA local lista")).toBeInTheDocument();
    expect((await screen.findAllByText("Vivienda unifamiliar")).length).toBeGreaterThan(0);
    expect(await screen.findByText("fx01_rect_closed_m.dxf")).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: /Archivos y analisis/ })).toHaveAttribute(
      "aria-selected",
      "true",
    );
  });

  it("crea un proyecto y lo selecciona", async () => {
    const user = userEvent.setup();
    const created = makeProject({
      id: "p2",
      name: "Torre nueva",
      description: "Encargo 2026",
      disciplines: ["ARQUITECTURA", "ELECTRICAS"],
    });
    let createdOnce = false;
    const { calls } = installFetchMock({
      "GET /ai/status": () => ({ body: makeAIStatus() }),
      "GET /projects": () => ({
        body: createdOnce ? { items: [created], total: 1, limit: 50, offset: 0 } : emptyList,
      }),
      "POST /projects": () => {
        createdOnce = true;
        return { status: 201, body: created };
      },
      ...projectHandlers("p2"),
    });

    render(<App />);
    await screen.findByText("No hay proyectos todavia.");

    await user.click(screen.getByRole("button", { name: "Nuevo proyecto" }));
    await user.type(screen.getByLabelText("Nombre"), "Torre nueva");
    await user.type(screen.getByLabelText("Descripcion"), "Encargo 2026");
    const disciplines = screen.getByLabelText("Disciplinas (separadas por coma)");
    await user.clear(disciplines);
    await user.type(disciplines, "ARQUITECTURA, ELECTRICAS");
    await user.click(screen.getByRole("button", { name: "Crear proyecto" }));

    expect((await screen.findAllByText("Torre nueva")).length).toBeGreaterThan(0);
    const post = calls.find((call) => call.method === "POST" && call.path === "/projects");
    expect(post?.body).toEqual({
      name: "Torre nueva",
      description: "Encargo 2026",
      disciplines: ["ARQUITECTURA", "ELECTRICAS"],
    });
  });

  it("carga un DXF, lo analiza y muestra areas, advertencias y reportes", async () => {
    const uploaded = makeFile();
    const analysis = makeAnalysis();
    const task = makeTask();
    const report = makeReport();
    const files: unknown[] = [];
    const tasks: unknown[] = [];
    const reports: unknown[] = [];

    const { calls } = installFetchMock({
      "GET /ai/status": () => ({ body: makeAIStatus() }),
      "GET /projects": () => ({
        body: { items: [makeProject()], total: 1, limit: 50, offset: 0 },
      }),
      "GET /projects/p1/files": () => ({
        body: { items: files, total: files.length },
      }),
      "GET /projects/p1/tasks": () => ({
        body: { items: tasks, total: tasks.length, limit: 20, offset: 0 },
      }),
      "GET /projects/p1/reports": () => ({
        body: { items: reports, total: reports.length, limit: 20, offset: 0 },
      }),
      "POST /projects/p1/files": () => {
        files.push(uploaded);
        return { status: 201, body: uploaded };
      },
      "POST /files/f1/analyze": () => {
        tasks.unshift(task);
        reports.unshift(report);
        return { status: 201, body: analysis };
      },
      "GET /tasks/t1/geometry": () => ({ body: makeGeometryPreview() }),
    });

    render(<App />);
    await screen.findAllByText("Vivienda unifamiliar");

    const file = new File(["0\nSECTION\nEOF"], "fx01_rect_closed_m.dxf", {
      type: "application/dxf",
    });
    fireEvent.change(screen.getByLabelText("Archivo DXF"), {
      target: { files: [file] },
    });

    expect(await screen.findByText("Resultado del analisis")).toBeInTheDocument();
    expect(screen.getAllByText("20 m²").length).toBeGreaterThan(0);
    expect(screen.getByText(/Unidades no definidas en el dibujo/)).toBeInTheDocument();
    expect(screen.getByText("Como leer este resultado")).toBeInTheDocument();
    expect(screen.getByText(/El dibujo no define un \$INSUNITS conocido/)).toBeInTheDocument();
    expect(screen.getAllByText("MUROS").length).toBeGreaterThan(0);
    expect(await screen.findByRole("img", { name: /Vista previa geometrica/ })).toBeInTheDocument();
    expect(calls.some((call) => call.path === "/files/f1/analyze")).toBe(true);

    const download = await screen.findByRole("link", { name: "Descargar XLSX" });
    expect(download).toHaveAttribute(
      "href",
      "http://127.0.0.1:8000/api/v1/reports/r1/download?format=xlsx",
    );

    await userEvent.setup().click(screen.getByRole("tab", { name: /Reportes/ }));
    expect(
      await screen.findByText("Reporte de areas - fx01_rect_closed_m.dxf"),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "CSV" })).toHaveAttribute(
      "href",
      "http://127.0.0.1:8000/api/v1/reports/r1/download?format=csv",
    );
  });

  it("consulta al asistente con el contexto de tarea seleccionado", async () => {
    const user = userEvent.setup();
    const reply = makeChatReply();
    const { calls } = installFetchMock({
      "GET /ai/status": () => ({ body: makeAIStatus() }),
      "GET /projects": () => ({
        body: { items: [makeProject()], total: 1, limit: 50, offset: 0 },
      }),
      ...projectHandlers("p1", {
        files: [makeFile()],
        tasks: [makeTask()],
        reports: [makeReport()],
      }),
      "POST /projects/p1/chat": () => ({ body: reply }),
    });

    render(<App />);
    await screen.findAllByText("Vivienda unifamiliar");
    await user.click(screen.getByRole("tab", { name: /Asistente/ }));

    const contextSelect = await screen.findByLabelText("Contexto de analisis");
    await waitFor(() => expect(screen.getByRole("option", { name: /valida/ })).toBeInTheDocument());
    await user.selectOptions(contextSelect, "task:t1");
    await user.type(screen.getByLabelText("Pregunta para el asistente"), "¿Que area se calculo?");
    await user.click(screen.getByRole("button", { name: "Enviar" }));

    expect(await screen.findByText(reply.reply)).toBeInTheDocument();
    expect(screen.getByText("Contexto enviado al modelo")).toBeInTheDocument();
    expect(screen.getByText(/caracteres/)).toBeInTheDocument();

    const chatCall = calls.find(
      (call) => call.method === "POST" && call.path === "/projects/p1/chat",
    );
    expect(chatCall?.body).toMatchObject({
      message: "¿Que area se calculo?",
      task_id: "t1",
      include_analysis_context: true,
    });
    expect(chatCall?.body).not.toHaveProperty("report_id");
  });

  it("muestra un error claro cuando el asistente no esta disponible", async () => {
    const user = userEvent.setup();
    installFetchMock({
      "GET /ai/status": () => ({ body: makeAIStatus() }),
      "GET /projects": () => ({
        body: { items: [makeProject()], total: 1, limit: 50, offset: 0 },
      }),
      ...projectHandlers("p1", { tasks: [makeTask()] }),
      "POST /projects/p1/chat": () => ({
        status: 503,
        body: {
          error: {
            code: "ai_unavailable",
            message: "El asistente IA no pudo responder.",
            details: { code: "ai_unavailable" },
          },
        },
      }),
    });

    render(<App />);
    await screen.findAllByText("Vivienda unifamiliar");
    await user.click(screen.getByRole("tab", { name: /Asistente/ }));
    await user.type(screen.getByLabelText("Pregunta para el asistente"), "¿Hay areas?");
    await user.click(screen.getByRole("button", { name: "Enviar" }));

    expect(await screen.findByText("Error del asistente")).toBeInTheDocument();
    expect(screen.getAllByText(/El asistente IA no pudo responder/).length).toBeGreaterThan(0);
    expect(screen.getByText(/ollama serve/)).toBeInTheDocument();
  });

  it("recupera el historial del asistente guardado en el backend", async () => {
    const user = userEvent.setup();
    installFetchMock({
      "GET /ai/status": () => ({ body: makeAIStatus() }),
      "GET /projects": () => ({
        body: { items: [makeProject()], total: 1, limit: 50, offset: 0 },
      }),
      ...projectHandlers("p1", { tasks: [makeTask()] }),
      "GET /projects/p1/chat/history": () => ({
        body: {
          items: [
            {
              id: "h1",
              conversation_id: "c1",
              role: "user",
              content: "Pregunta previa",
              provider: null,
              model: null,
              created_at: "2026-12-15T10:00:00Z",
            },
            {
              id: "h2",
              conversation_id: "c1",
              role: "assistant",
              content: "Respuesta previa",
              provider: "local",
              model: "qwen3.5:4b",
              created_at: "2026-12-15T10:00:05Z",
            },
          ],
          total: 2,
          limit: 100,
          conversation_id: null,
        },
      }),
    });

    render(<App />);
    await screen.findAllByText("Vivienda unifamiliar");
    await user.click(screen.getByRole("tab", { name: /Asistente/ }));

    expect(await screen.findByText("Pregunta previa")).toBeInTheDocument();
    expect(screen.getByText("Respuesta previa")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Nueva conversacion" }));
    expect(screen.queryByText("Pregunta previa")).not.toBeInTheDocument();
  });

  it("carga mas actividad por paginas en analisis y reportes", async () => {
    const user = userEvent.setup();
    const firstTask = makeTask({
      task_id: "t1",
      summary: { ...makeTask().summary, warnings: 1 },
    });
    const secondTask = makeTask({
      task_id: "t2",
      summary: { ...makeTask().summary, warnings: 2 },
    });
    const thirdTask = makeTask({
      task_id: "t3",
      summary: { ...makeTask().summary, warnings: 3 },
    });
    const firstReport = makeReport({ id: "r1", title: "Reporte inicial" });
    const secondReport = makeReport({ id: "r2", title: "Reporte adicional" });

    const { calls } = installFetchMock({
      "GET /ai/status": () => ({ body: makeAIStatus() }),
      "GET /projects": () => ({
        body: { items: [makeProject()], total: 1, limit: 50, offset: 0 },
      }),
      ...projectHandlers("p1", {
        tasks: [firstTask, secondTask],
        reports: [firstReport],
      }),
      "GET /projects/p1/tasks?limit=20&offset=0": () => ({
        body: { items: [firstTask, secondTask], total: 3, limit: 20, offset: 0 },
      }),
      "GET /projects/p1/tasks?limit=20&offset=2": () => ({
        body: { items: [thirdTask], total: 3, limit: 20, offset: 2 },
      }),
      "GET /projects/p1/reports?limit=20&offset=0": () => ({
        body: { items: [firstReport], total: 2, limit: 20, offset: 0 },
      }),
      "GET /projects/p1/reports?limit=20&offset=1": () => ({
        body: { items: [secondReport], total: 2, limit: 20, offset: 1 },
      }),
    });

    render(<App />);
    await screen.findAllByText("Vivienda unifamiliar");

    const loadTasks = await screen.findByRole("button", { name: "Cargar mas (2 de 3)" });
    expect(screen.getByText("3 analisis")).toBeInTheDocument();
    await user.click(loadTasks);
    expect(await screen.findByText(/3 advertencias/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Cargar mas (2 de 3)" })).not.toBeInTheDocument();

    await user.click(screen.getByRole("tab", { name: /Reportes/ }));
    expect(await screen.findByText("Reporte inicial")).toBeInTheDocument();
    const loadReports = await screen.findByRole("button", {
      name: "Cargar mas reportes (1 de 2)",
    });
    await user.click(loadReports);
    expect(await screen.findByText("Reporte adicional")).toBeInTheDocument();
    expect(calls.some((call) => call.path === "/projects/p1/tasks?limit=20&offset=2")).toBe(true);
    expect(calls.some((call) => call.path === "/projects/p1/reports?limit=20&offset=1")).toBe(true);
  });

  it("consulta el estado del analisis asincrono hasta completarlo", async () => {
    const uploaded = makeFile();
    const pending = makeAnalysis({
      status: "pending",
      progress: "queued",
      summary: {
        detected: 0,
        valid: 0,
        open: 0,
        invalid: 0,
        warnings: 0,
        entities_total: 0,
        layers: 0,
        texts: 0,
        blocks_definitions: 0,
        block_inserts: 0,
      },
      results: [],
      source: null,
      report_id: null,
      report_formats: [],
      completed_at: null,
    });
    const files: unknown[] = [];
    let polls = 0;
    const { calls } = installFetchMock({
      "GET /ai/status": () => ({ body: makeAIStatus() }),
      "GET /projects": () => ({
        body: { items: [makeProject()], total: 1, limit: 50, offset: 0 },
      }),
      ...projectHandlers("p1"),
      "GET /projects/p1/files": () => ({
        body: { items: files, total: files.length },
      }),
      "POST /projects/p1/files": () => {
        files.push(uploaded);
        return { status: 201, body: uploaded };
      },
      "POST /files/f1/analyze": () => ({ status: 202, body: pending }),
      "GET /tasks/t1": () => {
        polls += 1;
        if (polls === 1) {
          return {
            body: { ...pending, status: "running", progress: "analyzing_geometry" },
          };
        }
        return { body: makeAnalysis() };
      },
      "GET /tasks/t1/geometry": () => ({ body: makeGeometryPreview() }),
    });

    render(<App />);
    await screen.findAllByText("Vivienda unifamiliar");

    const file = new File(["0\nSECTION\nEOF"], "fx01_rect_closed_m.dxf", {
      type: "application/dxf",
    });
    fireEvent.change(screen.getByLabelText("Archivo DXF"), {
      target: { files: [file] },
    });

    expect(await screen.findByText(/El analisis se ejecuta en segundo plano/)).toBeInTheDocument();
    expect(
      await screen.findByText("Resultado del analisis", {}, { timeout: 4000 }),
    ).toBeInTheDocument();
    expect(polls).toBeGreaterThanOrEqual(2);
    expect(calls.some((call) => call.method === "GET" && call.path === "/tasks/t1")).toBe(true);
  });

  it("permite cancelar un analisis en curso", async () => {
    const user = userEvent.setup();
    const uploaded = makeFile();
    const pending = makeAnalysis({
      status: "pending",
      progress: "queued",
      summary: {
        detected: 0,
        valid: 0,
        open: 0,
        invalid: 0,
        warnings: 0,
        entities_total: 0,
        layers: 0,
        texts: 0,
        blocks_definitions: 0,
        block_inserts: 0,
      },
      results: [],
      source: null,
      report_id: null,
      report_formats: [],
      completed_at: null,
    });
    const cancelled = makeAnalysis({
      status: "cancelled",
      progress: "cancelled",
      results: [],
      source: null,
      report_id: null,
      report_formats: [],
      error: { code: "cancelled", message: "El analisis fue cancelado por el usuario." },
      completed_at: "2026-12-15T10:02:01Z",
    });
    const files: unknown[] = [];
    const { calls } = installFetchMock({
      "GET /ai/status": () => ({ body: makeAIStatus() }),
      "GET /projects": () => ({
        body: { items: [makeProject()], total: 1, limit: 50, offset: 0 },
      }),
      ...projectHandlers("p1"),
      "GET /projects/p1/files": () => ({
        body: { items: files, total: files.length },
      }),
      "POST /projects/p1/files": () => {
        files.push(uploaded);
        return { status: 201, body: uploaded };
      },
      "POST /files/f1/analyze": () => ({ status: 202, body: pending }),
      "POST /tasks/t1/cancel": () => ({ body: cancelled }),
      "GET /tasks/t1": () => ({ body: cancelled }),
    });

    render(<App />);
    await screen.findAllByText("Vivienda unifamiliar");

    const file = new File(["0\nSECTION\nEOF"], "fx01_rect_closed_m.dxf", {
      type: "application/dxf",
    });
    fireEvent.change(screen.getByLabelText("Archivo DXF"), {
      target: { files: [file] },
    });

    const cancelButton = await screen.findByRole("button", { name: "Cancelar analisis" });
    await user.click(cancelButton);

    expect(await screen.findByText("Analisis cancelado")).toBeInTheDocument();
    expect(calls.some((call) => call.method === "POST" && call.path === "/tasks/t1/cancel")).toBe(
      true,
    );
  });

  it("permite navegar entre pestanas con el teclado", async () => {
    installFetchMock({
      "GET /ai/status": () => ({ body: makeAIStatus() }),
      "GET /projects": () => ({
        body: { items: [makeProject()], total: 1, limit: 50, offset: 0 },
      }),
      ...projectHandlers("p1", { tasks: [makeTask()] }),
    });

    render(<App />);
    const workspaceTab = await screen.findByRole("tab", { name: /Archivos y analisis/ });
    expect(workspaceTab).toHaveAttribute("aria-selected", "true");

    fireEvent.keyDown(workspaceTab, { key: "ArrowRight" });
    const reportsTab = screen.getByRole("tab", { name: /Reportes/ });
    expect(reportsTab).toHaveAttribute("aria-selected", "true");
    expect(reportsTab).toHaveFocus();
    expect(screen.getByRole("tabpanel")).toHaveAttribute("aria-labelledby", "tab-reports");

    fireEvent.keyDown(reportsTab, { key: "ArrowRight" });
    const auditTab = screen.getByRole("tab", { name: "Auditoria" });
    expect(auditTab).toHaveAttribute("aria-selected", "true");
    expect(auditTab).toHaveFocus();

    fireEvent.keyDown(auditTab, { key: "End" });
    expect(screen.getByRole("tab", { name: /Asistente/ })).toHaveAttribute("aria-selected", "true");
  });

  it("muestra la auditoria del proyecto y permite cargar mas eventos", async () => {
    const user = userEvent.setup();
    const events = [
      {
        id: "e1",
        project_id: "p1",
        actor: "local_user",
        action: "project.created",
        entity_type: "project",
        entity_id: "p1",
        details: { name: "Vivienda unifamiliar" },
        created_at: "2026-12-15T10:00:00Z",
      },
      {
        id: "e2",
        project_id: "p1",
        actor: "local_user",
        action: "file.uploaded",
        entity_type: "file",
        entity_id: "f1",
        details: { filename: "fx01_rect_closed_m.dxf" },
        created_at: "2026-12-15T10:01:00Z",
      },
    ];
    const { calls } = installFetchMock({
      "GET /ai/status": () => ({ body: makeAIStatus() }),
      "GET /projects": () => ({
        body: { items: [makeProject()], total: 1, limit: 50, offset: 0 },
      }),
      ...projectHandlers("p1"),
      "GET /projects/p1/audit?limit=20&offset=0": () => ({
        body: { items: events, total: 3, limit: 20, offset: 0 },
      }),
      "GET /projects/p1/audit?limit=20&offset=2": () => ({
        body: {
          items: [
            {
              ...events[1],
              id: "e3",
              action: "dxf.analyzed",
              entity_type: "task",
              entity_id: "t1",
              details: { valid: 1, warnings: 0 },
            },
          ],
          total: 3,
          limit: 20,
          offset: 2,
        },
      }),
    });

    render(<App />);
    await screen.findAllByText("Vivienda unifamiliar");
    await user.click(screen.getByRole("tab", { name: "Auditoria" }));

    expect(
      await screen.findByText("project.created", { selector: "code.audit-item__action" }),
    ).toBeInTheDocument();
    expect(
      screen.getByText("file.uploaded", { selector: "code.audit-item__action" }),
    ).toBeInTheDocument();
    expect(screen.getByText(/name: Vivienda unifamiliar/)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Cargar mas eventos (2 de 3 eventos)" }));
    expect(
      await screen.findByText("dxf.analyzed", { selector: "code.audit-item__action" }),
    ).toBeInTheDocument();
    expect(calls.some((call) => call.path === "/projects/p1/audit?limit=20&offset=2")).toBe(true);
  });

  it("edita y archiva el proyecto seleccionado", async () => {
    const user = userEvent.setup();
    const project = makeProject();
    const updated = makeProject({
      name: "Vivienda ampliada",
      description: "Nueva descripcion",
      disciplines: ["ARQUITECTURA"],
    });
    let patchCount = 0;
    const { calls } = installFetchMock({
      "GET /ai/status": () => ({ body: makeAIStatus() }),
      "GET /projects": () => ({
        body: { items: [project], total: 1, limit: 50, offset: 0 },
      }),
      ...projectHandlers("p1"),
      "PATCH /projects/p1": (init) => {
        patchCount += 1;
        const body = init?.body ? (JSON.parse(String(init.body)) as Record<string, unknown>) : {};
        if (patchCount === 1) {
          expect(body).toEqual({
            name: "Vivienda ampliada",
            description: "Nueva descripcion",
            disciplines: ["ARQUITECTURA"],
          });
          return { body: updated };
        }
        expect(body).toEqual({ status: "archived" });
        return { body: { ...updated, status: "archived" } };
      },
    });

    render(<App />);
    await screen.findAllByText("Vivienda unifamiliar");

    await user.click(screen.getByRole("button", { name: "Editar" }));
    const nameInput = screen.getByLabelText("Nombre");
    await user.clear(nameInput);
    await user.type(nameInput, "Vivienda ampliada");
    const description = screen.getByLabelText("Descripcion");
    await user.clear(description);
    await user.type(description, "Nueva descripcion");
    const disciplines = screen.getByLabelText("Disciplinas (separadas por coma)");
    await user.clear(disciplines);
    await user.type(disciplines, "ARQUITECTURA");
    await user.click(screen.getByRole("button", { name: "Guardar cambios" }));

    expect(await screen.findByText("Proyecto actualizado")).toBeInTheDocument();
    expect(calls.some((call) => call.method === "PATCH" && call.path === "/projects/p1")).toBe(
      true,
    );

    await user.click(screen.getByRole("button", { name: "Archivar" }));
    expect((await screen.findAllByText("Archivado")).length).toBeGreaterThan(0);
    expect(patchCount).toBe(2);
  });

  it("elimina archivos, reportes y proyectos con confirmacion", async () => {
    const user = userEvent.setup();
    const confirmSpy = vi.spyOn(window, "confirm").mockReturnValue(true);
    const project = makeProject();
    const file = makeFile();
    const report = makeReport();
    const { calls } = installFetchMock({
      "GET /ai/status": () => ({ body: makeAIStatus() }),
      "GET /projects": () => ({
        body: { items: [project], total: 1, limit: 50, offset: 0 },
      }),
      ...projectHandlers("p1", { files: [file], reports: [report] }),
      "DELETE /files/f1": () => ({ status: 204 }),
      "DELETE /reports/r1": () => ({ status: 204 }),
      "DELETE /projects/p1": () => ({ status: 204 }),
    });

    render(<App />);
    await screen.findAllByText("Vivienda unifamiliar");
    await screen.findByText("fx01_rect_closed_m.dxf");

    await user.click(screen.getByRole("button", { name: "Eliminar fx01_rect_closed_m.dxf" }));
    expect(await screen.findByText("Archivo eliminado")).toBeInTheDocument();

    await user.click(screen.getByRole("tab", { name: /Reportes/ }));
    await screen.findByText(report.title);
    await user.click(screen.getByRole("button", { name: `Eliminar reporte ${report.title}` }));
    expect(await screen.findByText("Reporte eliminado")).toBeInTheDocument();

    await user.click(screen.getByRole("tab", { name: /Archivos y analisis/ }));
    await user.click(screen.getByRole("button", { name: "Eliminar proyecto" }));
    expect(await screen.findByText("Proyecto eliminado")).toBeInTheDocument();
    expect(calls.some((call) => call.method === "DELETE" && call.path === "/files/f1")).toBe(true);
    expect(calls.some((call) => call.method === "DELETE" && call.path === "/reports/r1")).toBe(
      true,
    );
    expect(calls.some((call) => call.method === "DELETE" && call.path === "/projects/p1")).toBe(
      true,
    );
    confirmSpy.mockRestore();
  });

  it("muestra el historial de versiones y carga una nueva version", async () => {
    const user = userEvent.setup();
    const initialFile = makeFile();
    const updatedFile = makeFile({
      filename: "fx03_arc_bulge_m.dxf",
      sha256: "b".repeat(64),
      version: 2,
    });
    const initialVersions = [makeFileVersion()];
    const replacedVersions = [
      makeFileVersion({
        id: "v2",
        version_number: 2,
        sha256: "b".repeat(64),
        is_current: true,
        previous_sha256: "a".repeat(64),
        hash_changed: true,
        created_at: "2026-12-16T09:00:00Z",
      }),
      makeFileVersion({ is_current: false }),
    ];
    let versions = initialVersions;
    let files = [initialFile];
    const { calls } = installFetchMock({
      "GET /ai/status": () => ({ body: makeAIStatus() }),
      "GET /projects": () => ({
        body: { items: [makeProject()], total: 1, limit: 50, offset: 0 },
      }),
      "GET /projects/p1/files": () => ({
        body: { items: files, total: files.length },
      }),
      "GET /projects/p1/tasks": () => ({
        body: { items: [], total: 0, limit: 20, offset: 0 },
      }),
      "GET /projects/p1/reports": () => ({
        body: { items: [], total: 0, limit: 20, offset: 0 },
      }),
      "GET /files/f1/versions": () => ({
        body: {
          items: versions,
          total: versions.length,
          current_version: versions[0].version_number,
        },
      }),
      "POST /files/f1/versions": () => {
        files = [updatedFile];
        versions = replacedVersions;
        return { status: 201, body: updatedFile };
      },
    });

    render(<App />);
    const fileButton = await screen.findByRole("button", {
      name: /^fx01_rect_closed_m\.dxf/,
    });
    await user.click(fileButton);

    expect(await screen.findByText("Version inicial")).toBeInTheDocument();
    expect(screen.getByText("Actual")).toBeInTheDocument();
    expect(screen.getByText(/SHA-256 aaaaaaaaaaaa.*local_user/)).toBeInTheDocument();

    const replacement = new File(["0\nSECTION\nEOF"], "fx03_arc_bulge_m.dxf", {
      type: "application/dxf",
    });
    fireEvent.change(screen.getByLabelText("Nueva version DXF"), {
      target: { files: [replacement] },
    });

    expect(await screen.findByText(/Hash distinto a la version anterior/)).toBeInTheDocument();
    expect(await screen.findByText("Nueva version cargada")).toBeInTheDocument();
    expect(screen.getByText(/ahora es la version 2/)).toBeInTheDocument();
    expect(screen.getByText("Anterior")).toBeInTheDocument();
    expect(calls.some((call) => call.method === "POST" && call.path === "/files/f1/versions")).toBe(
      true,
    );
    expect(calls.some((call) => call.method === "GET" && call.path === "/files/f1/versions")).toBe(
      true,
    );
  });

  it("filtra proyectos por texto y estado y limpia los filtros", async () => {
    const user = userEvent.setup();
    const active = makeProject();
    const archived = makeProject({
      id: "p2",
      name: "Centro comercial",
      description: "Encargo archivado",
      status: "archived",
    });
    const { calls } = installFetchMock({
      "GET /ai/status": () => ({ body: makeAIStatus() }),
      "GET /projects": (_init, url) => {
        const q = (url?.searchParams.get("q") ?? "").toLowerCase();
        const status = url?.searchParams.get("status") ?? "";
        const items = [active, archived].filter((project) => {
          const matchesStatus = !status || project.status === status;
          const matchesQuery =
            !q || `${project.name} ${project.description}`.toLowerCase().includes(q);
          return matchesStatus && matchesQuery;
        });
        return { body: { items, total: items.length, limit: 50, offset: 0 } };
      },
      ...projectHandlers("p1"),
      ...projectHandlers("p2"),
    });

    render(<App />);
    await screen.findAllByText("Vivienda unifamiliar");

    await user.selectOptions(screen.getByLabelText("Estado del proyecto"), "archived");
    expect(await screen.findByText("1 coincidencia")).toBeInTheDocument();
    expect(await screen.findByRole("heading", { name: "Centro comercial" })).toBeInTheDocument();
    expect(calls.some((call) => call.path === "/projects?limit=50&offset=0&status=archived")).toBe(
      true,
    );

    await user.type(screen.getByLabelText("Buscar proyectos"), "norte");
    await waitFor(() => {
      expect(
        calls.some((call) => call.path === "/projects?limit=50&offset=0&q=norte&status=archived"),
      ).toBe(true);
    });
    expect(
      await screen.findByText("No hay proyectos que coincidan con el filtro."),
    ).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Limpiar filtros" }));
    await waitFor(() => {
      expect(calls.some((call) => call.path === "/projects?limit=50&offset=0")).toBe(true);
    });
    expect(
      await screen.findByRole("heading", { name: "Vivienda unifamiliar" }),
    ).toBeInTheDocument();
    expect(screen.getByLabelText("Buscar proyectos")).toHaveValue("");
    expect(screen.getByLabelText("Estado del proyecto")).toHaveValue("");
  });

  it("filtra archivos, analisis, reportes y auditoria con controles accesibles", async () => {
    const user = userEvent.setup();
    const baseFile = makeFile();
    const otherFile = makeFile({ id: "f2", filename: "planta_alta.dxf" });
    const task = makeTask();
    const report = makeReport();
    const auditEvent = {
      id: "e1",
      project_id: "p1",
      actor: "local_user",
      action: "project.created",
      entity_type: "project",
      entity_id: "p1",
      details: { name: "Vivienda unifamiliar" },
      created_at: "2026-12-15T10:00:00Z",
    };
    const emptyPage = { items: [], total: 0, limit: 20, offset: 0 };
    const { calls } = installFetchMock({
      "GET /ai/status": () => ({ body: makeAIStatus() }),
      "GET /projects": () => ({
        body: { items: [makeProject()], total: 1, limit: 50, offset: 0 },
      }),
      "GET /projects/p1/files": () => ({
        body: { items: [baseFile, otherFile], total: 2 },
      }),
      "GET /projects/p1/tasks": (_init, url) => {
        const params = url?.searchParams;
        if (params?.has("status") || params?.has("created_from") || params?.has("created_to")) {
          return { body: emptyPage };
        }
        return { body: { items: [task], total: 1, limit: 20, offset: 0 } };
      },
      "GET /projects/p1/reports": (_init, url) => {
        const params = url?.searchParams;
        if (params?.has("q") || params?.has("created_from") || params?.has("created_to")) {
          return { body: emptyPage };
        }
        return { body: { items: [report], total: 1, limit: 20, offset: 0 } };
      },
      "GET /projects/p1/audit": (_init, url) => {
        const params = url?.searchParams;
        if (params?.has("action") || params?.has("created_from") || params?.has("created_to")) {
          return { body: emptyPage };
        }
        return { body: { items: [auditEvent], total: 1, limit: 20, offset: 0 } };
      },
    });

    render(<App />);
    await screen.findByText(baseFile.filename);

    await user.type(screen.getByLabelText("Buscar archivos"), "planta");
    await waitFor(() => expect(screen.queryByText(baseFile.filename)).not.toBeInTheDocument());
    expect(screen.getByText(otherFile.filename)).toBeInTheDocument();
    expect(screen.getByText("(1 de 2)")).toBeInTheDocument();

    await user.clear(screen.getByLabelText("Buscar archivos"));
    await user.type(screen.getByLabelText("Buscar archivos"), "inexistente");
    expect(
      await screen.findByText("No hay archivos que coincidan con la busqueda."),
    ).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Limpiar busqueda" }));
    expect(await screen.findByText(baseFile.filename)).toBeInTheDocument();

    await user.selectOptions(screen.getByLabelText("Estado del analisis"), "failed");
    fireEvent.change(screen.getByLabelText("Analisis desde"), { target: { value: "2026-01-01" } });
    fireEvent.change(screen.getByLabelText("Analisis hasta"), { target: { value: "2026-01-31" } });
    expect(
      await screen.findByText("No hay analisis que coincidan con los filtros."),
    ).toBeInTheDocument();
    expect(
      calls.some(
        (call) =>
          call.path ===
          "/projects/p1/tasks?limit=20&offset=0&status=failed&created_from=2026-01-01&created_to=2026-01-31",
      ),
    ).toBe(true);
    await user.click(screen.getByRole("button", { name: "Limpiar filtros" }));
    expect(await screen.findByText("Completado")).toBeInTheDocument();

    await user.click(screen.getByRole("tab", { name: /Reportes/ }));
    await screen.findByText(report.title);
    await user.type(screen.getByLabelText("Buscar reportes"), "final");
    await waitFor(() => {
      expect(
        calls.some((call) => call.path === "/projects/p1/reports?limit=20&offset=0&q=final"),
      ).toBe(true);
    });
    fireEvent.change(screen.getByLabelText("Reportes desde"), { target: { value: "2026-02-01" } });
    fireEvent.change(screen.getByLabelText("Reportes hasta"), { target: { value: "2026-02-28" } });
    expect(
      await screen.findByText("No hay reportes que coincidan con los filtros."),
    ).toBeInTheDocument();
    expect(
      calls.some(
        (call) =>
          call.path ===
          "/projects/p1/reports?limit=20&offset=0&q=final&created_from=2026-02-01&created_to=2026-02-28",
      ),
    ).toBe(true);
    await user.click(screen.getByRole("button", { name: "Limpiar filtros" }));
    expect(await screen.findByText(report.title)).toBeInTheDocument();

    await user.click(screen.getByRole("tab", { name: "Auditoria" }));
    expect(
      await screen.findByText("project.created", { selector: "code.audit-item__action" }),
    ).toBeInTheDocument();
    await user.selectOptions(screen.getByLabelText("Accion de auditoria"), "project.created");
    fireEvent.change(screen.getByLabelText("Auditoria desde"), {
      target: { value: "2026-04-01" },
    });
    fireEvent.change(screen.getByLabelText("Auditoria hasta"), { target: { value: "2026-04-30" } });
    expect(
      await screen.findByText("No hay eventos que coincidan con los filtros."),
    ).toBeInTheDocument();
    expect(
      calls.some(
        (call) =>
          call.path ===
          "/projects/p1/audit?limit=20&offset=0&action=project.created&created_from=2026-04-01&created_to=2026-04-30",
      ),
    ).toBe(true);
  });

  it("carga un DXF por arrastrar y soltar y rechaza extensiones no validas", async () => {
    const uploaded = makeFile();
    const analysis = makeAnalysis();
    const task = makeTask();
    const report = makeReport();
    const files: unknown[] = [];
    const tasks: unknown[] = [];
    const reports: unknown[] = [];

    const { calls } = installFetchMock({
      "GET /ai/status": () => ({ body: makeAIStatus() }),
      "GET /projects": () => ({
        body: { items: [makeProject()], total: 1, limit: 50, offset: 0 },
      }),
      "GET /projects/p1/files": () => ({ body: { items: files, total: files.length } }),
      "GET /projects/p1/tasks": () => ({
        body: { items: tasks, total: tasks.length, limit: 20, offset: 0 },
      }),
      "GET /projects/p1/reports": () => ({
        body: { items: reports, total: reports.length, limit: 20, offset: 0 },
      }),
      "POST /projects/p1/files": () => {
        files.push(uploaded);
        return { status: 201, body: uploaded };
      },
      "POST /files/f1/analyze": () => {
        tasks.unshift(task);
        reports.unshift(report);
        return { status: 201, body: analysis };
      },
      "GET /tasks/t1/geometry": () => ({ body: makeGeometryPreview() }),
    });

    render(<App />);
    await screen.findAllByText("Vivienda unifamiliar");

    const uploadRegion = screen.getByRole("region", { name: "Cargar archivo DXF" });
    fireEvent.dragEnter(uploadRegion);
    expect(screen.getByRole("status")).toHaveTextContent("Suelte el archivo .dxf para cargarlo");
    fireEvent.dragLeave(uploadRegion);

    const invalid = new File(["texto"], "notas.txt", { type: "text/plain" });
    fireEvent.drop(uploadRegion, { dataTransfer: { files: [invalid] } });
    expect(await screen.findByText("Solo se aceptan archivos .dxf en ASCII.")).toBeInTheDocument();
    expect(calls.some((call) => call.method === "POST" && call.path === "/projects/p1/files")).toBe(
      false,
    );

    const valid = new File(["0\nSECTION\nEOF"], "fx01_rect_closed_m.dxf", {
      type: "application/dxf",
    });
    fireEvent.drop(uploadRegion, { dataTransfer: { files: [valid] } });

    expect(await screen.findByText("Resultado del analisis")).toBeInTheDocument();
    expect(calls.some((call) => call.method === "POST" && call.path === "/projects/p1/files")).toBe(
      true,
    );
  });

  it("guia la instalacion de Ollama con comandos copiables y enlace de descarga", async () => {
    const user = userEvent.setup();
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", {
      value: { writeText },
      configurable: true,
    });
    installFetchMock({
      "GET /ai/status": () => ({
        body: makeAIStatus({ available: false, model_available: false, error: "sin conexion" }),
      }),
      "GET /projects": () => ({
        body: { items: [makeProject()], total: 1, limit: 50, offset: 0 },
      }),
      ...projectHandlers("p1"),
      "GET /projects/p1/chat/history": () => ({
        body: { items: [], total: 0, limit: 100, conversation_id: null },
      }),
    });

    render(<App />);
    await screen.findAllByText("Vivienda unifamiliar");
    await user.click(screen.getByRole("tab", { name: /Asistente/ }));

    expect(await screen.findByText("Ollama no esta listo")).toBeInTheDocument();
    expect(screen.getByText("ollama serve", { selector: "code" })).toBeInTheDocument();
    expect(screen.getByText("ollama pull qwen3.5:4b", { selector: "code" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Descargar Ollama" })).toHaveAttribute(
      "href",
      "https://ollama.com/download",
    );

    await user.click(screen.getByRole("button", { name: "Copiar comandos" }));

    expect(writeText).toHaveBeenCalledWith("ollama serve\nollama pull qwen3.5:4b");
    expect(await screen.findByRole("button", { name: "Comandos copiados" })).toBeInTheDocument();
  });

  it("copia un diagnostico tecnico para soporte desde la cabecera", async () => {
    const user = userEvent.setup();
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", {
      value: { writeText },
      configurable: true,
    });
    installFetchMock({
      "GET /ai/status": () => ({ body: makeAIStatus() }),
      "GET /projects": () => ({
        body: { items: [makeProject()], total: 1, limit: 50, offset: 0 },
      }),
      ...projectHandlers("p1", { files: [makeFile()], tasks: [makeTask()] }),
    });

    render(<App />);
    await screen.findAllByText("Vivienda unifamiliar");
    await user.click(screen.getByRole("button", { name: "Copiar diagnostico" }));

    expect(writeText).toHaveBeenCalledTimes(1);
    const text = String(writeText.mock.calls[0][0]);
    expect(text).toContain("ARQ-AI - diagnostico de interfaz");
    expect(text).toContain("proyecto: Vivienda unifamiliar (p1)");
    expect(text).toContain("ia: local/qwen3.5:4b");
    expect(text).toContain("disponible=true");
    expect(await screen.findByRole("button", { name: "Diagnostico copiado" })).toBeInTheDocument();
  });

  it("crea y abre el proyecto de ejemplo FX-01 desde la pantalla inicial", async () => {
    const user = userEvent.setup();
    const demoProject = makeProject({
      id: "demo-1",
      name: "Proyecto de ejemplo (FX-01)",
      description: "Proyecto de demostracion con un rectangulo cerrado de 5 x 4 m.",
      disciplines: ["ARQUITECTURA"],
    });
    const demoFile = makeFile({
      id: "demo-f1",
      project_id: "demo-1",
      filename: "fx01_rect_closed_m.dxf",
    });
    const demoAnalysis = makeAnalysis({
      task_id: "demo-t1",
      project_id: "demo-1",
      file_id: "demo-f1",
      status: "completed",
      warnings: [],
      summary: {
        detected: 1,
        valid: 1,
        open: 0,
        invalid: 0,
        warnings: 0,
        entities_total: 1,
        layers: 2,
        texts: 0,
        blocks_definitions: 0,
        block_inserts: 0,
      },
    });
    const { calls } = installFetchMock({
      "GET /ai/status": () => ({ body: makeAIStatus() }),
      "GET /projects": () => ({ body: emptyList }),
      "POST /projects/demo": () => ({
        status: 201,
        body: { project: demoProject, file: demoFile, task: demoAnalysis, reused: false },
      }),
      "GET /tasks/demo-t1": () => ({ body: demoAnalysis }),
      "GET /tasks/demo-t1/geometry": () => ({
        body: makeGeometryPreview({ task_id: "demo-t1", file_id: "demo-f1" }),
      }),
      ...projectHandlers("demo-1", {
        files: [demoFile],
        tasks: [makeTask({ task_id: "demo-t1", project_id: "demo-1", file_id: "demo-f1" })],
      }),
    });

    render(<App />);
    await screen.findByText("Comience con un proyecto");
    await user.click(screen.getByRole("button", { name: "Crear proyecto de ejemplo (FX-01)" }));

    expect((await screen.findAllByText("Proyecto de ejemplo (FX-01)")).length).toBeGreaterThan(0);
    expect(await screen.findByText("Proyecto de ejemplo listo")).toBeInTheDocument();
    expect(await screen.findByText("Resultado del analisis")).toBeInTheDocument();
    expect(screen.getAllByText("20 m²").length).toBeGreaterThan(0);
    expect(screen.getAllByText("18 m").length).toBeGreaterThan(0);
    expect(calls.some((call) => call.method === "POST" && call.path === "/projects/demo")).toBe(
      true,
    );
  });

  it("muestra un aviso si falla la creacion del proyecto de ejemplo", async () => {
    const user = userEvent.setup();
    installFetchMock({
      "GET /ai/status": () => ({ body: makeAIStatus() }),
      "GET /projects": () => ({ body: emptyList }),
      "POST /projects/demo": () => ({
        status: 404,
        body: {
          error: {
            code: "not_found",
            message: "No se encontro el plano DXF de ejemplo (FX-01)",
          },
        },
      }),
    });

    render(<App />);
    await screen.findByText("Comience con un proyecto");
    await user.click(screen.getByRole("button", { name: "Crear proyecto de ejemplo (FX-01)" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "No se encontro el plano DXF de ejemplo (FX-01)",
    );
  });
});
