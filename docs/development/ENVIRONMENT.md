# ARQ-AI - Registro del entorno

**Fecha de registro:** 2026-12-15\
**Equipo:** Estacion de trabajo local del proyecto

## 1. Sistema operativo y herramientas base

| Componente | Version detectada | Estado |
| --- | --- | --- |
| Sistema operativo | Windows 11 Pro (10.0.26300, 64 bits) | OK |
| Python | 3.13.17 (unica version instalada: `py -3.13`) | OK con observacion |
| Node.js | v24.19.0 (LTS actual) | OK |
| npm | 11.17.0 | OK |
| Frontend | React 19.3.1, Vite 8.4.4, TypeScript 5.9.3, Vitest 5.1.2 | OK, validado el 2026-12-15 |
| Git | 2.47.1.windows.1 | OK, repositorio inicializado en rama `main` |
| VS Code | Instalado (`code.cmd`) | OK |
| Ollama | Cliente/servidor 0.40.21; modelos `qwen3.5:4b` y `qwen2.5-coder:7b` instalados | OK, validado el 2026-12-15 |

**Observacion Python:** el Master Plan recomienda Python 3.12 o version compatible validada. La maquina tiene 3.13.17. Dependencias como FastAPI, Pydantic, SQLAlchemy 2.1+, ezdxf, pandas, numpy, openpyxl y PyMuPDF soportan 3.13; se validara su instalacion en la Fase 1 y se congelaran versiones en el archivo de dependencias. Si alguna dependencia falla, se instalara Python 3.12 en un entorno dedicado.

## 2. Software CAD/BIM/MEP

| Software | Version detectada | Estado |
| --- | --- | --- |
| AutoCAD | No detectado en `C:\Program Files\Autodesk` ni en registro | Bloqueo para Nivel B/C (AutoLISP/.NET); no afecta Nivel A (DXF con ezdxf) |
| Revit | No detectado | Pendiente para Fase 4 |
| SketchUp | No detectado | Pendiente para Fase 5 |

Las integraciones con AutoCAD, Revit y SketchUp quedan condicionadas a contar con licencias e instalacion valida. El MVP P0 (DXF + geometria + reportes + chat) no depende de ellas.

## 3. Infraestructura y datos

| Componente | Estado | Alternativa compatible propuesta |
| --- | --- | --- |
| Docker Desktop | No instalado | PostgreSQL portatil o instalador nativo de PostgreSQL en Windows; para desarrollo inicial, SQLite via SQLAlchemy manteniendo migraciones Alembic y dialecto compatible |
| PostgreSQL / psql | No instalado | Instalacion nativa (EDB/PostgreSQL Windows) antes de la Fase 1 si se requiere fidelidad total |
| pgvector | Pendiente (requiere PostgreSQL) | Fase 7 (RAG) |
| Ollama en ejecucion | Validado en el Dia 9 (`ollama serve` en `127.0.0.1:11434`) | Modelo por defecto `qwen3.5:4b`; alternativa `qwen2.5-coder:7b` |

## 4. Registro de decisiones operativas

- **2026-12-15:** Se usara Python 3.13.17 para el entorno virtual local; se declara `requires-python >=3.12` en `pyproject.toml`.
- **2026-12-15:** El bloqueo de Docker/PostgreSQL se documenta y se resolvera en el Dia 4 con una de las alternativas indicadas.
- **2026-12-15:** La ausencia de AutoCAD/Revit/SketchUp no bloquea las fases 1-2 (backend, DXF, geometria, reportes).

## 5. Validacion del entorno virtual (2026-12-15)

- Se creo `.venv` con Python 3.13.17 y se instalo el proyecto en modo editable con dependencias y herramientas de desarrollo (`pip install -e ".[dev]"`).
- Todas las dependencias base importan correctamente en Python 3.13: `fastapi`, `pydantic`, `sqlalchemy`, `ezdxf`, `pandas`, `numpy`, `openpyxl`, `pymupdf`, `docx`, `pytest`, `httpx`, `ruff`, `mypy`.
- Las versiones instaladas quedaron congeladas en `infrastructure/scripts/requirements.lock.txt`.
- Aun no existen pruebas ni codigo de aplicacion: se ejecutaran a partir de la Fase 1.

