# Avance de auditoria - refuerzo de robustez y acceso local

**Fecha:** 2026-12-16
**Base de partida:** `7d85cae` (auditoria del 2026-12-15)
**Alcance:** backend, paquetes, frontend, pruebas, CI y documentacion. No se modificaron fixtures DXF, `data/`, `.env` ni secretos.

## 1. Resumen

En esta pasada se cerraron los riesgos operativos de mayor impacto de la auditoria del 2026-12-15 sin cambiar las reglas del dominio: la geometria sigue calculandose con codigo determinista, las unidades siguen viniendo de `$INSUNITS` y el asistente solo recibe resumenes verificados.

Resultado verificado: **79 pruebas backend aprobadas** (mas 1 opt-in de Ollama omitida), **15 pruebas frontend aprobadas**, `ruff check .`, `mypy .`, `tsc --noEmit` y `npm run build` en verde. Se agrego CI para repetir esta verificacion en cada push/PR.

## 2. Hallazgos atendidos

| ID | Hallazgo | Estado | Evidencia |
| --- | --- | --- | --- |
| P0-1 | Sin integracion continua | **Cerrado** | `.github/workflows/ci.yml`: backend (Python 3.13, pytest, Ruff, mypy) y frontend (Node 22, typecheck, Vitest, build) |
| P0-2 | Analisis DXF sincrono y sin limites | **Cerrado** | Limites configurables de autointerseccion/superposicion con advertencias explicitas, limpieza de reportes parciales y validacion DXF por cabecera acotada; ademas cola en proceso con `202 Accepted`, estados `pending`/`running`/`cancelled`, `progress` por etapas, polling en la UI y cancelacion cooperativa (ADR-0007) |
| P0-3 | Sin control de acceso ni proteccion de red | **Cerrado para API local** | Bloqueo de clientes no loopback (403 `remote_not_allowed`), `ALLOW_REMOTE=true` explicito y `API_TOKEN` opcional (401 `unauthorized`); la UI integrada no envia token y se documenta como local |
| P0-4 | Sin respaldo ni restauracion | **Cerrado** | `scripts/backup.ps1`, `scripts/restore.ps1` y `scripts/backup_restore.py`: ZIP con `manifest.json`, SHA-256 por archivo, copia SQLite en linea, validacion completa, respaldo previo y guia `docs/development/BACKUP.md` |
| P1-1 | Actividad truncada sin paginacion | **Cerrado** | Historial y reportes cargan 20 entradas y ofrecen "Cargar mas (X de Y)" con `limit`/`offset`; contadores con `total` del backend |
| P1-2 | Chat pierde el hilo al recargar | **Cerrado** | Restauracion desde `/chat/history`, `conversation_id` en `localStorage` y boton "Nueva conversacion" |
| P1-3 | Contratos TypeScript manuales | **Cerrado** | Prueba de contrato `apps/backend/tests/test_frontend_contract.py`: cada campo Pydantic usado por la UI debe existir en `apps/frontend/src/types.ts`; tambien verifica OpenAPI (`202` de analisis, cancelacion y `progress`) |
| P1-4 | Sin E2E automatizado | **Cerrado** | Playwright (`apps/frontend/e2e/flow.spec.ts`) contra build + SQLite temporal + proveedor falso; servidor aislado `scripts/e2e_server.py`, job `e2e` en CI y `check.ps1 -WithE2E` |
| P1-5 | PostgreSQL no validado | **Cerrado** | Job `postgres` en CI con `postgres:16`: `alembic upgrade head`, `downgrade base`, `upgrade head` y prueba opt-in `apps/backend/tests/test_postgres.py` (readiness, carga DXF, analisis, reporte y descarga) (ADR-0012) |
| P1-6 | Sin lint de frontend | **Cerrado** | ESLint 10 flat (`eslint.config.js`) con TypeScript, React Hooks y React Refresh; Prettier 3 (`format:check`); presupuesto gzip del bundle en `npm run build` (`scripts/check-bundle.mjs`, 150 kB JS / 30 kB CSS); CI y `check.ps1` actualizados (ADR-0010) |
| P1-7 | Observabilidad minima | **Cerrado** | `X-Request-ID` en respuestas y errores, log de acceso con duracion, `/health/live` y `/health/ready` con DB/storage |
| P1-8 | Crecimiento sin control | **Cerrado** | Deduplicacion por hash en la carga (`file.deduplicated`), politica `RETENTION_DAYS`/`RETENTION_KEEP_LATEST`, `app/services/retention.py` con plan/aplicacion y auditoria `retention.cleanup`, y `scripts/cleanup.py`/`cleanup.ps1` con simulacion por defecto y confirmacion `CONFIRMAR` (ADR-0009, `docs/development/RETENTION.md`) |
| P1-9 | Chat sin control de concurrencia | **Cerrado** | Semaforo (`AI_MAX_CONCURRENT_REQUESTS`), espera acotada (`AI_QUEUE_TIMEOUT_SECONDS`), 503 `ai_busy` y auditoria `assistant.chat_busy` |
| P1-10 | Accesibilidad no automatizada | **Cerrado** | Pestanas con `aria-controls`, foco, flechas/Home/End y pruebas; auditoria axe (WCAG 2.1 A/AA) en 4 estados dentro del E2E Playwright, foco visible global y correccion de contraste de `--warning` (ADR-0011) |
| P2-6 | Sin visor geometrico | **Cerrado** | `GET /api/v1/tasks/{task_id}/geometry` con contornos linealizados, capas, handles, limites y truncado; visor SVG `GeometryViewer.tsx` con capas y handles; pruebas backend, Vitest y E2E con axe (ADR-0013) |
| P2-10 | Sin error boundary en React | **Cerrado** | `ErrorBoundary` con recarga y copia de diagnostico; pruebas en Vitest |

