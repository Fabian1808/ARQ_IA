# Historial de cambios

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).

## [No publicado]

### Añadido (2026-12-26 - Bases de integraciones AutoLISP, Revit y SketchUp)

- **AutoLISP (Fase 3 base):** nuevo `integrations/autocad/autolisp/arqai_tools.lsp` (ASCII + CRLF) con los 8 comandos de solo lectura del plan maestro (`ARQ-INFO`, `ARQ-LAYERS`, `ARQ-AREAS`, `ARQ-ROOMS`, `ARQ-OPEN`, `ARQ-DUP`, `ARQ-EXPORT`, `ARQ-REPORT`), respeto estricto a `$INSUNITS`, deteccion de arcos (*bulges*) y guia `integrations/autocad/autolisp/README.md`.
- **Revit (Fase 4 base):** nuevo complemento C# en `integrations/revit/addin/` (`ArqAi.RevitAddin.csproj`, `.addin`, `Models.cs`, `RevitModelExtractor.cs`, `Exporters.cs`, `ExtractCommand.cs`, `README.md`) con `TransactionMode.ReadOnly`, soporte `net48` (Revit 2023/2024) y `net8.0-windows` (Revit 2025/2026), extraccion de habitaciones, puertas, ventanas, parametros vacios y exportacion JSON/CSV sin dependencias NuGet.
- **SketchUp (Fase 5 base):** nueva extension Ruby en `integrations/sketchup/extension/` (`arq_ai.rb`, `main.rb`, `extractor.rb`, `exporter.rb`, `array_tool.rb`, `dialog.html`, `README.md`) con menu ARQ-AI, panel offline `HtmlDialog`, lectura de seleccion/grupos/componentes/dimensiones en unidades del modelo, exportacion JSON/CSV y colocacion controlada de copias con limite de 200 y soporte `Ctrl+Z`. Incluye `scripts/package_sketchup.py` para generar `dist/arq_ai.rbz`.
- **Pruebas y verificacion:** 3 pruebas estaticas/contractuales en `apps/backend/tests/test_integrations_assets.py` (parentesis/llaves balanceadas, XML valido, `ReadOnly`, ausencia de comandos destructivos/inseguros, unidades explicitas y empaquetado `.rbz`). `pytest` 151 aprobadas (+2 opt-in omitidas), `ruff` y `mypy` (91 archivos) en verde. *(No probadas dentro de AutoCAD, Revit ni SketchUp reales en este entorno Linux; requieren validacion en Windows.)*
- **Documentacion:** actualizados `integrations/README.md`, `README.md`, `AGENTS.md`, `docs/user/GUIA_WINDOWS.md`, `.gitattributes` y `CHANGELOG.md`.

### Añadido y mejorado (2026-12-26 - Facilidad de uso en Windows y proyecto de ejemplo)

- **Lanzadores de doble clic para Windows:** `Iniciar ARQ-AI.bat` (via `scripts/start.ps1`) prepara el entorno en la primera ejecucion (`scripts/setup.ps1`), compila `apps/frontend/dist` si falta o hay cambios nuevos, aplica migraciones Alembic, evita conflictos si ya esta abierto en `:8000`, verifica Ollama de forma opcional y abre `http://127.0.0.1:8000/app/` en el navegador. `Respaldar ARQ-AI.bat` ejecuta un respaldo verificable en `backups/`. Ambos `.bat` y `scripts/start.ps1` se normalizan con CRLF (`.gitattributes`).
- **Mensajes de requisitos en `setup.ps1`:** indican URLs oficiales (`python.org` marcando *Add python.exe to PATH* y `nodejs.org` LTS) cuando falta Python 3.12+ o `npm`.
- **Proyecto de ejemplo desde la interfaz:** nuevo endpoint `POST /api/v1/projects/demo` (`DemoProjectResponse`) que crea o reutiliza `Proyecto de ejemplo (FX-01)` con `fx01_rect_closed_m.dxf` (solo lectura, sin tocar el fixture ni duplicar copias) y encola o reutiliza el analisis DXF; audita `project.demo_requested`. La pantalla inicial y el estado vacio del panel lateral incluyen el boton «Crear proyecto de ejemplo (FX-01)».
- **Guia de usuario final para Windows:** nuevo `docs/user/GUIA_WINDOWS.md` con instalacion unica, arranque por doble clic, primer analisis, versionado, Ollama opcional, respaldo y solucion de problemas frecuentes.
- **Pruebas:** 2 pruebas backend en `test_demo_project.py` + contrato Pydantic/OpenAPI ampliado en `test_frontend_contract.py` (148 backend aprobadas + 2 opt-in omitidas), y 2 pruebas Vitest nuevas (32 frontend en total); `ruff`, `mypy`, ESLint, Prettier, `tsc` y build con presupuesto en verde.

### Documentacion (2026-12-19 - Actualizacion de README y estado de avances)

- **README:** se actualizan el estado por fases, la seccion "Que incluye hoy", la lista de documentacion (incluye bitacora de robustez y ADR-0001 a ADR-0019) y una seccion "Próximos pasos" que distingue decisiones del propietario, mejoras opcionales y fases futuras.
- **Auditoria y arquitectura:** la auditoria del 2026-12-15 resume el estado de cierre P0/P1/P2; `ARCHITECTURE.md` actualiza los pendientes reales (sin visor, E2E, PostgreSQL CI ni retencion como pendientes) y `docs/INDEX.md` corrige el estado del andamiaje.
- **Pruebas:** sin cambios de codigo; se mantiene la verificacion vigente (145 backend + 30 frontend + 1 E2E con axe).

