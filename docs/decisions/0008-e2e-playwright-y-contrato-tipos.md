# ADR-0008: E2E con Playwright y prueba de contrato de tipos

- **Estado:** Aceptado
- **Fecha:** 2026-12-17
- **Responsable:** Propietario del proyecto ARQ-AI
- **Referencias:** `docs/audit/2026-12-15-product-and-engineering-audit.md` (P1-3, P1-4), `docs/audit/2026-12-16-robustness-pass.md`

## Contexto

Las pruebas frontend con Vitest usan `fetch` falso y no ejercitan el flujo real navegador + API + base de datos + almacenamiento + reportes. La auditoria P1-4 pide E2E automatizado contra el build, con SQLite temporal y proveedor falso; P1-3 pide evitar que los contratos TypeScript mantenidos a mano se desincronicen de los esquemas Pydantic.

## Decision

1. **Playwright con build real.** `apps/frontend/e2e/flow.spec.ts` ejecuta el flujo de aceptacion: crear proyecto, cargar `fx01_rect_closed_m.dxf`, esperar el analisis asincrono, verificar 20 m² / 18 m y sin advertencias, descargar el reporte XLSX, recargar y recuperar la actividad y el resultado. Se ejecuta con `npm run test:e2e` (compila con `npm run build` y lanza `playwright test`).
2. **Servidor aislado.** `scripts/e2e_server.py` crea un directorio temporal con SQLite y almacenamiento propios, aplica `alembic upgrade head`, fuerza `AI_ENABLED=false` y levanta uvicorn en loopback sirviendo el build en `/app/`. Las variables de entorno tienen prioridad sobre `.env`; no se toca `data/` ni configuracion local. `apps/frontend/e2e/start-server.mjs` localiza Python (`.venv` o `ARQAI_PYTHON`) y arranca el servidor para el `webServer` de Playwright.
3. **Navegador.** En local se puede usar Chrome instalado con `ARQAI_E2E_CHANNEL=chrome`; en CI el workflow instala Chromium con `npx playwright install --with-deps chromium`. El puerto por defecto es `8010` y se puede cambiar con `ARQAI_E2E_PORT`.
4. **Prueba de contrato sin generacion obligatoria.** `apps/backend/tests/test_frontend_contract.py` lee `apps/frontend/src/types.ts` y verifica que cada campo de los esquemas Pydantic usados por la UI exista en la interfaz TypeScript correspondiente; tambien comprueba en OpenAPI que `POST /files/{file_id}/analyze` responde `202`, que existe `POST /tasks/{task_id}/cancel` y que `TaskResponse` incluye `progress` y `status`. Se ejecuta en `pytest` y CI sin dependencias nuevas.
5. **CI y verificacion local.** El workflow agrega un job `e2e` (Python 3.13, Node 22, Chromium y `npm run test:e2e`). `scripts/check.ps1` incorpora el interruptor opcional `-WithE2E` para no obligar a descargar navegadores en cada verificacion local.

## Consecuencias

- **Positivas:** el flujo critico se valida en un navegador real contra el backend, las migraciones y el build; los cambios de contrato Pydantic/TypeScript se detectan en `pytest`; CI cubre backend, frontend, build y E2E.
- **Negativas y limites:** Playwright agrega una dependencia de desarrollo y requiere un navegador (Chrome local o Chromium en CI); la prueba E2E es un flujo de humo y no reemplaza la matriz de pruebas deterministas; no cubre Ollama real (el servidor E2E lo deshabilita) ni PostgreSQL.
- **Compatibilidad:** no cambia el contrato HTTP ni el build; `npm test` sigue siendo Vitest y `npm run test:e2e` es el comando nuevo.
- **Pruebas:** `apps/backend/tests/test_frontend_contract.py`, `apps/frontend/e2e/flow.spec.ts`, `apps/frontend/playwright.config.ts` y `scripts/e2e_server.py`.

## Alternativas consideradas

- **Generar `types.ts` desde OpenAPI con una herramienta externa:** agrega una dependencia y un paso de generacion en CI; la prueba de contrato cubre el riesgo de deriva con menor costo y se puede migrar a generacion cuando el contrato crezca.
- **Probar con Vite dev en lugar del build:** no valida el montaje `/app/`, las rutas relativas ni el mismo origen; se prefiere el build servido por FastAPI.
- **Usar la base `data/` real en E2E:** arriesga datos del usuario y vuelve las pruebas no deterministas; se aisla en un directorio temporal.
