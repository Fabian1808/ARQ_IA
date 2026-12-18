# ADR-0010: Lint, formato y presupuesto de bundle en el frontend

- **Estado:** Aceptado
- **Fecha:** 2026-12-17
- **Responsable:** Propietario del proyecto ARQ-AI
- **Referencias:** `docs/audit/2026-12-15-product-and-engineering-audit.md` (P1-6), `docs/development/FRONTEND.md`

## Contexto

El frontend solo se validaba con `tsc --noEmit`, Vitest y Vite. La auditoria P1-6 senala la ausencia de lint/formato y de un limite al crecimiento del bundle, lo que permite que errores de hooks, imports sin uso o dependencias pesadas pasen inadvertidos.

## Decision

1. **ESLint 10 con flat config.** `apps/frontend/eslint.config.js` combina `@eslint/js`, `typescript-eslint`, `eslint-plugin-react-hooks` (reglas recomendadas, incluida `set-state-in-effect`) y `eslint-plugin-react-refresh` (config `vite`). Se ignoran `dist`, `node_modules`, reportes de Playwright y cobertura. `npm run lint` falla ante cualquier error.
   - La unica excepcion es el efecto de `App.tsx` que reinicia el estado de la vista al cambiar de proyecto; el bloque esta marcado con un `eslint-disable`/`eslint-enable` acotado y comentado. Se corrigio un `no-useless-assignment` real en `api.ts`.
2. **Prettier 3.** `.prettierrc.json` fija `printWidth: 100`, punto y coma, comillas dobles y coma final; `.prettierignore` excluye `dist`, `node_modules`, reportes y `package-lock.json`. `npm run format` escribe y `npm run format:check` verifica sin modificar.
3. **Presupuesto de bundle.** `apps/frontend/scripts/check-bundle.mjs` lee `dist/assets`, suma el tamano gzip de JS y CSS y falla si se supera **150 kB JS** o **30 kB CSS**. Se ejecuta al final de `npm run build` (por lo que tambien lo aplican CI, `scripts/check.ps1` y `npm run test:e2e`) y puede ejecutarse solo con `npm run bundle:check`.
4. **Integracion.** CI (`.github/workflows/ci.yml`) y `scripts/check.ps1` ejecutan `lint` y `format:check` antes de typecheck, pruebas y build.

## Consecuencias

- **Positivas:** errores de hooks y restricciones de Fast Refresh se detectan antes del commit; el estilo es uniforme; el bundle no crece sin control y el presupuesto se valida en cada build.
- **Negativas y limites:** ESLint y Prettier agregan dependencias de desarrollo; el primer formateo reescribio varios archivos de `src/` (solo formato); el presupuesto mide gzip total de `dist/assets` y no analiza el contenido de cada chunk ni imagenes; no se agrego regla de accesibilidad en ESLint (pendiente axe en P1-10).
- **Compatibilidad:** no cambia el contrato HTTP ni el comportamiento de la interfaz; las pruebas Vitest y Playwright siguen en verde.
- **Pruebas:** `npm run lint`, `npm run format:check`, `npm test`, `npm run build` (incluye presupuesto), `npm run test:e2e` y `apps/backend/tests/test_frontend_contract.py`.

## Alternativas consideradas

- **Solo `tsc`:** no detecta reglas de hooks ni estilo; se mantiene como verificacion de tipos.
- **Biome en lugar de ESLint + Prettier:** reduce dependencias, pero el ecosistema React/TypeScript y la auditoria pedian ESLint flat + Prettier; se puede evaluar mas adelante.
- **Presupuesto como advertencia:** no impide regresiones; se prefiere fallo de build con un margen amplio sobre el tamano actual.
