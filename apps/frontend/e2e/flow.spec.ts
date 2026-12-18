import { expect, test } from "@playwright/test";

const FIXTURE = "../../tests/fixtures/dxf/fx01_rect_closed_m.dxf";

test("crea proyecto, analiza FX-01, descarga reporte y conserva actividad", async ({ page }) => {
  const projectName = `E2E FX-01 ${Date.now()}`;

  await page.goto("/app/");
  await expect(page.getByRole("heading", { name: "ARQ-AI" })).toBeVisible();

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
});