### Añadido y mejorado (2026-12-19 - Facilidad de uso en la interfaz)

- **Carga DXF por arrastre:** la tarjeta de carga acepta arrastrar y soltar un `.dxf` con validación de extensión y estado textual visible; el selector accesible se conserva.
- **Guía de Ollama:** cuando el servicio o el modelo no están listos, el Asistente muestra los comandos exactos (`ollama serve`, `ollama pull <modelo>`), un botón para copiarlos, enlace de descarga y reintento.
- **Glosario en contexto:** la vista de análisis añade «Cómo leer este resultado» con alcance del área geométrica, unidades `$INSUNITS`, tolerancia y explicación de los códigos de advertencia presentes (`warningHelp.ts`).
- **Diagnóstico copiable:** botón «Copiar diagnóstico» en la cabecera con fecha, vista, proyecto, archivo, tarea, resumen y estado de IA (sin datos del DXF); confirmación visible y manejo de error del portapapeles.
- **Pruebas:** 3 pruebas Vitest nuevas (30 en total), cobertura del glosario en la prueba de análisis y comprobaciones E2E del diagnóstico y la ayuda en contexto; `pytest` 145 aprobadas (+2 opt-in omitidas), `ruff`, `mypy`, ESLint, Prettier, `tsc`, Vitest, build con presupuesto y E2E con axe en verde.
- **Documentación:** ADR-0019 y actualización de `FRONTEND.md`, `TEST_PLAN.md`, `INDEX.md`, `README.md`, `AGENTS.md`, auditoría y `CHANGELOG.md`.

### Añadido y corregido (2026-12-19 - Búsqueda y filtros en listados)

- **Proyectos:** `GET /api/v1/projects` acepta `q` (nombre/descripción, sin distinguir mayúsculas y con `%`/`_` literales), `status` (`active|archived`) y `created_from`/`created_to` (fechas inclusivas UTC); `total` refleja el resultado filtrado y un rango invertido responde `422 invalid_input`.
- **Archivos, tareas, reportes y auditoría:** `GET /projects/{id}/files` acepta `q` por nombre; `GET /projects/{id}/tasks` acepta `status` repetible (validado con `Literal`) y fechas; `GET /projects/{id}/reports` acepta `q` por título y fechas; `GET /projects/{id}/audit` suma fechas a `action`/`entity_type`. Sin parámetros, los contratos actuales no cambian.
- **Utilidades comunes:** `app/services/filters.py` concentra `clean_search` (trim; vacío = sin filtro) y `created_range` (`[inicio, fin)` UTC con validación de rango).
- **Interfaz:** búsqueda de proyectos con debounce, filtro de estado, contador filtrado y "Limpiar filtros"; búsqueda local de archivos; filtros de análisis (estado/fechas), reportes (título/fechas) y auditoría (acción/fechas); `api.ts` serializa los parámetros opcionales y los listados paginados conservan filtros al cargar más; los filtros de actividad se reinician al cambiar de proyecto y se descartan respuestas obsoletas. Cada vista distingue lista vacía de sin coincidencias.
- **Pruebas:** 5 pruebas backend nuevas en `test_search_filters.py` (145 aprobadas + 2 opt-in omitidas), 2 pruebas Vitest nuevas (27 en total) y E2E ampliado con filtros y 8 escaneos axe; `ruff`, `mypy`, `tsc`, ESLint, Prettier y build con presupuesto en verde.
- **Documentación:** ADR-0018 y actualización de `API.md`, `FRONTEND.md`, `TEST_PLAN.md`, `INDEX.md`, `README.md`, `AGENTS.md`, auditoría y `CHANGELOG.md`.

### Añadido y corregido (2026-12-19 - Andamiaje, empaquetado, multiplataforma y politica de seguridad)

- **Andamiaje (P2-1):** `agents/README.md`, `integrations/README.md` y `tests/{acceptance,integration,regression}/README.md` documentan uso previsto, fase y caracter no funcional de las carpetas reservadas.
- **Empaquetado (P2-2):** `pyproject.toml` explica el modelo de workspace (`packages = []`, `pythonpath`, `uvicorn --app-dir`) y cuando se declararan paquetes reales.
- **Multiplataforma (P2-8):** `docs/development/CROSS_PLATFORM.md` con comandos para macOS/Linux, verificacion, Playwright y scripts Python multiplataforma; enlaces en `README.md`, `CONTRIBUTING.md` e `INDEX.md`.
- **Seguridad (P2-3 parcial):** `SECURITY.md` con alcance, versiones cubiertas, reporte privado por GitHub Security Advisories, controles actuales y divulgacion responsable; la eleccion de `LICENSE` queda pendiente.
- **Auditoria:** se marcan P2-1, P2-2, P2-8, P2-9 y P2-10 como cerrados y P2-3 como parcial.
- **Pruebas:** sin cambios de codigo; se reejecuta la verificacion completa. 140 pruebas backend aprobadas (+2 opt-in omitidas), 25 Vitest y 1 E2E con 5 escaneos axe.

### Añadido y corregido (2026-12-19 - Versionado de archivos con historial y hashes)