Tambien se corrigieron dos defectos detectados durante la revision:

- `AI_PROVIDER=ollama` se rechazaba aunque el mensaje de error lo listaba como implementado; ahora se acepta como alias de `local`.
- Un fallo al escribir reportes podia dejar archivos parciales en `reports/` o `exports/`; ahora se eliminan al revertir la transaccion.

## 3. Cambios por capa

### Backend y paquetes

- `app/core/security.py`: utilidades de loopback, extraccion de token y comparacion en tiempo constante.
- `app/main.py`: middleware de acceso/trazabilidad y semaforo de chat; CORS por fuera del middleware.
- `app/core/handlers.py`: `request_id` en todas las respuestas de error.
- `app/api/health.py`: `/health/live` y `/health/ready` con comprobacion de base de datos y almacenamiento.
- `app/services/tasks.py`: `recover_interrupted_tasks` al iniciar.
- `packages/geometry/polyline.py` y `app/services/analysis.py`: limites de costo, linealizacion unica por contorno y advertencias trazables.
- `app/services/assistant.py`: semaforo, `ai_busy` y alias de proveedor.
- `app/services/validation.py` y `app/services/files.py`: lectura acotada para validar cabecera y limpieza de reportes parciales.
- `app/core/config.py` y `.env.example`: nuevas variables documentadas.

### Frontend

- `ChatPanel.tsx`: restauracion de historial por proyecto y nueva conversacion.
- `App.tsx`: pestanas ARIA con navegacion por teclado y `tabpanel` etiquetado.
- `App.tsx`, `FileWorkspace.tsx`, `ReportsView.tsx` y `api.ts`: paginacion incremental de tareas y reportes con "Cargar mas", contadores basados en `total` y proteccion contra duplicados.
- `ErrorBoundary.tsx` y `main.tsx`: fallback de render con diagnostico copiable.

### Operacion y scripts

- `scripts/backup_restore.py`: respaldo ZIP verificable (SQLite con API en linea e `integrity_check`, manifiesto con SHA-256, omision de sidecars, advertencia para PostgreSQL), restauracion validada (rutas confinadas, checksums, integridad), rechazo de destino no vacio sin `--force` y respaldo previo en `pre-restore/`.
- `scripts/backup.ps1` y `scripts/restore.ps1`: envoltorios PowerShell con la misma verificacion de `.venv` y propagacion de codigo de salida.
- `.gitignore`: `backups/` excluido; `scripts/__init__.py` permite importar el modulo desde las pruebas.
- `docs/development/BACKUP.md`: guia de uso, contenido, limites y cobertura.

