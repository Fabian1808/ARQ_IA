# ADR-0011: Auditoria de accesibilidad automatizada con axe en E2E

- **Estado:** Aceptado
- **Fecha:** 2026-12-17
- **Responsable:** Propietario del proyecto ARQ-AI
- **Referencias:** `docs/audit/2026-12-15-product-and-engineering-audit.md` (P1-10), `docs/development/FRONTEND.md`

## Contexto

La interfaz ya tenia pestanas ARIA con navegacion por teclado y pruebas Vitest de foco, pero la auditoria P1-10 pedia automatizar la revision de accesibilidad. Las pruebas con jsdom no calculan contraste de color real ni estilos aplicados, por lo que no bastan para detectar violaciones WCAG visuales.

## Decision

1. **axe en el flujo E2E.** `@axe-core/playwright` se ejecuta dentro de `apps/frontend/e2e/flow.spec.ts` contra el build real servido por FastAPI y Chrome/Chromium. Se escanean cuatro estados: inicio, workspace con analisis, pestana Reportes y pestana Asistente, usando las etiquetas `wcag2a`, `wcag2aa`, `wcag21a` y `wcag21aa`. Cualquier violacion hace fallar la prueba con el detalle de nodos afectados.
2. **Navegacion por teclado en navegador real.** El mismo E2E enfoca la pestana activa, pulsa `ArrowRight`, `End` y `Home`, y verifica `aria-selected` y el foco en la pestana correspondiente.
3. **Foco visible.** `src/styles.css` agrega una regla global `:focus-visible` con anillo `--accent` y una variante clara sobre la cabecera oscura.
4. **Correccion detectada.** El primer escaneo encontro contraste insuficiente en `.pill--warning` (4.28:1 frente a 4.5:1). Se oscurecio `--warning` de `#9a6a09` a `#7f5600`.

## Consecuencias

- **Positivas:** las regresiones de accesibilidad (contraste, nombres accesibles, roles ARIA, estructura) se detectan en cada ejecucion E2E local y en CI; la navegacion por teclado queda cubierta en un navegador real.
- **Negativas y limites:** axe cubre reglas automatizables y no reemplaza una revision manual con lector de pantalla ni pruebas con usuarios; la auditoria depende de Chrome/Chromium y agrega una dependencia de desarrollo (`@axe-core/playwright`); no se auditan estados de error o chat en vivo que requieren Ollama.
- **Compatibilidad:** no cambia el contrato HTTP ni el comportamiento funcional; solo se ajusta un color de advertencia y se agrega estilo de foco.
- **Pruebas:** `npm run test:e2e` (1 flujo Playwright con 4 escaneos axe y navegacion por teclado), `npm test` (17 pruebas Vitest) y `npm run build` con presupuesto de bundle.

## Alternativas consideradas

- **Solo `jest-axe` en Vitest/jsdom:** rapido pero no evalua contraste ni CSS real; se prefiere axe sobre el navegador en el E2E existente.
- **`eslint-plugin-jsx-a11y`:** detecta problemas estaticos, pero no contraste ni ARIA renderizado; puede sumarse mas adelante como complemento.
- **Revisar accesibilidad manualmente:** no previene regresiones; se mantiene como recomendacion complementaria.