- **Nueva version (P2-5):** `POST /api/v1/files/{file_id}/versions` agrega una revision DXF sin sobrescribir las anteriores. La version 1 conserva `originals/<id>.dxf` y `working/<id>.dxf`; las versiones `n >= 2` usan `.v<n>.dxf`. Actualiza metadatos del archivo y manifiesto (`previous_sha256`, `version_created_at`), audita `file.version_created` y rechaza con `409` hash identico o tareas activas, `415`/`422` extension no permitida o distinta y DXF invalido, y `404` archivo inexistente. Los temporales y copias parciales se limpian ante fallos.
- **Historial:** `GET /api/v1/files/{file_id}/versions` lista las versiones de la mas reciente a la mas antigua con `is_current`, `previous_sha256` y `hash_changed`; contrato `FileVersionRead`/`FileVersionListResponse` cubierto por la prueba de tipos.
- **Analisis y visor:** `create_analysis_task` guarda `file_version` y `file_sha256` en `input_data`; el analisis y la vista previa geometrica resuelven la copia de trabajo de la version de cada tarea, de modo que un analisis antiguo sigue mostrando la version que analizo. Los registros legacy sin `file_versions` usan la ruta historica.
- **Eliminacion:** `DELETE /files/{file_id}` borra todas las copias de todas las versiones y el manifiesto.
- **Interfaz:** `FileWorkspace.tsx` muestra el historial del archivo seleccionado (version actual/anterior, tamano, fecha, SHA-256, autor y comparacion con la anterior) y permite cargar una nueva version con refresco de archivos, tareas y versiones; el E2E carga una segunda version y ejecuta axe sobre el workspace actualizado.
- **Pruebas:** 5 pruebas backend nuevas en `test_file_versions.py` (140 aprobadas + 2 opt-in omitidas), 1 prueba Vitest nueva (25 en total) y E2E con 5 escaneos axe; `ruff`, `mypy`, `tsc`, ESLint, Prettier y build con presupuesto en verde.
- **Documentacion:** ADR-0017 y actualizacion de `API.md`, `DATA_MODEL.md`, `FRONTEND.md`, `TEST_PLAN.md`, `INDEX.md`, `README.md`, `AGENTS.md` y `audit/2026-12-16-robustness-pass.md`.

### Añadido y corregido (2026-12-17 - Benchmark de rendimiento DXF/geometria)

- **Script (P2-13):** `scripts/benchmark_dxf.py` genera DXFs sinteticos temporales (rectangulos cerrados en metros) y mide lectura (`read_dxf_inventory`) y geometria (`analyze_contour`) por separado; soporta `--sizes`, `--json` y `--keep-dir`, sin tocar fixtures ni `data/`.
- **Objetivos y resultados:** `docs/development/BENCHMARKS.md` fija objetivos (10k <= 15 s, 100k <= 180 s) y registra la medicion local (1.05 s para 10k y 11.3 s para 100k entidades).
- **Pruebas:** 2 pruebas backend en `test_benchmark.py` (generacion, metricas, JSON y validacion); 133 pruebas backend aprobadas y 2 opt-in omitidas, 24 Vitest y 1 E2E.
- **Documentacion:** ADR-0016 y actualizacion de `BENCHMARKS.md`, `TEST_PLAN.md`, `INDEX.md`, `README.md`, `AGENTS.md` y `audit/2026-12-16-robustness-pass.md`.

### Añadido y corregido (2026-12-17 - Consulta de auditoria por proyecto)

- **Endpoint (P2-12):** `GET /api/v1/projects/{project_id}/audit` devuelve eventos paginados del proyecto (mas reciente primero) con filtros opcionales `action` y `entity_type`, `limit` 1-100 y `offset`; `404` si el proyecto no existe y `422` con paginacion invalida.
- **Contrato:** `app/schemas/audit.py` define `AuditEventRead` y `AuditListResponse`; la prueba de contrato los cubre contra `AuditEvent` en `types.ts`.
- **Interfaz:** nueva pestana `Auditoria` (`AuditView.tsx`) con accion, fecha, entidad, actor, resumen de detalles, actualizacion y "Cargar mas eventos"; integrada en el `tablist` accesible y escaneada por axe en el E2E.
- **Pruebas:** 2 pruebas backend en `test_audit.py`, contrato de tipos ampliado (131 pruebas backend aprobadas y 2 opt-in omitidas en total), 1 prueba Vitest nueva (24 en total) y E2E en verde.
- **Documentacion:** ADR-0015 y actualizacion de `API.md`, `FRONTEND.md`, `TEST_PLAN.md`, `INDEX.md`, `AGENTS.md`, `README.md` y `audit/2026-12-16-robustness-pass.md`.

### Añadido y corregido (2026-12-17 - CRUD de proyectos, archivos y reportes)

- **Proyectos (P2-4):** `PATCH /api/v1/projects/{project_id}` edita `name`, `description`, `disciplines` y `status` (`active`/`archived`), reescribe el manifiesto y audita `project.updated`; `DELETE /api/v1/projects/{project_id}` elimina el proyecto y su directorio local, audita `project.deleted` y responde `409` si hay tareas activas.
- **Archivos:** `DELETE /api/v1/files/{file_id}` borra registro, versiones, `originals/`, `working/` y manifiesto; conserva el historial de analisis y los reportes con `file_id: null`, audita `file.deleted` y responde `409` con tareas activas.
- **Reportes:** `DELETE /api/v1/reports/{report_id}` elimina el reporte y sus archivos JSON/CSV/XLSX, limpia `report_id`/`report_formats` en la tarea y audita `report.deleted`.
- **Interfaz:** `ProjectHeader.tsx` integra edicion, archivado/reactivacion y eliminacion con confirmacion; el sidebar marca proyectos archivados; `FileWorkspace` y `ReportsView` eliminan archivos y reportes con confirmacion y refrescan la actividad.
- **Pruebas:** 6 pruebas backend en `test_crud.py`, contrato de tipos ampliado con `ProjectUpdate` (128 pruebas backend aprobadas y 2 opt-in omitidas en total), 2 pruebas Vitest nuevas (23 en total) y E2E en verde.
- **Documentacion:** ADR-0014 y actualizacion de `API.md`, `FRONTEND.md`, `TEST_PLAN.md`, `INDEX.md`, `AGENTS.md`, `README.md` y `audit/2026-12-16-robustness-pass.md`.