### Pruebas y CI

- Nuevas pruebas backend de acceso, token, readiness, request ID, recuperacion de tareas, limites de geometria, alias de proveedor, `ai_busy` y respaldo/restauracion (8 casos).
- Nuevas pruebas frontend de historial, nueva conversacion, teclado, error boundary y paginacion incremental.
- Workflow de CI para backend y frontend.

## 4. Verificacion ejecutada

| Comando | Resultado |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pytest -q` | 79 passed, 1 skipped (Ollama opt-in) |
| `.\.venv\Scripts\python.exe -m ruff check .` | All checks passed |
| `.\.venv\Scripts\python.exe -m mypy .` | Success: no issues found in 68 source files |
| `npm run typecheck` | Sin errores |
| `npm test` | 3 archivos, 15 pruebas aprobadas |
| `npm run build` | Build Vite correcto |

No se ejecuto la prueba real con Ollama ni un flujo manual completo en navegador con datos reales en esta pasada; la integracion cubierta es la de pruebas deterministas y build. El respaldo/restauracion se probo sobre directorios temporales, sin tocar `data/` real.

## 5. Siguientes pasos recomendados

1. **P0-2 completo:** cerrado el 2026-12-17 con la cola en proceso, polling y cancelacion (ver seccion 6 y ADR-0007).
2. **P1-5:** validacion de migraciones en PostgreSQL dentro de CI.
3. **P2-6:** cerrado con visor 2D de solo lectura para revisar contornos, capas y handles (ADR-0013); quedan zoom/pan y seleccion de contorno como mejoras futuras.
4. **Operacion:** programar respaldos automaticos (Programador de tareas) y limpieza periodica (`scripts/cleanup.ps1`), y respaldar PostgreSQL con `pg_dump`; la politica de retencion y deduplicacion por hash ya esta implementada (ADR-0009).
5. **Seguridad de red:** definir si la UI atendera equipos remotos; en ese caso agregar manejo de token en el cliente y descargas autenticadas.

## 6. Actualizacion 2026-12-17 - cierre de P0-2 (analisis asincrono)

- **Backend:** `app/services/analysis_jobs.py` (`AnalysisJobRunner`) encola el analisis en un `ThreadPoolExecutor` acotado por `ANALYSIS_MAX_WORKERS`; `POST /api/v1/files/{file_id}/analyze` responde `202 Accepted` con la tarea `pending`; `GET /api/v1/tasks/{task_id}` refleja `progress` (`queued`, `reading_dxf`, `analyzing_geometry`, `writing_reports`, `done`/`failed`/`cancelled`); `POST /api/v1/tasks/{task_id}/cancel` cancela tareas pendientes y solicita cancelacion cooperativa en ejecucion (`cancelling` -> `cancelled`) con limpieza de reportes parciales y auditoria (`task.cancel_requested`, `task.cancelled`).
- **Frontend:** `api.analyzeFile` acepta `202`; `App.tsx` hace polling cada 400 ms hasta estado terminal con proteccion contra carreras/cambio de proyecto; `FileWorkspace.tsx` muestra etapa, barra de progreso y boton "Cancelar analisis"; `AnalysisView.tsx` distingue tareas fallidas/canceladas.
- **Scripts y pruebas:** `scripts/demo_seed.py` espera la finalizacion de la tarea; se agregaron 5 pruebas backend en `test_async_analysis.py` (flujo pendiente->completado, fallo con limpieza, cancelacion en ejecucion, cancelacion pendiente y conflicto en tarea terminada) y 2 pruebas frontend (polling y cancelacion).
- **Verificacion:** 84 pruebas backend aprobadas (+1 opt-in de Ollama omitida), 17 pruebas frontend aprobadas, `ruff`, `mypy`, `tsc` y build de Vite en verde.
- **Documentacion:** ADR-0007, `API.md`, `ARCHITECTURE.md`, `DATA_MODEL.md`, `FRONTEND.md`, `TEST_PLAN.md`, `ENVIRONMENT.md`, `README.md`, `AGENTS.md`, `INDEX.md`, `CHANGELOG.md` y `.env.example` actualizados.
- **Limite conocido:** la cola vive en la memoria del proceso; con varios procesos Uvicorn cada uno tendria su propia cola y la cancelacion solo alcanza al proceso que ejecuta la tarea. Las tareas interrumpidas por un reinicio se marcan como `failed` (`interrupted`) y no se reanudan.

## 7. Actualizacion 2026-12-17 - E2E Playwright y contrato de tipos (P1-3, P1-4)

- **E2E:** `apps/frontend/e2e/flow.spec.ts` con Playwright valida crear proyecto, cargar FX-01, esperar el analisis asincrono, comprobar 20 m² / 18 m sin advertencias, descargar XLSX, recargar y recuperar actividad/resultado. `scripts/e2e_server.py` usa SQLite y almacenamiento temporales, aplica migraciones y deshabilita IA; no toca `data/` ni `.env`.
- **Contrato de tipos:** `apps/backend/tests/test_frontend_contract.py` (24 casos) verifica que los campos de los esquemas Pydantic existan en `apps/frontend/src/types.ts` y que OpenAPI exponga `202` en analisis, `POST /tasks/{task_id}/cancel` y `progress`.
- **CI y scripts:** job `e2e` en `.github/workflows/ci.yml` (Chromium + `npm run test:e2e`); `scripts/check.ps1 -WithE2E` ejecuta la suite E2E de forma opcional; `.gitignore` excluye `playwright-report/` y `test-results/`.
- **Verificacion:** 108 pruebas backend aprobadas (+1 opt-in de Ollama omitida), 17 pruebas frontend Vitest y 1 E2E Playwright aprobadas; `ruff`, `mypy`, `tsc`, Vitest, build de Vite y E2E en verde.
- **Documentacion:** ADR-0008, `FRONTEND.md`, `TEST_PLAN.md`, `ENVIRONMENT.md`, `README.md`, `AGENTS.md`, `CONTRIBUTING.md`, `INDEX.md` y `CHANGELOG.md`.

## 8. Actualizacion 2026-12-17 - Retencion, limpieza y deduplicacion (P1-8)

- **Deduplicacion por hash:** subir el mismo DXF (mismo SHA-256) en un proyecto reutiliza el registro existente con respuesta `201` y el mismo `id`, sin duplicar `originals/`, `working/` ni `manifests/`; se audita `file.deduplicated`. El mismo contenido en otro proyecto crea un registro independiente.
- **Retencion:** `RETENTION_DAYS=30` y `RETENTION_KEEP_LATEST=1` en `.env.example`; `app/services/retention.py` planifica sin tocar datos y aplica eliminando tareas `analyze_dxf` terminales antiguas, sus reportes y archivos JSON/CSV/XLSX, ademas de huerfanos y `.upload-*.tmp` antiguos. Conserva los ultimos `RETENTION_KEEP_LATEST` analisis por archivo, `originals/`, manifiestos y proyectos; limpia `chat_messages.context_task_id` y audita `retention.cleanup`.
- **Comando:** `scripts/cleanup.py` y `scripts/cleanup.ps1` simulan por defecto; `--apply` pide `CONFIRMAR`, `--yes` omite la confirmacion, `--json` devuelve resultado estructurado y se pueden sobrescribir `--days`, `--keep-latest`, `--database-url` y `--storage-root`.
- **Verificacion:** 114 pruebas backend aprobadas (+1 opt-in de Ollama omitida), 17 pruebas frontend Vitest y 1 E2E Playwright aprobadas; `ruff`, `mypy`, `tsc`, Vitest, build de Vite y E2E en verde.
- **Documentacion:** ADR-0009, `docs/development/RETENTION.md`, `API.md`, `TEST_PLAN.md`, `ENVIRONMENT.md`, `README.md`, `AGENTS.md`, `INDEX.md` y `CHANGELOG.md`.

## 9. Actualizacion 2026-12-17 - Lint, formato y presupuesto de bundle (P1-6)

- **ESLint 10 flat:** `apps/frontend/eslint.config.js` con `@eslint/js`, `typescript-eslint`, `eslint-plugin-react-hooks` y `eslint-plugin-react-refresh`; `npm run lint` sin errores (se corrigio un `no-useless-assignment` en `api.ts` y se documento una excepcion acotada para el reinicio de proyecto en `App.tsx`).
- **Prettier 3:** `.prettierrc.json` y `.prettierignore`; `npm run format`/`format:check`; formato aplicado a `src/`, `e2e/` y configuraciones.
- **Presupuesto de bundle:** `apps/frontend/scripts/check-bundle.mjs` integrado al final de `npm run build`; falla si el total gzip supera 150 kB JS o 30 kB CSS (actual: ~78 kB JS y ~4 kB CSS).
- **CI y scripts:** `.github/workflows/ci.yml` y `scripts/check.ps1` ejecutan `lint` y `format:check` antes de typecheck, pruebas y build.
- **Verificacion:** 114 pruebas backend aprobadas (+1 opt-in de Ollama omitida), 17 pruebas frontend Vitest, 1 E2E Playwright, `ruff`, `mypy`, `tsc`, ESLint, Prettier y build con presupuesto en verde.
- **Documentacion:** ADR-0010 y actualizacion de `FRONTEND.md`, `ENVIRONMENT.md`, `TEST_PLAN.md`, `README.md`, `AGENTS.md`, `CONTRIBUTING.md`, `INDEX.md` y `CHANGELOG.md`.

## 10. Actualizacion 2026-12-17 - Accesibilidad automatizada (P1-10)

- **axe en E2E:** `@axe-core/playwright` escanea inicio, workspace con analisis, pestana Reportes y pestana Asistente con WCAG 2.1 A/AA; cualquier violacion falla `npm run test:e2e`.
- **Teclado en navegador real:** el flujo E2E enfoca la pestana activa y verifica `ArrowRight`, `End` y `Home` con `aria-selected` y foco.
- **Foco y contraste:** regla global `:focus-visible` con anillo `--accent` y variante clara sobre la cabecera; se corrigio `--warning` de `#9a6a09` a `#7f5600` tras detectar contraste 4.28:1 en `.pill--warning`.
- **Verificacion:** 114 pruebas backend aprobadas (+1 opt-in de Ollama omitida), 17 pruebas frontend Vitest y 1 E2E Playwright con 4 escaneos axe aprobados; `ruff`, `mypy`, `tsc`, ESLint, Prettier y build con presupuesto en verde.
- **Documentacion:** ADR-0011 y actualizacion de `FRONTEND.md`, `ENVIRONMENT.md`, `TEST_PLAN.md`, `INDEX.md` y `CHANGELOG.md`.