## 6. Fase 1 - Dias 3 a 5 (2026-12-15)

- **Persistencia:** ante la ausencia de PostgreSQL/Docker se adopto SQLAlchemy 2 + Alembic con SQLite local (`DATABASE_URL=sqlite:///./data/arqai_dev.db` en `.env` local, ignorado por Git) y PostgreSQL como objetivo (ADR-0002). Se aplico `alembic upgrade head` sobre `data/arqai_dev.db`: tablas `projects`, `files`, `file_versions`, `audit_events` y `alembic_version`.
- **Dependencia agregada:** `python-multipart` (necesaria para cargas `multipart/form-data` de FastAPI); archivo de bloqueo actualizado.
- **Backend:** FastAPI con `/api/v1/health`, proyectos (`POST/GET /projects`, `GET /projects/{id}`) y archivos (`POST/GET /projects/{id}/files`, `GET /files/{id}`).
- **Smoke test real:** servidor Uvicorn levantado en `127.0.0.1:8011` con `--app-dir apps/backend`; `GET /api/v1/health` respondio `{"status":"ok","app":"ARQ-AI","version":"0.0.0","environment":"development"}`.
- **Calidad:** `pytest` (17 pruebas aprobadas), `ruff check .` y `mypy .` sin errores.
- **Pendiente:** Ollama no se inicio ni se descargo modelo; se abordara en el Dia 9. PostgreSQL real sigue pendiente de instalacion.

## 7. Fase 1 - Dias 6 a 8 (2026-12-15)

- **Fixtures DXF:** generadas con ezdxf 1.4.5 mediante `infrastructure/scripts/generate_dxf_fixtures.py`; 10 archivos en `tests/fixtures/dxf/` (FX-01 a FX-10), version DXF AC1024 (R2010). Resultados esperados documentados y congelados en `docs/TEST_PLAN.md` y en las pruebas.
- **Motor geometrico:** `packages/geometry` con soporte de arcos (bulge), tolerancia `1e-6`, deteccion de autointersecciones y superposiciones, y conversion explicita de unidades. Las intersecciones/overlaps con arcos se evaluan con linealizacion angular <= 5 grados (ADR-0003).
- **Reportes:** `packages/reporting` genera CSV (UTF-8 con BOM) y XLSX (Resumen, Areas, Capas, Bloques, Textos, Inventario, Advertencias).
- **Persistencia:** migracion `0002_tasks_reports` aplicada a `data/arqai_dev.db`: tablas `tasks`, `task_runs`, `reports`.
- **Calidad:** 43 pruebas aprobadas, `ruff check .` y `mypy .` sin errores.
- **Pendiente:** Ollama y modelo local (Dia 9); interfaz web (Dia 10); validacion de las migraciones en PostgreSQL real.

## 8. Fase 1 - Dia 9 (2026-12-15)

