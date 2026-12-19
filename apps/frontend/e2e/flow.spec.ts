import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "@playwright/test";

const FIXTURE = "../../tests/fixtures/dxf/fx01_rect_closed_m.dxf";

async function expectNoAxeViolations(page: Page, context: string): Promise<void> {
  const results = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  const summary = results.violations
    .map((violation) => `${violation.id} (${violation.nodes.length} nodos)`)
    .join(", ");
  expect(results.violations, `Violaciones axe en ${context}: ${summary}`).toEqual([]);
}

test("crea proyecto, analiza FX-01, descarga reporte y conserva actividad", async ({ page }) => {
  const projectName = `E2E FX-01 ${Date.now()}`;

  await page.goto("/app/");
  await expect(page.getByRole("heading", { name: "ARQ-AI" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Copiar diagnostico" })).toBeVisible();
  await expectNoAxeViolations(page, "inicio");

  await page.getByRole("button", { name: "Nuevo proyecto" }).click();
  await page.getByLabel("Nombre").fill(projectName);
  await page.getByLabel("Descripcion").fill("Proyecto creado por la prueba E2E");
  await page.getByRole("button", { name: "Crear proyecto" }).click();

  await expect(page.getByRole("heading", { name: projectName })).toBeVisible();

  const sidebar = page.getByRole("complementary", { name: "Proyectos" });
  await sidebar.getByLabel("Buscar proyectos").fill(projectName);
  await expect(sidebar.getByText("1 coincidencia")).toBeVisible();
  await sidebar.getByRole("button", { name: "Limpiar filtros" }).click();
  await expect(sidebar.getByLabel("Buscar proyectos")).toHaveValue("");

  await page.getByLabel("Archivo DXF", { exact: true }).setInputFiles(FIXTURE);

  await expect(page.getByRole("heading", { name: "Resultado del analisis" })).toBeVisible({
    timeout: 30_000,
  });
  await expect(page.getByText("20 m²").first()).toBeVisible();
  await expect(page.getByText("18 m").first()).toBeVisible();
  await expect(page.getByText("Sin advertencias para este analisis.")).toBeVisible();

  // Ayuda en contexto: glosario de lectura del resultado.
  await page.getByText("Como leer este resultado").click();
  await expect(page.locator(".analysis-help")).toContainText("area util");

  // Visor 2D de solo lectura: contornos, capas y handles.
  await expect(page.getByRole("heading", { name: "Vista previa geometrica" })).toBeVisible();
  await expect(
    page.getByRole("img", { name: /Vista previa geometrica de fx01_rect_closed_m\.dxf/ }),
  ).toBeVisible();
  const layerToggle = page.getByRole("checkbox", { name: /MUROS/ });
  await layerToggle.uncheck();
  await expect(page.getByText(/Todas las capas estan ocultas/)).toBeVisible();
  await layerToggle.check();
  await expect(
    page.getByRole("img", { name: /Vista previa geometrica de fx01_rect_closed_m\.dxf/ }),
  ).toBeVisible();
  await expectNoAxeViolations(page, "workspace con analisis");

  // Versionado: se agrega una nueva version sin sobrescribir el original.
  await page
    .getByLabel("Nueva version DXF", { exact: true })
    .setInputFiles("../../tests/fixtures/dxf/fx03_arc_bulge_m.dxf");
  await expect(page.getByText("Hash distinto a la version anterior")).toBeVisible();
  await expect(page.getByText("Actual", { exact: true })).toBeVisible();
  await expect(page.getByText("Anterior", { exact: true })).toBeVisible();
  await expectNoAxeViolations(page, "workspace con versiones");

  const downloadPromise = page.waitForEvent("download");
  await page.getByRole("link", { name: "XLSX" }).first().click();
  const download = await downloadPromise;
  expect(download.suggestedFilename()).toMatch(/\.xlsx$/);

  await page.reload();
  await expect(page.getByRole("heading", { name: projectName })).toBeVisible();
  await page
    .getByRole("button", { name: /Completado/ })
    .first()
    .click();
  await expect(page.getByRole("heading", { name: "Resultado del analisis" })).toBeVisible();
  await expect(page.getByText("20 m²").first()).toBeVisible();

  // Busqueda y filtros del workspace.
  const fileSearch = page.getByLabel("Buscar archivos");
  await fileSearch.fill("fx03");
  await expect(page.getByRole("button", { name: /^fx03_arc_bulge_m\.dxf/ })).toBeVisible();
  await fileSearch.fill("inexistente");
  await expect(page.getByText("No hay archivos que coincidan con la busqueda.")).toBeVisible();
  await page.getByRole("button", { name: "Limpiar busqueda" }).click();
  await expect(page.getByRole("button", { name: /^fx03_arc_bulge_m\.dxf/ })).toBeVisible();
  await page.getByLabel("Estado del analisis").selectOption("failed");
  await expect(page.getByText("No hay analisis que coincidan con los filtros.")).toBeVisible();
  await page.getByRole("button", { name: "Limpiar filtros" }).click();
  await expect(page.getByRole("button", { name: /Completado/ }).first()).toBeVisible();

  // Navegacion por teclado del tablist: flechas, Home y End.
  const workspaceTab = page.getByRole("tab", { name: "Archivos y analisis" });
  await workspaceTab.focus();
  await page.keyboard.press("ArrowRight");
  const reportsTab = page.getByRole("tab", { name: /Reportes/ });
  await expect(reportsTab).toHaveAttribute("aria-selected", "true");
  await expect(reportsTab).toBeFocused();
  await expectNoAxeViolations(page, "pestana Reportes");

  await page.keyboard.press("ArrowRight");
  const auditTab = page.getByRole("tab", { name: "Auditoria" });
  await expect(auditTab).toHaveAttribute("aria-selected", "true");
  await expect(auditTab).toBeFocused();
  await expect(page.getByRole("heading", { name: /Registro de auditoria/ })).toBeVisible();
  await expectNoAxeViolations(page, "pestana Auditoria");

  await page.keyboard.press("End");
  const assistantTab = page.getByRole("tab", { name: "Asistente" });
  await expect(assistantTab).toHaveAttribute("aria-selected", "true");
  await expect(assistantTab).toBeFocused();
  await expectNoAxeViolations(page, "pestana Asistente");

  await page.keyboard.press("Home");
  await expect(workspaceTab).toHaveAttribute("aria-selected", "true");
  await expect(workspaceTab).toBeFocused();

  // Filtros de reportes y auditoria contra el backend.
  await page.getByRole("tab", { name: /Reportes/ }).click();
  await page.getByLabel("Reportes desde").fill("2020-01-01");
  await expect(page.locator(".report-card").first()).toBeVisible();
  await page.getByLabel("Buscar reportes").fill("inexistente");
  await expect(page.getByText("No hay reportes que coincidan con los filtros.")).toBeVisible();
  await expectNoAxeViolations(page, "reportes filtrados sin resultados");
  await page.getByRole("button", { name: "Limpiar filtros" }).click();
  await expect(page.locator(".report-card").first()).toBeVisible();

  await page.getByRole("tab", { name: "Auditoria" }).click();
  await page.getByLabel("Auditoria desde").fill("2020-01-01");
  await page.getByLabel("Accion de auditoria").selectOption("dxf.analyzed");
  await expect(
    page.locator("code.audit-item__action", { hasText: "dxf.analyzed" }).first(),
  ).toBeVisible();
  await page.getByLabel("Accion de auditoria").selectOption("assistant.chat");
  await expect(page.getByText("No hay eventos que coincidan con los filtros.")).toBeVisible();
  await page.getByRole("button", { name: "Limpiar filtros" }).click();
  await expect(
    page.locator("code.audit-item__action", { hasText: "project.created" }).first(),
  ).toBeVisible();
  await expectNoAxeViolations(page, "auditoria con filtros");
});