## 11. Actualizacion 2026-12-17 - PostgreSQL en CI (P1-5)

- **Job `postgres`:** `.github/workflows/ci.yml` levanta `postgres:16` como servicio con `DATABASE_URL=postgresql+psycopg://...`.
- **Migraciones:** ejecuta `alembic upgrade head` desde base vacia, luego `downgrade base` y `upgrade head` para validar revisiones y reversiones.
- **Prueba de humo opt-in:** `apps/backend/tests/test_postgres.py` (omitida por defecto salvo `ARQAI_TEST_POSTGRES=1`) comprueba tablas migradas, `/health/ready`, proyecto, carga de FX-01, analisis asincrono, reportes, descarga XLSX e historial de tareas.
- **Verificacion local:** `pytest` suma 1 prueba omitida (PostgreSQL); la prueba de humo no se ejecuto en la estacion sin PostgreSQL/Docker y queda validada por el job de CI. 114 pruebas backend aprobadas, 17 Vitest, 1 E2E Playwright, `ruff`, `mypy`, `tsc`, ESLint, Prettier y build en verde.
- **Documentacion:** ADR-0012 y actualizacion de `TEST_PLAN.md`, `ENVIRONMENT.md`, `INDEX.md`, `AGENTS.md`, `README.md` y `CHANGELOG.md`.