### Añadido y corregido (2026-12-17 - Visor geometrico 2D de solo lectura)

- **Endpoint de vista previa (P2-6):** `GET /api/v1/tasks/{task_id}/geometry` recalcula contornos linealizados desde la copia de trabajo (sin persistir vertices ni modificar el DXF), con unidades `$INSUNITS`, tolerancia, limites, capas, advertencias y truncado a 200 contornos / 2000 puntos por contorno; `409` si el analisis no esta completado y `404` si falta la tarea o la copia de trabajo.
- **Visor SVG:** `GeometryViewer.tsx` muestra los contornos con color por capa, relleno para contornos validos cerrados, linea discontinua para abiertos o invalidos, handles opcionales y casillas de capas; se integra en `AnalysisView` para analisis completados con reintento ante error y aviso de truncado.
- **Pruebas:** 3 pruebas backend en `test_geometry_preview.py`, contrato de tipos ampliado a `GeometryPreview` (121 pruebas backend aprobadas y 2 opt-in omitidas en total), 4 pruebas Vitest en `GeometryViewer.test.tsx` (21 frontend en total) y E2E con axe incluyendo la alternancia de capas del visor.
- **Documentacion:** ADR-0013 y actualizacion de `API.md`, `FRONTEND.md`, `TEST_PLAN.md`, `ENVIRONMENT.md`, `INDEX.md`, `AGENTS.md`, `README.md` y `audit/2026-12-16-robustness-pass.md`.

### Añadido y corregido (2026-12-17 - PostgreSQL en CI y prueba de humo)

- **Job `postgres` (P1-5):** `.github/workflows/ci.yml` levanta `postgres:16` y ejecuta `alembic upgrade head`, `downgrade base` y `upgrade head` sobre una base vacia.
- **Prueba opt-in:** `apps/backend/tests/test_postgres.py` (activa con `ARQAI_TEST_POSTGRES=1` y `DATABASE_URL=postgresql+psycopg://...`) verifica tablas migradas, readiness, proyecto, carga de FX-01, analisis asincrono, reportes, descarga XLSX e historial de tareas. En local se omite por defecto.
- **Pruebas:** 114 pruebas backend aprobadas y 2 opt-in omitidas (Ollama y PostgreSQL), 17 pruebas frontend Vitest y 1 E2E Playwright con axe; `ruff`, `mypy`, `tsc`, ESLint, Prettier y build con presupuesto en verde.
- **Documentacion:** ADR-0012 y actualizacion de `TEST_PLAN.md`, `ENVIRONMENT.md`, `README.md`, `AGENTS.md`, `INDEX.md` y `audit/2026-12-16-robustness-pass.md`.

### Añadido y corregido (2026-12-17 - Accesibilidad automatizada con axe en E2E)

- **Auditoria axe (P1-10):** `@axe-core/playwright` escanea con WCAG 2.1 A/AA el inicio, el workspace con analisis, Reportes y Asistente dentro de `apps/frontend/e2e/flow.spec.ts`; cualquier violacion falla la suite E2E. El primer escaneo detecto contraste insuficiente en `.pill--warning` (4.28:1) y se corrigio `--warning` a `#7f5600`.
- **Teclado en navegador real:** el E2E valida `ArrowRight`, `End` y `Home` en el `tablist` con `aria-selected` y foco en la pestana activa.
- **Foco visible:** regla global `:focus-visible` con anillo `--accent` y variante clara sobre la cabecera oscura.
- **Pruebas:** 114 pruebas backend aprobadas (+1 opt-in de Ollama omitida), 17 pruebas frontend Vitest y 1 E2E Playwright con 4 escaneos axe aprobados; `ruff`, `mypy`, `tsc`, ESLint, Prettier y build con presupuesto en verde.
- **Documentacion:** ADR-0011 y actualizacion de `FRONTEND.md`, `ENVIRONMENT.md`, `TEST_PLAN.md`, `INDEX.md` y `audit/2026-12-16-robustness-pass.md`.

### Añadido y corregido (2026-12-17 - Lint, formato y presupuesto de bundle en frontend)

- **ESLint 10 flat (P1-6):** `apps/frontend/eslint.config.js` con `@eslint/js`, `typescript-eslint`, `eslint-plugin-react-hooks` y `eslint-plugin-react-refresh`; `npm run lint` sin errores. Se corrigio un `no-useless-assignment` en `api.ts` y se documento con `eslint-disable` acotado el reinicio de estado al cambiar de proyecto en `App.tsx`.
- **Prettier 3:** `.prettierrc.json` y `.prettierignore`; `npm run format`/`format:check`; formato aplicado a `src/`, `e2e/` y archivos de configuracion.
- **Presupuesto de bundle:** `apps/frontend/scripts/check-bundle.mjs` se ejecuta al final de `npm run build` y falla si el total gzip de `dist/assets` supera 150 kB JS o 30 kB CSS; tambien disponible con `npm run bundle:check`.
- **CI y scripts:** `.github/workflows/ci.yml` y `scripts/check.ps1` ejecutan `lint` y `format:check` antes de typecheck, pruebas y build.
- **Pruebas:** 114 pruebas backend aprobadas (+1 opt-in de Ollama omitida), 17 pruebas frontend Vitest y 1 E2E Playwright aprobadas; `ruff`, `mypy`, `tsc`, ESLint, Prettier, build con presupuesto y E2E en verde.
- **Documentacion:** ADR-0010 y actualizacion de `FRONTEND.md`, `ENVIRONMENT.md`, `TEST_PLAN.md`, `README.md`, `AGENTS.md`, `CONTRIBUTING.md`, `INDEX.md` y `audit/2026-12-16-robustness-pass.md`.

