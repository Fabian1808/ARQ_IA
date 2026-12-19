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
  await expectNoAxeViolations(page, "inicio");

  await page.getByRole("button", { name: "Nuevo proyecto" }).click();
  await page.getByLabel("Nombre").fill(projectName);
  await page.getByLabel("Descripcion").fill("Proyecto creado por la prueba E2E");
  await page.getByRole("button", { name: "Crear proyecto" }).click();

  await expect(page.getByRole("heading", { name: projectName })).toBeVisible();

  await page.getByLabel("Archivo DXF", { exact: true }).setInputFiles(FIXTURE);

  await expect(page.getByRole("heading", { name: "Resultado del analisis" })).toBeVisible({
    timeout: 30_000,
  });
  await expect(page.getByText("20 m²").first()).toBeVisible();
  await expect(page.getByText("18 m").first()).toBeVisible();
  await expect(page.getByText("Sin advertencias para este analisis.")).toBeVisible();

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
});