## 12. Actualizacion 2026-12-17 - Visor geometrico 2D (P2-6)

- **Endpoint:** `GET /api/v1/tasks/{task_id}/geometry` devuelve `GeometryPreview` (unidades, tolerancia, limites, capas, advertencias y contornos linealizados); `404` si falta la tarea o la copia de trabajo, `409` si el analisis no esta completado.
- **Recalculo determinista:** `app/services/geometry_preview.py` linealiza la copia de trabajo con `linearize_polyline` (arcos incluidos) y cruza los resultados del analisis; no guarda vertices en base ni reportes. Limite de 200 contornos y 2000 puntos por contorno con marca de truncado.
- **Interfaz:** `GeometryViewer.tsx` dibuja SVG con colores por capa, relleno para contornos validos cerrados, linea discontinua para abiertos/invalidos, handles opcionales y casillas de capas; `AnalysisView` lo integra en analisis completados.
- **Verificacion:** 121 pruebas backend aprobadas, 21 Vitest, 1 E2E Playwright con 4 escaneos axe (incluye visor), `ruff`, `mypy`, `tsc`, ESLint, Prettier y build con presupuesto en verde.
- **Documentacion:** ADR-0013 y actualizacion de `API.md`, `FRONTEND.md`, `TEST_PLAN.md`, `ENVIRONMENT.md`, `INDEX.md`, `AGENTS.md`, `README.md` y `CHANGELOG.md`.