### Añadido y corregido (2026-12-17 - Retencion, limpieza y deduplicacion por hash)

- **Deduplicacion por hash (P1-8):** `POST /api/v1/projects/{project_id}/files` reutiliza el registro existente si el proyecto ya tiene un archivo con el mismo SHA-256 (misma respuesta `201`, mismo `id`), descarta el temporal y audita `file.deduplicated`; no crea otra copia en `originals/`, `working/` ni `manifests/`. El mismo contenido en otro proyecto crea un registro independiente.
- **Politica de retencion:** nuevas variables `RETENTION_DAYS=30` y `RETENTION_KEEP_LATEST=1` en `.env.example`. `app/services/retention.py` separa `plan_cleanup` (solo lectura) de `apply_cleanup`; conserva los ultimos `RETENTION_KEEP_LATEST` analisis por archivo, elimina tareas `analyze_dxf` terminales antiguas con sus reportes y archivos JSON/CSV/XLSX, limpia `chat_messages.context_task_id`, borra huerfanos y temporales `.upload-*.tmp` antiguos y registra auditoria `retention.cleanup`; nunca toca `originals/` ni manifiestos.
- **Comando de limpieza:** `scripts/cleanup.py` y `scripts/cleanup.ps1` simulan por defecto; `--apply` exige escribir `CONFIRMAR`, `--yes` omite la confirmacion, `--json` devuelve el resultado estructurado y se pueden sobrescribir `--days`, `--keep-latest`, `--database-url` y `--storage-root`.
- **Pruebas:** 114 pruebas backend aprobadas (+1 opt-in de Ollama omitida), 17 pruebas frontend Vitest y 1 E2E Playwright aprobadas; nuevas pruebas de deduplicacion en `test_files.py` y de plan/aplicacion, huerfanos, CLI y validaciones en `test_retention.py`.
- **Documentacion:** ADR-0009, `docs/development/RETENTION.md` y actualizacion de `API.md`, `TEST_PLAN.md`, `ENVIRONMENT.md`, `README.md`, `AGENTS.md`, `INDEX.md` y `audit/2026-12-16-robustness-pass.md`.

### Añadido y corregido (2026-12-17 - E2E Playwright, contrato de tipos y CI ampliada)

- **E2E automatizado (P1-4):** `apps/frontend/e2e/flow.spec.ts` con Playwright valida el flujo real en navegador contra el build servido por FastAPI: crear proyecto, cargar `fx01_rect_closed_m.dxf`, esperar el analisis asincrono, comprobar 20 m² / 18 m sin advertencias, descargar el reporte XLSX, recargar y recuperar actividad/resultado.
- **Servidor E2E aislado:** `scripts/e2e_server.py` crea SQLite y almacenamiento temporales, aplica `alembic upgrade head`, deshabilita IA y no lee ni modifica `data/` ni `.env`; `apps/frontend/e2e/start-server.mjs` lo arranca desde Playwright (`playwright.config.ts`).
- **Contrato de tipos (P1-3):** `apps/backend/tests/test_frontend_contract.py` comprueba que los campos de los esquemas Pydantic usados por la UI existan en `apps/frontend/src/types.ts` y que OpenAPI exponga `202` en analisis, `POST /tasks/{task_id}/cancel` y `progress`.
- **CI y scripts:** nuevo job `e2e` en `.github/workflows/ci.yml` (Python 3.13, Node 22, Chromium y `npm run test:e2e`); `npm run test:e2e` compila y ejecuta Playwright; `scripts/check.ps1 -WithE2E` agrega la verificacion E2E opcional; `.gitignore` excluye `playwright-report/` y `test-results/`.
- **Pruebas:** 108 pruebas backend aprobadas (+1 opt-in de Ollama omitida), 17 pruebas frontend Vitest y 1 E2E Playwright aprobadas.
- **Documentacion:** ADR-0008 y actualizacion de `FRONTEND.md`, `TEST_PLAN.md`, `ENVIRONMENT.md`, `README.md`, `AGENTS.md`, `CONTRIBUTING.md`, `INDEX.md`, `tests/README.md` y `audit/2026-12-16-robustness-pass.md`.

### Añadido y corregido (2026-12-17 - Analisis DXF asincrono, progreso y cancelacion)