- **Ollama:** servicio 0.40.21 escuchando en `http://127.0.0.1:11434`. Modelos disponibles: `qwen3.5:4b` (3.32 GB, vision + razonamiento) y `qwen2.5-coder:7b` (4.68 GB). Se selecciono `qwen3.5:4b` como modelo por defecto del asistente y se desactivo el razonamiento (`OLLAMA_THINK=false`) porque, con un limite bajo de tokens, el contenido de respuesta puede quedar vacio.
- **Hardware observado:** NVIDIA GeForce RTX 4060 (8 GB, CUDA 13.5) e Intel Core i9-14900K con 32 GB de RAM. El modelo 4B se carga en GPU (~2.5 GB).
- **Prueba real:** pregunta sobre el area/perimetro de FX-01 respondida en ~7 s (274 tokens de salida, `num_predict=400`); prueba automatizada opt-in aprobada en 2.6 s con el modelo ya cargado.
- **Dependencia:** `httpx` se promovio a dependencia de ejecucion (el proveedor Ollama lo usa directamente); `infrastructure/scripts/requirements.lock.txt` se actualizara si cambia la instalacion.
- **Persistencia:** migracion `0003_chat_messages` aplicada a `data/arqai_dev.db`: tabla `chat_messages`.
- **Privacidad:** el asistente solo recibe resumenes de analisis (no DXF completo); `include_analysis_context=false` permite desactivar el contexto; todo el trafico es local.
- **Calidad:** 54 pruebas aprobadas y 1 prueba de integracion real opt-in (`ARQAI_TEST_OLLAMA=1`); `ruff check .` y `mypy .` sin errores.
- **Pendiente:** interfaz web (Dia 10); validacion de las migraciones en PostgreSQL real; medicion de calidad con preguntas de referencia.

## 9. Fase 1 - Dia 10 (2026-12-15)

- **Frontend:** `apps/frontend` con React 19.3.1, TypeScript 5.9.3, Vite 8.4.4 y Vitest 5.1.2. `npm install` agrego 97 paquetes; no se usa framework de UI, router ni CDN.
- **Build:** `npm run build` genera `dist/index.html`, un CSS de ~14.8 kB y un JS de ~252 kB (~78 kB gzip). `tsc --noEmit` sin errores.
- **Integracion:** FastAPI monta `apps/frontend/dist` en `/app/` y `/` redirige alli. Se corrigio el cliente para usar `/api/v1` relativo en build (mismo origen, cualquier puerto) y `http://127.0.0.1:8000/api/v1` en desarrollo.
- **Pruebas:** 10 pruebas frontend aprobadas (5 de integracion de UI y 5 de formateo); backend con 56 pruebas y 1 opt-in de Ollama.
- **Validacion real en navegador:** proyecto existente con FX-01, analisis de 20 m²/18 m, descargas JSON/CSV/XLSX visibles y respuesta de `qwen3.5:4b` en 4,3 s citando area, perimetro y datos faltantes.
- **Accesibilidad:** formularios etiquetados, tablist con `aria-selected`, avisos `alert/status`, diseno responsive y mensajes textuales ademas del color.
- **Pendiente:** autenticacion multiusuario, visor grafico de DXF, restauracion del hilo de chat al recargar, validacion de migraciones en PostgreSQL real y pruebas de regresion con planos reales anonimizados.

## 10. Refuerzo de robustez y acceso local (2026-12-16)