## 13. Actualizacion 2026-12-17 - CRUD de proyectos, archivos y reportes (P2-4)

- **Proyectos:** `PATCH /api/v1/projects/{project_id}` edita `name`, `description`, `disciplines` y `status` (`active`/`archived`), reescribe `manifests/project.json` y audita `project.updated`; `DELETE /api/v1/projects/{project_id}` borra el proyecto, su directorio local y responde `409 conflict` si hay tareas activas, auditando `project.deleted`.
- **Archivos:** `DELETE /api/v1/files/{file_id}` elimina registro, versiones, `originals/`, `working/` y manifiesto, conserva tareas y reportes con `file_id: null`, audita `file.deleted` y bloquea con `409` si hay tareas activas.
- **Reportes:** `DELETE /api/v1/reports/{report_id}` borra el reporte y sus exportaciones JSON/CSV/XLSX, limpia `report_id`/`report_formats` en la tarea y audita `report.deleted`.
- **Interfaz:** `ProjectHeader.tsx` permite editar, archivar/reactivar y eliminar con confirmacion; el sidebar marca archivados; `FileWorkspace` y `ReportsView` eliminan archivos y reportes con confirmacion.
- **Verificacion:** 128 pruebas backend aprobadas (+2 opt-in omitidas: Ollama y PostgreSQL), 23 pruebas Vitest y 1 E2E Playwright; `ruff`, `mypy`, `tsc`, ESLint, Prettier y build con presupuesto en verde.
- **Documentacion:** ADR-0014 y actualizacion de `API.md`, `FRONTEND.md`, `TEST_PLAN.md`, `INDEX.md`, `AGENTS.md`, `README.md` y `CHANGELOG.md`.

## 14. Actualizacion 2026-12-17 - Consulta de auditoria por proyecto (P2-12)

- **Endpoint:** `GET /api/v1/projects/{project_id}/audit` devuelve eventos del proyecto paginados y ordenados del mas reciente al mas antiguo, con filtros opcionales `action` y `entity_type`; `404` si el proyecto no existe y `422` con paginacion invalida.
- **Contrato:** `app/schemas/audit.py` (`AuditEventRead`, `AuditListResponse`), cubierto por la prueba de contrato con `AuditEvent` en `types.ts`.
- **Interfaz:** nueva pestana `Auditoria` (`AuditView.tsx`) con listado, actualizacion y paginacion; el E2E valida la navegacion por teclado y ejecuta axe sobre la pestana.
- **Verificacion:** 131 pruebas backend aprobadas (+2 opt-in omitidas: Ollama y PostgreSQL), 24 pruebas Vitest y 1 E2E Playwright; `ruff`, `mypy`, `tsc`, ESLint, Prettier y build con presupuesto en verde.
- **Documentacion:** ADR-0015 y actualizacion de `API.md`, `FRONTEND.md`, `TEST_PLAN.md`, `INDEX.md`, `AGENTS.md`, `README.md` y `CHANGELOG.md`.

## 15. Actualizacion 2026-12-17 - Benchmark de rendimiento (P2-13)