- **Cola de analisis en proceso (P0-2):** `app/services/analysis_jobs.py` (`AnalysisJobRunner`) ejecuta los analisis DXF en un `ThreadPoolExecutor` acotado por `ANALYSIS_MAX_WORKERS` (2 por defecto), con sesion SQLAlchemy propia por trabajo y apagado ordenado en el `lifespan`.
- **Contrato asincrono:** `POST /api/v1/files/{file_id}/analyze` ahora responde `202 Accepted` con la tarea en `pending`; `GET /api/v1/tasks/{task_id}` permite consultar el avance y el resultado final. Estados `pending`, `running`, `cancelling`, `cancelled`, `completed`, `completed_with_warnings` y `failed`.
- **Progreso por etapas:** campo opcional `progress` en `TaskResponse` y `TaskListItem` (`queued`, `reading_dxf`, `analyzing_geometry`, `writing_reports`, `done`, `failed`, `cancelled`, `cancelling`), almacenado en `task.input_data` sin migracion.
- **Cancelacion cooperativa:** `POST /api/v1/tasks/{task_id}/cancel` cancela tareas pendientes y solicita detener las que estan en ejecucion; el analisis comprueba la senal por etapa y por contorno/superposicion, elimina reportes parciales y audita `task.cancel_requested` y `task.cancelled`. Cancelar una tarea terminada devuelve `409 conflict`.
- **Recuperacion:** `recover_interrupted_tasks` incluye tambien el estado `cancelling` al marcar tareas interrumpidas por un reinicio.
- **Interfaz web:** polling cada 400 ms hasta estado terminal con proteccion contra carreras y cambio de proyecto, tarjeta de progreso con etapa y boton "Cancelar analisis", avisos diferenciados para completado/fallido/cancelado y refresco de la actividad. `AnalysisView` distingue tareas fallidas o canceladas.
- **Scripts:** `scripts/demo_seed.py` espera la finalizacion de la tarea tras el `POST` antes de descargar el reporte.
- **Pruebas:** 84 pruebas backend aprobadas (+1 opt-in de Ollama omitida) y 17 frontend aprobadas; nuevas pruebas de flujo pendiente->completado, fallo con limpieza de reportes, cancelacion en ejecucion y pendiente, conflicto al cancelar una tarea terminada, polling y cancelacion en la UI.
- **Documentacion:** ADR-0007, actualizacion de `API.md`, `ARCHITECTURE.md`, `DATA_MODEL.md`, `FRONTEND.md`, `TEST_PLAN.md`, `ENVIRONMENT.md`, `README.md`, `AGENTS.md`, `INDEX.md`, `audit/2026-12-16-robustness-pass.md` y `.env.example`.

### Añadido y corregido (2026-12-16 - Robustez operativa, acceso local y experiencia)

- **Acceso local seguro por defecto:** middleware que solo acepta clientes loopback (`127.0.0.1`/`::1`) salvo `ALLOW_REMOTE=true`; token opcional por `API_TOKEN` con cabeceras `X-API-Token` o `Authorization: Bearer` (comparacion en tiempo constante), exento en `/api/v1/health*`.
- **Observabilidad y salud real:** `X-Request-ID` en todas las respuestas, `request_id` en el sobre de error, logs de acceso con duracion y `GET /api/v1/health/live` y `GET /api/v1/health/ready` (comprueba base de datos y escritura en almacenamiento, devuelve 503 si algo falla).
- **Recuperacion de tareas:** al arrancar, las tareas `pending`/`running` dejadas por un reinicio se marcan como `failed` (`interrupted`) y se audita `task.interrupted`.
- **Limites que evitan bloqueos:** el chequeo de autointerseccion omite el costo O(n^2) por encima de `ANALYSIS_MAX_SELF_INTERSECTION_EDGES` y el de superposiciones por encima de `ANALYSIS_MAX_OVERLAP_CONTOURS`/`ANALYSIS_MAX_OVERLAP_EDGES`; en ambos casos se mantienen las areas individuales y se emite una advertencia explicita (`self_intersection_check_skipped`, `overlap_check_skipped`). La linealizacion de contornos se calcula una sola vez por contorno.
- **Fallo de reportes sin archivos huerfanos:** si el analisis falla durante la generacion, se eliminan los reportes parciales y se revierte la transaccion.
- **Asistente IA mas robusto:** semaforo configurable (`AI_MAX_CONCURRENT_REQUESTS`) con espera acotada (`AI_QUEUE_TIMEOUT_SECONDS`) y respuesta 503 `ai_busy`; se acepta `AI_PROVIDER=ollama` como alias de `local`.
- **Validacion DXF por streaming:** la comprobacion inicial de contenido lee solo una cabecera acotada en lugar de cargar el archivo completo en memoria.
- **Interfaz web:** el chat restaura el historial por proyecto desde el backend y ofrece "Nueva conversacion"; pestanas accesibles con `aria-controls`, foco y flechas/Home/End; `ErrorBoundary` con recarga y copia de diagnostico para evitar pantallas en blanco.
- **Actividad paginada en la interfaz:** historial de analisis y reportes cargan la primera pagina (20) y ofrecen "Cargar mas" con el conteo parcial (`X de Y`), usando `limit`/`offset` ya expuestos por la API.
- **Respaldo y restauracion verificables:** `scripts/backup.ps1`, `scripts/restore.ps1` y `scripts/backup_restore.py` crean un ZIP con `manifest.json` (SHA-256 por archivo, bases SQLite con `integrity_check`), restauran solo tras validar rutas/checksums/integridad, exigen `--force` sobre `data/` no vacio y guardan un respaldo previo en `backups/pre-restore/`. PostgreSQL se advierte y queda fuera (usar `pg_dump`); `backups/` se ignora en Git. Guia en `docs/development/BACKUP.md`.
- **Integracion continua:** workflow `.github/workflows/ci.yml` con pytest, Ruff y mypy en Python 3.13 y typecheck, Vitest y build en Node 22.
- **Pruebas:** 79 pruebas backend aprobadas (+1 opt-in de Ollama omitida) y 15 frontend aprobadas; se agregaron pruebas de acceso remoto/token, readiness, request ID, recuperacion de tareas, limites de analisis, alias de proveedor, respaldo/restauracion y `ErrorBoundary`/historial de chat/navegacion de pestanas/paginacion.
- **Documentacion:** ADR-0006, informe de avance `docs/audit/2026-12-16-robustness-pass.md`, guia de respaldo `docs/development/BACKUP.md`, actualizacion de `API.md`, `ARCHITECTURE.md`, `FRONTEND.md`, `ENVIRONMENT.md`, `TEST_PLAN.md`, `INDEX.md`, `AGENTS.md` y `README.md`.

