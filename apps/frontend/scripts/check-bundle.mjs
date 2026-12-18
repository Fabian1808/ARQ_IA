import { readdirSync, readFileSync, statSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { gzipSync } from "node:zlib";

const here = path.dirname(fileURLToPath(import.meta.url));
const assetsDir = path.resolve(here, "..", "dist", "assets");

// Presupuesto en kilobytes (gzip) para el bundle de produccion.
const BUDGETS = {
  js: 150,
  css: 30,
};

function formatKb(bytes) {
  return `${(bytes / 1024).toFixed(2)} kB`;
}

let entries;
try {
  entries = readdirSync(assetsDir);
} catch {
  console.error(`No se encontro ${assetsDir}. Ejecute primero "npm run build" o "vite build".`);
  process.exit(1);
}

const totals = { js: { raw: 0, gzip: 0, files: 0 }, css: { raw: 0, gzip: 0, files: 0 } };
for (const name of entries) {
  const filePath = path.join(assetsDir, name);
  if (!statSync(filePath).isFile()) {
    continue;
  }
  const extension = path.extname(name).slice(1);
  if (extension !== "js" && extension !== "css") {
    continue;
  }
  const content = readFileSync(filePath);
  totals[extension].raw += content.byteLength;
  totals[extension].gzip += gzipSync(content).byteLength;
  totals[extension].files += 1;
}

if (totals.js.files === 0) {
  console.error("No se encontraron assets JavaScript en dist/assets.");
  process.exit(1);
}

let failed = false;
for (const kind of ["js", "css"]) {
  const { raw, gzip, files } = totals[kind];
  const limit = BUDGETS[kind] * 1024;
  const status = gzip <= limit ? "OK" : "EXCEDE";
  console.log(
    `Bundle ${kind.toUpperCase()}: ${files} archivo(s), ${formatKb(raw)} sin comprimir, ` +
      `${formatKb(gzip)} gzip (presupuesto ${BUDGETS[kind]} kB) -> ${status}`,
  );
  if (gzip > limit) {
    failed = true;
  }
}

if (failed) {
  console.error("El bundle supera el presupuesto configurado en scripts/check-bundle.mjs.");
  process.exit(1);
}