- **Script:** `scripts/benchmark_dxf.py` genera DXFs sinteticos temporales con rectangulos cerrados en metros y mide lectura DXF y geometria por separado; admite `--sizes`, `--json` y `--keep-dir`.
- **Objetivos y medicion local:** 1k/10k/100k entidades en 0.11 s / 1.05 s / 11.3 s (objetivos <= 2 s / 15 s / 180 s); documentado en `docs/development/BENCHMARKS.md`.
- **Verificacion:** 133 pruebas backend aprobadas (+2 opt-in omitidas: Ollama y PostgreSQL), 24 Vitest y 1 E2E Playwright; `ruff`, `mypy`, `tsc`, ESLint, Prettier y build con presupuesto en verde.
- **Documentacion:** ADR-0016 y actualizacion de `BENCHMARKS.md`, `TEST_PLAN.md`, `INDEX.md`, `README.md`, `AGENTS.md` y `CHANGELOG.md`.

## 16. Actualizacion 2026-12-19 - Versionado de archivos (P2-5)

- **Backend:** `POST /api/v1/files/{file_id}/versions` agrega una revision sin sobrescribir las anteriores (v1 conserva `originals/<id>.dxf` y `working/<id>.dxf`; v2+ usan `.v<n>.dxf`), actualiza metadatos y manifiesto y audita `file.version_created` con `previous_sha256`/`sha256`/`hash_changed`. Rechaza con `409` hash identico o tareas activas, `415`/`422` extension o DXF invalidos y `404` archivo inexistente; limpia temporales y copias parciales ante fallos.
- **Historial:** `GET /api/v1/files/{file_id}/versions` devuelve las versiones descendentes con `is_current`, `previous_sha256` y `hash_changed` respecto a la anterior, mas `total` y `current_version`.
- **Analisis y vista previa:** `create_analysis_task` guarda `file_version`/`file_sha256` en `input_data` y resuelve la copia de trabajo de la version vigente; `run_analysis_task` y `geometry_preview` usan la version de cada tarea (con respaldo legacy a la ruta historica), de modo que un analisis antiguo sigue mostrando la v1 tras cargar v2.
- **Limpieza:** `DELETE /files/{file_id}` elimina todas las copias de todas las versiones y el manifiesto.
- **Interfaz:** `FileWorkspace.tsx` muestra el historial del archivo seleccionado (version actual/anterior, fecha, tamano, SHA-256, autor y comparacion de hashes) y permite cargar una nueva version con refresco de archivos, tareas y versiones.
- **Verificacion:** 140 pruebas backend aprobadas (+2 opt-in omitidas: Ollama y PostgreSQL), 25 Vitest y 1 E2E Playwright con 5 escaneos axe; `ruff`, `mypy`, `tsc`, ESLint, Prettier y build con presupuesto en verde.
- **Documentacion:** ADR-0017 y actualizacion de `API.md`, `DATA_MODEL.md`, `FRONTEND.md`, `TEST_PLAN.md`, `INDEX.md`, `README.md`, `AGENTS.md` y `CHANGELOG.md`.

## 17. Actualizacion 2026-12-19 - Andamiaje, empaquetado, multiplataforma y seguridad (P2-1, P2-2, P2-8, P2-3 parcial)

- **Andamiaje (P2-1):** `agents/README.md`, `integrations/README.md` y `tests/{acceptance,integration,regression}/README.md` explican el uso previsto, la fase y que no son funcionalidad implementada.
- **Empaquetado (P2-2):** `pyproject.toml` documenta el modelo de workspace (`packages = []`, ejecucion por `pythonpath`, `uvicorn --app-dir`) y las condiciones para empaquetar en el futuro; `CONTRIBUTING.md` mantiene la guia de ejecucion.
- **Multiplataforma (P2-8):** `docs/development/CROSS_PLATFORM.md` reune los comandos equivalentes en macOS/Linux, aclara que los envoltorios PowerShell son solo para Windows y lista los scripts Python multiplataforma.
- **Seguridad (P2-3 parcial):** `SECURITY.md` define alcance, versiones cubiertas, reporte privado por GitHub Security Advisories y controles actuales. La eleccion de `LICENSE` (academico/privado) queda pendiente de decision del propietario.
- **P2-9 y P2-10:** se documenta el cierre de la normalizacion EOL/BOM (`.editorconfig`/`.gitattributes`) y del `ErrorBoundary` (ADR-0006) en la auditoria.
- **Verificacion:** cambios de documentacion y andamiaje; `pytest` (140 aprobadas + 2 opt-in omitidas), `ruff`, `mypy`, Vitest (25), build y E2E sin cambios funcionales.
- **Documentacion:** `README.md`, `CONTRIBUTING.md`, `tests/README.md`, `docs/INDEX.md`, auditoria y `CHANGELOG.md`.