### Añadido (2026-12-15 - Herramientas de desarrollo, skills y auditoria)

- Skills del proyecto en `.opencode/skills/`: `arqai-project` (flujo, mapa y checklist), `arqai-dxf-geometry` (unidades, geometria, fixtures y reportes) y `arqai-frontend` (UI, API y pruebas).
- `AGENTS.md` y `CONTRIBUTING.md` con reglas no negociables, comandos, mapa de responsabilidades, flujo de cambio y errores frecuentes.
- `docs/INDEX.md`: indice de lectura por perfil, inventario documental y reglas de mantenimiento.
- Auditoria `docs/audit/2026-12-15-product-and-engineering-audit.md`: estado verificado, puntajes, hallazgos P0/P1/P2, brechas de facilidad de uso, hoja de ruta y metricas.
- Scripts `setup.ps1` (entorno idempotente), `dev.ps1` (backend + Vite con limpieza), `check.ps1` (pytest, Ruff, mypy, typecheck, Vitest y build) y `demo_seed.py` (proyecto demo con FX-01 y reporte).
- `.editorconfig` y `.gitattributes` para normalizar texto; `*.dxf -text` protege los hashes de los fixtures frente a conversiones CRLF.
- `tests/README.md` con la regla de organizacion de pruebas y fixtures.
- README actualizado: inicio rapido con scripts, estructura real, skills y enlaces a la auditoria.

### Añadido (2026-12-15 - Fase 1, Dia 10: interfaz web e integracion)

- Aplicacion `apps/frontend` con React 19, TypeScript estricto y Vite 8; sin framework de UI adicional para mantener el build local y auditable.
- Panel de proyectos con creacion, descripcion y disciplinas; seleccion persistente durante la sesion.
- Carga de DXF con validacion `.dxf`, analisis automatico posterior y visualizacion de resumen, areas/perimetros, advertencias, inventario (entidades, capas, textos, bloques y cotas), fuente, hash, unidades y tolerancia.
- Historial de analisis por proyecto y descarga de reportes JSON/CSV/XLSX desde la tarjeta de resultados y la pestana de reportes.
- Asistente integrado con selector de contexto (ultimo analisis, tarea o reporte), consentimiento explicito, historial de la conversacion, metadatos de lo enviado al modelo, estados de Ollama y mensajes de error accionables.
- Endpoints `GET /api/v1/projects/{id}/tasks` y `GET /api/v1/projects/{id}/reports` con paginacion para recuperar la actividad tras recargar la pagina.
- Servido de la interfaz compilada desde FastAPI en `/app/` (redireccion desde `/`); el build usa rutas relativas y el mismo origen de la API. En desarrollo Vite sirve en `127.0.0.1:5173` contra el backend en `8000`.
- Inventario de capas completo: incluye capas referenciadas por entidades aunque no existan en la tabla `LAYER` del DXF, marcadas como `defined_in_table=false` y "capa implicita" en la interfaz; el reporte Excel agrega la columna correspondiente.
- Pruebas frontend con Vitest, jsdom y Testing Library: 5 pruebas de integracion de la aplicacion (carga, creacion, carga/analisis de DXF, chat con contexto y error 503) y 5 de formateo. Backend: 56 pruebas aprobadas.
- Validacion E2E en navegador real: proyecto existente, analisis FX-01 (20 m², 18 m), reportes descargables y respuesta de `qwen3.5:4b` en 4,3 s citando area, perimetro y limites.
- Documentacion: `docs/development/FRONTEND.md`, `docs/api/API.md`, `docs/TEST_PLAN.md`, `docs/architecture/ARCHITECTURE.md`, `docs/development/ENVIRONMENT.md` y ADR-0005.

### Añadido (2026-12-15 - Fase 1, Dia 9: asistente IA local)

- Paquete `packages/ai`: contrato `ChatProvider`/`ChatMessage`/`ChatResult`, error controlado `AIProviderError` y proveedor `OllamaProvider` sobre `/api/chat` (sin SDK adicional, con `think` configurable, timeout, modelo y `keep_alive`).
- Configuracion `OLLAMA_MODEL=qwen3.5:4b`, `OLLAMA_THINK=false`, `OLLAMA_TIMEOUT_SECONDS`, `AI_ENABLED`, `AI_TEMPERATURE`, `AI_NUM_PREDICT`, `AI_MAX_CONTEXT_CHARS` y `AI_MAX_HISTORY_MESSAGES`.
- Migracion `0003_chat_messages` y tabla `chat_messages` (conversacion por proyecto, rol, contenido, proveedor/modelo, tarea de contexto y metadatos).
- Servicio `assistant`: construye un **contexto verificado y acotado** desde `tasks`/`reports` (fuente, hash, unidades, resumen, areas validas, advertencias e inventario), sin leer ni enviar el DXF completo; selecciona el ultimo analisis si no se indica tarea; incorpora historial reciente.
- Endpoint `POST /api/v1/projects/{id}/chat` con consentimiento de contexto (`include_analysis_context`), `task_id`/`report_id` opcionales y respuesta con proveedor, modelo, uso, contexto enviado y advertencias.
- Endpoints `GET /api/v1/projects/{id}/chat/history` y `GET /api/v1/ai/status` (estado del proveedor, modelos instalados y disponibilidad del modelo configurado).
- Auditoria `assistant.chat` y `assistant.chat_failed` sin almacenar contenido sensible en el evento; errores 503 `ai_unavailable` cuando Ollama no responde o el modelo no esta disponible.
- Pruebas: 11 pruebas deterministas con proveedor falso (contexto, historial, aislamiento por proyecto, validaciones, fallos y estado) y 1 prueba de integracion real con Ollama (opt-in `ARQAI_TEST_OLLAMA=1`).
- Validacion real: Ollama 0.40.21 y modelo `qwen3.5:4b` sobre NVIDIA RTX 4060; respuesta en ~7 s con `OLLAMA_THINK=false`.
- Documentacion: `docs/api/API.md`, `docs/DATA_MODEL.md`, `docs/TEST_PLAN.md`, `docs/development/ENVIRONMENT.md` y ADR-0004.