- **Entorno de verificacion:** `.venv` con Python 3.13.14, Node.js v26.15.0 portatil y npm 11.21.3; PostgreSQL y Ollama no se usaron en esta pasada (la prueba real de Ollama sigue siendo opt-in).
- **Nuevas variables en `.env.example`:** `ALLOW_REMOTE=false`, `API_TOKEN=`, `AI_MAX_CONCURRENT_REQUESTS=1`, `AI_QUEUE_TIMEOUT_SECONDS=3`, `ANALYSIS_MAX_SELF_INTERSECTION_EDGES=2000`, `ANALYSIS_MAX_OVERLAP_CONTOURS=300` y `ANALYSIS_MAX_OVERLAP_EDGES=20000`.
- **Backend:** bloqueo de clientes no loopback (403 `remote_not_allowed`), token opcional (401 `unauthorized`), `X-Request-ID` y `request_id` en errores, `GET /health/live` y `GET /health/ready` con comprobacion de base de datos y almacenamiento, recuperacion de tareas interrumpidas al iniciar, semaforo de chat con `ai_busy`, limites de geometria con advertencias explicitas, alias `AI_PROVIDER=ollama`, validacion DXF por cabecera acotada y limpieza de reportes parciales.
- **Frontend:** restauracion del historial de chat por proyecto, boton "Nueva conversacion", pestanas ARIA con navegacion por teclado, `ErrorBoundary` con copia de diagnostico e historial/reportes paginados de 20 en 20 con "Cargar mas".
- **Respaldo y restauracion:** `scripts\backup.ps1`, `scripts\restore.ps1` y `scripts\backup_restore.py` (ZIP con `manifest.json`, SHA-256 por archivo, copia SQLite en linea y `integrity_check`; restauracion validada con respaldo previo obligatorio/conveniente en `backups\pre-restore\`); guia en `docs\development\BACKUP.md`.
- **Calidad:** 79 pruebas backend aprobadas y 1 opt-in de Ollama omitida; 15 pruebas frontend aprobadas; `ruff`, `mypy`, `tsc`, Vitest y build de Vite en verde. Workflow `.github/workflows/ci.yml` creado para ejecutar la misma verificacion en GitHub Actions.
- **Pendiente:** analisis DXF asincrono con polling, respaldos automaticos programados, E2E automatizado, PostgreSQL en CI, retencion de datos y visor geometrico.

## 11. Analisis DXF asincrono (2026-12-17)

- **Nueva variable en `.env.example`:** `ANALYSIS_MAX_WORKERS=2` (tamano del `ThreadPoolExecutor` en proceso para analisis DXF).
- **Backend:** `AnalysisJobRunner` con cola en proceso; `POST /files/{id}/analyze` responde `202 Accepted`; `progress` por etapas en `TaskResponse`/`TaskListItem`; `POST /tasks/{id}/cancel` con cancelacion cooperativa (`cancelling` -> `cancelled`), limpieza de reportes parciales y auditoria `task.cancel_requested`/`task.cancelled`; `recover_interrupted_tasks` cubre tambien `cancelling`.
- **Frontend:** polling cada 400 ms hasta estado terminal, tarjeta de progreso con etapa y boton "Cancelar analisis", avisos diferenciados y refresco de actividad.
- **Scripts:** `scripts/demo_seed.py` espera la finalizacion de la tarea.
- **Calidad:** 84 pruebas backend aprobadas y 1 opt-in de Ollama omitida; 17 pruebas frontend aprobadas; `ruff`, `mypy`, `tsc`, Vitest y build de Vite en verde.
- **Pendiente:** respaldos automaticos programados, E2E automatizado, PostgreSQL en CI, retencion de datos y visor geometrico; la cola es en memoria del proceso y no reanuda tareas interrumpidas.

## 12. E2E Playwright y contrato de tipos (2026-12-17)

- **Dependencia de desarrollo:** `@playwright/test` 1.66.1 en `apps/frontend` (instalado con `PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1`; en local se uso el Chrome instalado con `ARQAI_E2E_CHANNEL=chrome`).
- **E2E:** `apps/frontend/e2e/flow.spec.ts` valida crear proyecto, cargar FX-01, esperar el analisis asincrono, comprobar 20 m² / 18 m sin advertencias, descargar XLSX, recargar y recuperar actividad/resultado. `scripts/e2e_server.py` usa SQLite y almacenamiento temporales, aplica `alembic upgrade head`, deshabilita la IA y escucha en loopback (`127.0.0.1:8010` por defecto).
- **Contrato de tipos:** `apps/backend/tests/test_frontend_contract.py` (24 casos) verifica los campos Pydantic frente a `apps/frontend/src/types.ts` y el OpenAPI (`202` en analisis, cancelacion y `progress`).
- **Vitest:** `vite.config.ts` limita Vitest a `src/**/*.test.{ts,tsx}` para no recoger las pruebas de Playwright en `e2e/`.
- **CI y scripts:** job `e2e` en `.github/workflows/ci.yml` con Chromium; `scripts/check.ps1 -WithE2E` agrega la ejecucion E2E local.
- **Calidad:** 108 pruebas backend aprobadas y 1 opt-in de Ollama omitida; 17 pruebas frontend Vitest y 1 E2E Playwright aprobadas; `ruff`, `mypy`, `tsc`, Vitest, build de Vite y E2E en verde.
- **Pendiente:** respaldos automaticos programados, PostgreSQL en CI, retencion de datos, visor geometrico y ESLint/Prettier en frontend.

## 13. Retencion, limpieza y deduplicacion por hash (2026-12-17)

- **Nuevas variables en `.env.example`:** `RETENTION_DAYS=30` y `RETENTION_KEEP_LATEST=1`.
- **Deduplicacion:** `POST /projects/{id}/files` reutiliza el registro existente si el proyecto ya tiene un archivo con el mismo SHA-256 (mismo `201` e `id`), descarta el temporal y audita `file.deduplicated`; no duplica `originals/`, `working/` ni `manifests/`.
- **Retencion:** `app/services/retention.py` con `plan_cleanup` (dry-run) y `apply_cleanup`; conserva los ultimos `RETENTION_KEEP_LATEST` analisis por archivo, elimina tareas/reportes antiguos y sus archivos JSON/CSV/XLSX, limpia `chat_messages.context_task_id`, borra huerfanos y `.upload-*.tmp` antiguos y registra auditoria `retention.cleanup`. Nunca toca `originals/` ni manifiestos.
- **Scripts:** `scripts/cleanup.py` y `scripts/cleanup.ps1` (simulacion por defecto; `--apply` pide `CONFIRMAR`; `--yes`, `--json`, `--days`, `--keep-latest`, `--database-url` y `--storage-root`).
- **Pruebas:** 114 pruebas backend aprobadas y 1 opt-in de Ollama omitida; 17 pruebas frontend Vitest y 1 E2E Playwright aprobadas; `ruff`, `mypy`, `tsc`, Vitest, build de Vite y E2E en verde.
- **Documentacion:** ADR-0009, `docs/development/RETENTION.md`, `API.md`, `TEST_PLAN.md`, `README.md`, `AGENTS.md`, `INDEX.md`, `CHANGELOG.md` y auditoria de robustez.
- **Pendiente:** respaldos automaticos programados, PostgreSQL en CI, visor geometrico, ESLint/Prettier y CRUD de proyectos/archivos.

## 14. Lint, formato y presupuesto de bundle (2026-12-17)

- **Dependencias de desarrollo:** `eslint` 10.17, `@eslint/js` 10.0, `typescript-eslint` 8.76, `eslint-plugin-react-hooks` 7.1, `eslint-plugin-react-refresh` 0.5, `prettier` 3.10 y `globals` 17.15 en `apps/frontend`.
- **Configuracion:** `eslint.config.js` (flat config con JS/TS, React Hooks y React Refresh) y `.prettierrc.json`/`.prettierignore`; se formateo `src/`, `e2e/` y configuraciones.
- **Scripts:** `npm run lint`, `npm run format`, `npm run format:check`, `npm run bundle:check`; `npm run build` ejecuta `scripts/check-bundle.mjs` al final y falla si el total gzip supera 150 kB JS o 30 kB CSS (actual ~78 kB JS y ~4 kB CSS).
- **CI y check:** el job `frontend` y `scripts/check.ps1` ejecutan lint y formato antes de typecheck, pruebas y build.
- **Calidad:** 114 pruebas backend aprobadas y 1 opt-in de Ollama omitida; 17 pruebas frontend Vitest y 1 E2E Playwright aprobadas; `ruff`, `mypy`, `tsc`, ESLint, Prettier, build con presupuesto y E2E en verde.
- **Documentacion:** ADR-0010, `FRONTEND.md`, `TEST_PLAN.md`, `README.md`, `AGENTS.md`, `CONTRIBUTING.md`, `INDEX.md` y `CHANGELOG.md`.
- **Pendiente:** respaldos automaticos programados, PostgreSQL en CI, visor geometrico, accesibilidad con axe y CRUD de proyectos/archivos.

## 15. Accesibilidad automatizada (2026-12-17)

- **Dependencia de desarrollo:** `@axe-core/playwright` en `apps/frontend` para auditar WCAG 2.1 A/AA sobre el build real en Chrome/Chromium.
- **E2E:** `apps/frontend/e2e/flow.spec.ts` escanea inicio, workspace con analisis, Reportes y Asistente, y valida la navegacion por teclado del `tablist` (flechas, Home, End) con foco y `aria-selected`.
- **Estilos:** `:focus-visible` global con anillo `--accent` y variante clara en la cabecera; `--warning` pasa de `#9a6a09` a `#7f5600` para cumplir contraste 4.5:1 en `.pill--warning`.
- **Calidad:** 114 pruebas backend aprobadas y 1 opt-in de Ollama omitida; 17 pruebas frontend Vitest y 1 E2E Playwright con 4 escaneos axe aprobados; `ruff`, `mypy`, `tsc`, ESLint, Prettier y build con presupuesto en verde.
- **Documentacion:** ADR-0011, `FRONTEND.md`, `TEST_PLAN.md`, `INDEX.md` y `CHANGELOG.md`.
- **Pendiente:** respaldos automaticos programados, PostgreSQL en CI, visor geometrico y CRUD de proyectos/archivos.

## 16. PostgreSQL en CI (2026-12-17)

- **Job `postgres`:** `.github/workflows/ci.yml` usa el servicio `postgres:16` (`arqai`/`arqai`, base `arqai_test`) con `DATABASE_URL=postgresql+psycopg://arqai:arqai@localhost:5432/arqai_test` y `ARQAI_TEST_POSTGRES=1`.
- **Migraciones:** `python -m alembic upgrade head`, `downgrade base` y `upgrade head` sobre una base vacia.
- **Prueba opt-in:** `apps/backend/tests/test_postgres.py` valida tablas migradas, readiness, proyecto, carga de FX-01, analisis asincrono, reportes, descarga XLSX e historial de tareas; localmente se omite si `ARQAI_TEST_POSTGRES` no es `1`.
- **Local:** sin PostgreSQL/Docker instalados, la prueba no se ejecuto aqui; se valida en el job de CI. `pytest` local reporta 114 aprobadas y 2 omitidas (Ollama y PostgreSQL).
- **Documentacion:** ADR-0012, `TEST_PLAN.md`, `README.md`, `AGENTS.md`, `INDEX.md` y `CHANGELOG.md`.
- **Pendiente:** respaldos automaticos programados, visor geometrico y CRUD de proyectos/archivos.

## 17. Visor geometrico 2D (2026-12-17)

- **Endpoint:** `GET /api/v1/tasks/{task_id}/geometry` recalcula contornos linealizados desde la copia de trabajo (solo lectura), con unidades, tolerancia, limites, capas, advertencias y truncado a 200 contornos / 2000 puntos por contorno.
- **Interfaz:** `GeometryViewer.tsx` dibuja SVG con colores por capa, relleno para contornos validos cerrados, linea discontinua para abiertos o invalidos, handles opcionales y casillas de capas; `AnalysisView` lo integra solo en analisis completados.
- **Calidad:** 121 pruebas backend aprobadas y 2 opt-in omitidas (Ollama y PostgreSQL); 21 pruebas frontend Vitest y 1 E2E Playwright con 4 escaneos axe (incluye el visor y el manejo de capas); `ruff`, `mypy`, `tsc`, ESLint, Prettier y build con presupuesto en verde.
- **Documentacion:** ADR-0013, `API.md`, `FRONTEND.md`, `TEST_PLAN.md`, `INDEX.md`, `README.md`, `AGENTS.md` y `CHANGELOG.md`.
- **Pendiente:** respaldos automaticos programados y CRUD de proyectos/archivos.

## 18. Proximo registro

Al iniciar la Fase 2 se registraran los planos DXF reales anonimizados, la ampliacion de la regresion geometrica, el visor de geometria y las pruebas de aceptacion con usuarios. Tambien se revisara la conveniencia de instalar PostgreSQL nativo.