## 18. Actualizacion 2026-12-19 - Busqueda y filtros en listados (P2-11)

- **Backend:** `app/services/filters.py` centraliza `clean_search` (trim; vacio = sin filtro) y `created_range` (fechas inclusivas UTC convertidas a `[inicio, fin)`; rango invalido `422 invalid_input`). `GET /projects` acepta `q` (nombre/descripcion, `icontains` con comodines escapados), `status` (`active|archived`) y `created_from`/`created_to`; `GET /projects/{id}/files` acepta `q` por nombre; `GET /projects/{id}/tasks` acepta `status` repetible validado con `Literal` y fechas; `GET /projects/{id}/reports` acepta `q` por titulo y fechas; `GET /projects/{id}/audit` suma fechas a `action`/`entity_type`. Todos devuelven `total` filtrado y sin parametros conservan el contrato previo.
- **Interfaz:** sidebar de proyectos con busqueda (debounce 250 ms), filtro de estado, contador filtrado y "Limpiar filtros"; `FileWorkspace` con busqueda local de archivos y filtros de analisis por estado y fechas; `ReportsView` con titulo y fechas; `AuditView` con accion y fechas; `api.ts` arma las consultas opcionales y `App.tsx` conserva filtros en "Cargar mas", descarta respuestas obsoletas y los reinicia al cambiar de proyecto. Cada vista distingue lista vacia de sin coincidencias.
- **Pruebas:** 5 pruebas backend nuevas en `test_search_filters.py` (145 aprobadas + 2 opt-in omitidas), 2 pruebas Vitest nuevas (27 en total) y E2E ampliado con filtros y 8 escaneos axe; `ruff`, `mypy`, `tsc`, ESLint, Prettier y build con presupuesto en verde.
- **Documentacion:** ADR-0018 y actualizacion de `API.md`, `FRONTEND.md`, `TEST_PLAN.md`, `INDEX.md`, `README.md`, `AGENTS.md`, auditoria y `CHANGELOG.md`.

## 19. Actualizacion 2026-12-19 - Facilidad de uso en la interfaz (ADR-0019)

- **Carga por arrastrar y soltar:** la tarjeta de carga DXF acepta `drop` de un `.dxf` con validacion de extension, estado textual anunciado mientras se arrastra y selector accesible como alternativa; no cambia el backend.
- **Guia de Ollama:** `ChatPanel` muestra los comandos exactos (`ollama serve`, `ollama pull <modelo>`), boton para copiarlos, enlace a la descarga oficial y reintento cuando el servicio o el modelo no estan listos.
- **Glosario en contexto:** `AnalysisView` agrega "Como leer este resultado" (area geometrica frente a area util, unidades `$INSUNITS`, tolerancia y alcance) y un glosario de codigos de advertencia en `src/warningHelp.ts`.
- **Diagnostico copiable:** boton "Copiar diagnostico" en la cabecera con fecha, vista, proyecto, archivo, tarea, resumen y estado de IA (sin contenido del DXF ni tokens), con confirmacion visible y error accesible si el portapapeles falla.
- **Pruebas y verificacion:** 3 pruebas Vitest nuevas (30 en total), cobertura del glosario en la prueba de analisis y comprobaciones E2E de la ayuda y el boton de diagnostico; 145 pruebas backend aprobadas (+2 opt-in omitidas), `ruff`, `mypy`, ESLint, Prettier, `tsc`, Vitest, build con presupuesto y E2E Playwright con 8 escaneos axe en verde.
- **Documentacion:** ADR-0019 y actualizacion de `FRONTEND.md`, `TEST_PLAN.md`, `INDEX.md`, `README.md`, `AGENTS.md`, auditoria y `CHANGELOG.md`.