### Añadido (2026-12-15 - Fase 1, Dias 6-8: CAD/DXF, geometria y reportes)

- Paquete `packages/geometry`: polilineas 2D con soporte exacto de arcos (bulge), area por shoelace + segmento circular, perimetro, deteccion de autointersecciones, contornos degenerados, superposiciones, forma canonica para duplicados y conversion explicita de unidades DXF (`$INSUNITS`); tolerancia documentada `1e-6`.
- Paquete `packages/document_processing`: inventario DXF con ezdxf (unidades, version, capas, conteo de entidades, textos, bloques anidados e inserciones, cotas, polilineas, limites del dibujo y posibles duplicados).
- Paquete `packages/reporting`: reporte de areas en CSV y Excel con resumen, fuente, SHA-256, unidades, tolerancia, metodo, advertencias y nota de alcance (area geometrica, no area util).
- Migracion `0002_tasks_reports` con tablas `tasks`, `task_runs` y `reports`; modelos ORM asociados.
- Endpoint `POST /api/v1/files/{id}/analyze` (modo read-only) con opciones, contrato de tarea, persistencia y auditoria.
- Endpoints `GET /api/v1/tasks/{id}`, `POST /api/v1/tasks/{id}/approve`, `GET /api/v1/reports/{id}` y `GET /api/v1/reports/{id}/download?format=json|csv|xlsx`.
- Fixtures DXF de referencia FX-01 a FX-10 generadas por `infrastructure/scripts/generate_dxf_fixtures.py` en `tests/fixtures/dxf/`.
- Pruebas: 12 pruebas unitarias de geometria y 14 de integracion de analisis/reportes; total del proyecto 43 pruebas aprobadas.
- Documentacion: `docs/TEST_PLAN.md` actualizado, `docs/api/API.md`, `docs/DATA_MODEL.md` y ADR-0003.

### Añadido (2026-12-15 - Fase 1, Dias 3-5)

- Backend FastAPI con fabrica de aplicacion, configuracion Pydantic (`Settings`), logging centralizado y manejo de errores con sobre `{"error": {...}}`.
- `GET /api/v1/health`.
- Persistencia SQLAlchemy 2 + Alembic (migracion `0001_initial`) con tablas `projects`, `files`, `file_versions` y `audit_events`; SQLite local como alternativa a PostgreSQL (ADR-0002).
- Endpoints `POST /api/v1/projects`, `GET /api/v1/projects` (paginado), `GET /api/v1/projects/{id}`.
- Carga segura de DXF: `POST /api/v1/projects/{id}/files` con saneamiento de nombre, lista de extensiones permitidas (`.dxf`), limite `MAX_UPLOAD_MB`, validacion de contenido real con ezdxf, hash SHA-256, original en `originals/`, copia en `working/` y manifiesto en `manifests/`; eventos de auditoria.
- `GET /api/v1/projects/{id}/files` y `GET /api/v1/files/{id}`.
- Pruebas automatizadas (17) de salud, proyectos, errores, paginacion, seguridad de rutas, carga valida y rechazos (extension, contenido falso, vacio, tamano).
- Documentacion: `docs/api/API.md`, `docs/DATA_MODEL.md`, ADR-0002 y actualizacion de README/ENVIRONMENT.
- Dependencia `python-multipart` y actualizacion de `infrastructure/scripts/requirements.lock.txt`.

### Añadido (2026-12-15 - Fase 0)

- Estructura inicial del repositorio segun el Master Plan §24 (`apps/`, `packages/`, `agents/`, `integrations/`, `infrastructure/`, `knowledge/`, `data/`, `tests/`, `docs/`).
- Control de versiones Git inicializado (rama `main`).
- `.gitignore` con exclusion de secretos, entornos virtuales, datos de proyectos y archivos privados.
- `.env.example` con las variables de entorno del Master Plan §25.1.
- `pyproject.toml` con dependencias base, dependencias de desarrollo y configuracion de pytest, Ruff y mypy.
- `README.md` con proposito, principios, estado y estructura.
- `REQUIREMENTS.md` con casos de uso P0 (UC-001 a UC-007), requisitos funcionales y no funcionales.
- `docs/architecture/ARCHITECTURE.md` con arquitectura logica inicial.
- `docs/TEST_PLAN.md` con estrategia de pruebas y especificacion de fixtures DXF de referencia.
- `docs/development/ENVIRONMENT.md` con registro de versiones del equipo y bloqueos detectados.
- ADR-0001: monolito modular, local-first y procesamiento determinista.
- Entorno virtual `.venv` (Python 3.13.17) con dependencias instaladas y validadas; versiones congeladas en `infrastructure/scripts/requirements.lock.txt`.
