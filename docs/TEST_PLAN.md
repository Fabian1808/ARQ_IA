# ARQ-AI - Plan de pruebas

**Version:** 0.3 (Fase 1, Dias 6-10)\
**Referencia:** `ARQ-AI_MASTER_PLAN.md` §9.4 y §21.

## 1. Estrategia

| Nivel | Alcance | Herramienta |
| --- | --- | --- |
| Unitarias | Area, perimetro, conversion de unidades, validacion de esquemas, extensiones, permisos, reportes, formateo | pytest, Vitest |
| Integracion | API + base de datos, procesador DXF, almacenamiento, proveedor IA local, flujos de interfaz | pytest + httpx, Testing Library |
| Regresion | Fixtures DXF de referencia con resultados esperados revisados manualmente | pytest + archivos en `tests/fixtures/` |
| Aceptacion | Criterios del MVP (Master Plan §21.4) | pytest, Vitest, Playwright y validacion manual del flujo |

Toda prueba debe declarar su resultado esperado con tolerancia numerica explicita. La tolerancia por defecto para comparaciones geometricas sera `1e-6` en unidades del dibujo, salvo indicacion contraria en la fixture.

## 2. Fixtures DXF de referencia

Los archivos se generan de forma determinista con `ezdxf` mediante `infrastructure/scripts/generate_dxf_fixtures.py` y se guardan en `tests/fixtures/dxf/`. Cada fixture tuvo su resultado esperado revisado y congelado en las pruebas (`apps/backend/tests/test_geometry.py`, `apps/backend/tests/test_dxf_analysis.py`).

| ID | Fixture | Unidades (`$INSUNITS`) | Contenido | Resultado esperado (tolerancia 1e-6) |
| --- | --- | --- | --- | --- |
| FX-01 | `fx01_rect_closed_m.dxf` | Metros (6) | LWPOLYLINE rectangular cerrada de 5.00 x 4.00 m en capa `MUROS` | Valida; area = 20.00 m2; perimetro = 18.00 m; cerrada = true |
| FX-02 | `fx02_open_polyline_m.dxf` | Metros (6) | Polilinea abierta (4 vertices en L: (0,0)-(3,0)-(3,2)-(0,2)) | Abierta; area no calculable como contorno cerrado; advertencia de contorno abierto; longitud de segmentos = 8.00 m (dato auxiliar) |
| FX-03 | `fx03_arc_bulge_m.dxf` | Metros (6) | Polilinea cerrada de 4.00 x 4.00 m con el lado inferior sustituido por un arco semicircular (bulge = 1, radio 2.00 m) hacia el exterior | Valida; area = 16 + 2*pi = 22.283185307 m2; perimetro = 12 + 2*pi = 18.283185307 m; `has_bulges` = true |
| FX-04 | `fx04_self_intersecting_m.dxf` | Metros (6) | Polilinea cerrada en forma de corbata de boda (0,0)-(4,4)-(4,0)-(0,4) | Cerrada pero autointersectada; invalida para area; se clasifica como observacion con evidencia; area y perimetro = null |
| FX-05 | `fx05_nested_blocks_m.dxf` | Metros (6) | Bloque A (linea + circulo) insertado dentro del bloque B; dos inserciones de B en el layout | Inventario: 2 bloques definidos, 3 inserciones en total (1 en definicion B + 2 en modelo); se detecta anidamiento sin expandir erroneamente el conteo |
| FX-06 | `fx06_rect_closed_mm.dxf` | Milimetros (4) | LWPOLYLINE rectangular cerrada de 5000 x 4000 mm (equivalente a 5.00 x 4.00 m) | Unidades detectadas = mm; area = 20 000 000 mm2 (20.00 m2 tras conversion explicita); perimetro = 18 000 mm (18.00 m); no se asume metros |
| FX-07 | `fx07_open_and_closed_m.dxf` | Metros (6) | Una polilinea cerrada (2.00 x 3.00 m) y una abierta | detectadas = 2; validas = 1; abiertas = 1; area valida = 6.00 m2; perimetro = 10.00 m |
| FX-08 | `fx08_duplicates_m.dxf` | Metros (6) | Dos LINE identicas superpuestas (mismos extremos) y dos polilineas cerradas identicas | Se reportan como posibles duplicados con evidencia (handles); no se elimina nada automaticamente |
| FX-09 | `fx09_texts_out_of_bounds_m.dxf` | Metros (6) | TEXT y MTEXT dentro y fuera de los limites del dibujo/extents | Todos los textos se extraen con posicion, capa y handle; 1 texto fuera de limites se señala como observacion, sin descartarlo |
| FX-10 | `fx10_overlapping_contours_m.dxf` | Metros (6) | Dos polilineas cerradas parcialmente superpuestas (4x4 m desplazada 2 m en X) | Ambas cerradas y validas; se detecta superposicion como geometria sospechosa; no se fusionan ni se suman areas automaticamente |

Notas sobre fixtures:

- FX-03: el rectangulo 4x4 tiene el lado inferior curvo (semicirculo de radio 2 m): area = 16 + 2*pi; perimetro = 3 lados rectos (12 m) + arco (2*pi). La presencia de bulge se verifica explicitamente.
- Los handles concretos dependen del archivo generado; las pruebas comparan estructura y valores, no handles fijos.
- Los dibujos en milimetros y metros son casos obligatorios del Master Plan §9.4.
- Regeneracion: `.\.venv\Scripts\python.exe infrastructure/scripts/generate_dxf_fixtures.py`. Si una fixture cambia, deben actualizarse sus valores esperados en las pruebas y en esta tabla.

## 3. Pruebas unitarias y de integracion implementadas (Fase 1, Dias 6-10 + refuerzo 2026-12-16)

Estado actual: **145 pruebas backend aprobadas** (`pytest`, mas 2 opt-in omitidas por defecto: Ollama real y PostgreSQL), **30 pruebas frontend** (`Vitest`) y **1 flujo E2E** (`Playwright`). El backend incluye pruebas de geometria, integracion de analisis/reportes, analisis asincrono con progreso y cancelacion, asistente IA, acceso local/token, readiness, request ID, recuperacion de tareas, limites de analisis, alias de proveedor, respaldo/restauracion, retencion/limpieza con deduplicacion por hash, CRUD de proyectos/archivos/reportes, versionado de archivos, busqueda y filtros, consulta de auditoria y contrato de tipos con la interfaz. El frontend suma pruebas de historial de chat, navegacion de pestanas, paginacion incremental, `ErrorBoundary`, polling de tareas, cancelacion, visor geometrico 2D, edicion/eliminacion, versionado, auditoria, filtros, carga por arrastre, guia de Ollama, glosario de advertencias y diagnostico copiable; Playwright valida el flujo de aceptacion en navegador real contra el build servido por FastAPI, el visor SVG con alternancia de capas, la carga de una nueva version, la navegacion por teclado, los filtros contra el backend, la ayuda en contexto y la accesibilidad con axe (WCAG 2.1 A/AA).

Cobertura funcional:

- `settings` y `/health` responden con estructura esperada.
- Creacion/listado/consulta de proyecto; UUID y fechas UTC.
- Carga segura: extension no permitida rechazada, archivo corrupto rechazado, limite de tamano aplicado, path traversal rechazado.
- SHA-256 estable; original intacto tras analisis; copia en `working/` creada.
- Polilinea rectangular cerrada en metros y milimetros (FX-01, FX-06).
- Polilinea abierta (FX-02, FX-07).
- Polilinea con arco/bulge (FX-03) con valores exactos `16 + 2*pi` y `12 + 2*pi`.
- Autointerseccion (FX-04).
- Bloques anidados (FX-05).
- Duplicados (FX-08) reportados sin eliminar.
- Textos fuera de limites (FX-09).
- Contornos superpuestos (FX-10).
- Exportacion CSV y Excel legibles con fuente, unidad y advertencias; descarga `json|csv|xlsx`.
- Reporte con hash y version del archivo; opciones que desactivan exportaciones.
- Errores 404/409/422 en tareas, reportes y formatos no soportados.
- Listados `GET /projects/{id}/tasks` y `GET /projects/{id}/reports` con paginacion, alcance por proyecto y 404 si el proyecto no existe.
- Limites de geometria: el chequeo de autointerseccion y el de superposiciones se omiten por encima de los umbrales configurados y emiten `self_intersection_check_skipped` / `overlap_check_skipped` conservando las areas individuales.
- Acceso local: clientes remotos bloqueados con 403 `remote_not_allowed` por defecto; `ALLOW_REMOTE=true` los permite; `API_TOKEN` exige `X-API-Token` o `Authorization: Bearer` en `/api/v1` (salvo salud) y compara en tiempo constante.
- Observabilidad: `X-Request-ID` propagado/eco en cabecera y en el sobre de error; `GET /health/ready` devuelve 200 con DB y storage operativos y 503 cuando la base de datos no se puede abrir; `/health/live` responde siempre.
- Recuperacion: `recover_interrupted_tasks` marca tareas `pending`/`running`/`cancelling` como `failed` con error `interrupted`, cierra `task_runs` y audita `task.interrupted`.
- Analisis asincrono (`apps/backend/tests/test_async_analysis.py`): `POST /files/{id}/analyze` responde `202` con `pending`/`queued` y la tarea termina en segundo plano con `progress = "done"`, `report_id` y auditoria `dxf.analysis_queued`/`dxf.analyzed`/`report.generated`; un fallo en segundo plano deja `failed` sin reportes ni archivos parciales; la cancelacion de una tarea en ejecucion pasa por `cancelling` y termina en `cancelled` sin reportes, con `task_runs` cerrado y auditoria `task.cancel_requested`/`task.cancelled`; la cancelacion de una tarea `pending` es inmediata; cancelar una tarea terminada devuelve `409 conflict`.
- Asistente: el alias `AI_PROVIDER=ollama` es aceptado y el semaforo devuelve 503 `ai_busy` (con auditoria `assistant.chat_busy`) cuando todas las ranuras estan ocupadas.
- Respaldo y restauracion (`apps/backend/tests/test_backup_restore.py`): ida y vuelta con SQLite en WAL y archivos de proyecto, manifiesto con SHA-256, omision de sidecars, negativa sin `--force`, respaldo previo en `pre-restore/`, deteccion de checksum manipulado, rutas con `..` y archivos no declarados, advertencia para PostgreSQL, rechazo de salida dentro de `data/` y flujo CLI.
- Contrato de tipos (`apps/backend/tests/test_frontend_contract.py`): cada campo de los esquemas Pydantic usados por la UI existe en `apps/frontend/src/types.ts`; OpenAPI expone `202` en `POST /files/{file_id}/analyze`, `POST /tasks/{task_id}/cancel`, `progress` en `TaskResponse` y `GET /tasks/{task_id}/geometry` para la vista previa del visor.
- CRUD (`apps/backend/tests/test_crud.py`): edicion y archivado de proyecto con manifiesto y auditoria; eliminacion de proyecto con limpieza del directorio y `409` ante tareas activas; eliminacion de archivo conservando tareas/reportes con `file_id: null` y `409` ante tareas activas; eliminacion de reporte con limpieza de archivos y de la referencia en la tarea. En frontend, `App.test.tsx` cubre edicion/archivo y eliminaciones con confirmacion.
- Auditoria (`apps/backend/tests/test_audit.py`): consulta de eventos del flujo completo, aislamiento entre proyectos, filtros por `action` y `entity_type`, paginacion, `404` y `422`. En frontend, `App.test.tsx` cubre la pestana `Auditoria` y su paginacion; el E2E la incluye en teclado y axe.
- Benchmark (`apps/backend/tests/test_benchmark.py`): generacion sintetica de DXF, conteo de contornos/vertices validos, salida JSON de la CLI y rechazo de tamanos no positivos; resultados y objetivos en `docs/development/BENCHMARKS.md`.
- Versionado (`apps/backend/tests/test_file_versions.py`): nueva version con historial, manifiesto, hashes comparados y auditoria `file.version_created`; el analisis y la vista previa usan la version de cada tarea (un analisis antiguo sigue mostrando la v1 tras cargar v2); rechazo con `409` por hash identico o tareas activas, `415`/`422` por extension o DXF invalido, `404` en archivo inexistente y limpieza de todas las versiones al eliminar. En frontend, `App.test.tsx` cubre el historial y la carga de una revision, y el E2E carga una segunda version y ejecuta axe sobre el workspace actualizado.
- Busqueda y filtros (`apps/backend/tests/test_search_filters.py`): proyectos por nombre/descripcion y estado con `total` filtrado, paginacion combinada, comodines `%`/`_` escapados, rango de fechas inclusivo UTC, rango invalido `422 invalid_input` y estado invalido `422`; archivos por nombre; tareas por `status` repetible y fechas; reportes por titulo y fechas; auditoria por fechas. En frontend, `App.test.tsx` verifica que los controles envian los parametros correctos, muestran vacios por filtro y limpian filtros; el E2E ejercita la busqueda de proyectos y archivos y los filtros de analisis, reportes y auditoria contra el backend real.

### Visor geometrico 2D

`apps/backend/tests/test_geometry_preview.py` cubre contornos linealizados, capas, limites y truncado a 2000 puntos, errores 404/409 y que el original y la copia de trabajo no se modifican. `apps/frontend/src/test/GeometryViewer.test.tsx` cubre capas, handles, truncado, reintento tras error y estado sin polilineas; el E2E verifica el visor en navegador real y lo incluye en el escaneo axe.
- Carga deduplicada y retencion (`apps/backend/tests/test_files.py`, `apps/backend/tests/test_retention.py`): subir dos veces el mismo DXF en un proyecto reutiliza el registro por SHA-256 (auditoria `file.deduplicated`); en otro proyecto crea uno nuevo. La planificacion de limpieza no modifica nada; al aplicar elimina tareas/reportes antiguos mas alla de los ultimos `RETENTION_KEEP_LATEST` por archivo, limpia `context_task_id` del chat, registra `retention.cleanup`, borra archivos de reporte y huerfanos/temporales antiguos sin tocar `originals/`; la CLI exige `CONFIRMAR` (o `--yes`) y soporta dry-run y salida JSON.

### Asistente IA (Dia 9)

Las pruebas deterministas usan un proveedor falso (`FakeProvider`), por lo que no requieren Ollama ni red:

- El contexto enviado contiene el resumen verificado (archivo, hash, unidades, areas, advertencias, capas) y **no** contiene secciones crudas del DXF (`SECTION`, `HEADER`).
- Seleccion automatica del ultimo analisis cuando no se indica `task_id`.
- Contexto desde `report_id` y trazabilidad en la respuesta.
- Historial: segunda pregunta incluye `system, user, assistant, user`; el endpoint de historial devuelve 2/4 mensajes en orden.
- Persistencia en `chat_messages` y auditoria `assistant.chat`.
- Proyecto sin analisis: el contexto indica que no hay datos y no se inventan areas.
- `include_analysis_context=false` no incluye el archivo.
- Fallo del proveedor: 503 `ai_unavailable`, auditoria `assistant.chat_failed` y sin mensajes persistidos.
- Validaciones: mensaje vacio, `task_id`+`report_id` simultaneos, `history_limit` fuera de rango (422); tarea de otro proyecto (404).
- `AI_ENABLED=false` devuelve 503; `/api/v1/ai/status` informa proveedor, modelo, disponibilidad y lista de modelos.

Prueba de integracion real (opcional):

```powershell
$env:ARQAI_TEST_OLLAMA="1"
pytest apps/backend/tests/test_assistant.py::test_real_ollama_answers_from_summary -q
Remove-Item Env:ARQAI_TEST_OLLAMA
```

Requiere `ollama serve` y el modelo `OLLAMA_MODEL` descargado. Valida que la respuesta mencione el area calculada (20 m2) y que el proveedor sea `ollama`.

### Interfaz web (Dia 10)

Las pruebas usan `fetch` falso, por lo que son deterministas y no requieren backend ni Ollama:

- Carga inicial de proyectos, actividad y estado de IA; proyecto seleccionado y pestana activa.
- Creacion de proyecto con disciplinas y seleccion automatica.
- Carga simulada de DXF, analisis automatico, visualizacion de 20 m²/18 m, advertencia, inventario y enlaces de descarga JSON/CSV/XLSX.
- Analisis asincrono: `202` `pending`, polling de `GET /tasks/{id}` hasta `completed` y cancelacion con aviso "Analisis cancelado".
- Chat con contexto de tarea (`task_id`), respuesta, metadatos del contexto enviado y ausencia de `report_id`.
- Error 503 del asistente con aviso accionable sobre `ollama serve`.
- Restauracion del historial del asistente desde el backend, boton "Nueva conversacion" y navegacion de pestanas con flechas/Home/End.
- Paginacion incremental: "Cargar mas (2 de 3)" en analisis y "Cargar mas reportes (1 de 2)" solicitan `offset` y agregan las entradas nuevas.
- Busqueda y filtros: proyectos por texto/estado y limpieza; archivos por nombre; analisis con `status` repetible y fechas; reportes con `q` y fechas; auditoria con `action` y fechas; estados vacios por filtro.
- Facilidad de uso: carga por arrastrar y soltar con rechazo de extension, guia de Ollama con comandos copiables y enlace de descarga, glosario de advertencias en el analisis y diagnostico tecnico copiable desde la cabecera.
- `ErrorBoundary`: render de respaldo, detalle tecnico y copia de diagnostico al portapapeles.
- Formato local de numeros, areas, longitudes, bytes, unidades y hashes.

### Flujo E2E (Playwright)

`apps/frontend/e2e/flow.spec.ts` se ejecuta contra el build servido por FastAPI y un servidor aislado (`scripts/e2e_server.py`) con SQLite y almacenamiento temporales, migraciones aplicadas e IA deshabilitada:

- Crea un proyecto desde la interfaz, carga `tests/fixtures/dxf/fx01_rect_closed_m.dxf` y espera el analisis asincrono.
- Comprueba 20 m², 18 m y ausencia de advertencias; abre la ayuda en contexto "Como leer este resultado" y verifica el boton "Copiar diagnostico" de la cabecera.
- Descarga el reporte XLSX y verifica la extension.
- Carga una nueva version del archivo desde el historial, comprueba la comparacion de hashes y la marca de version actual/anterior, y ejecuta axe sobre el workspace actualizado.
- Ejecuta axe con WCAG 2.1 A/AA en inicio, workspace con analisis, workspace con versiones, Reportes y Asistente, exigiendo cero violaciones.
- Recorre el `tablist` con flechas, Home y End comprobando `aria-selected` y foco en la pestana activa.
- Recarga la pagina, recupera la actividad y vuelve a abrir el resultado del analisis.

Ejecucion: `cd apps/frontend; npm run test:e2e` (o `.\scripts\check.ps1 -WithE2E`). En CI, el job `e2e` instala Chromium y ejecuta la prueba.

### PostgreSQL (opt-in y CI)

`apps/backend/tests/test_postgres.py` se ejecuta en el job `postgres` de CI contra `postgres:16` con `ARQAI_TEST_POSTGRES=1` y `DATABASE_URL=postgresql+psycopg://...`. Antes del test, CI aplica `alembic upgrade head`, `downgrade base` y `upgrade head` desde una base vacia. La prueba verifica tablas migradas, `/health/ready`, creacion de proyecto, carga de FX-01, analisis asincrono, listado de reportes, descarga XLSX e historial de tareas. En local se omite salvo que se defina `ARQAI_TEST_POSTGRES=1` con una base PostgreSQL migrada.

## 4. Ejecucion

Backend:

```powershell
.\.venv\Scripts\Activate.ps1
pytest
ruff check .
mypy .
```

Frontend:

```powershell
cd apps/frontend
npm run lint
npm run format:check
npm run typecheck
npm test
npm run build
```

Validacion manual de aceptacion (Dia 10):

1. Crear un proyecto y cargar `tests/fixtures/dxf/fx01_rect_closed_m.dxf`.
2. Verificar 20 m², 18 m, unidades `m`, hash y cero advertencias.
3. Descargar JSON/CSV/XLSX y abrir el Excel.
4. Consultar al asistente y comprobar que cita el resumen y declara sus limites.
5. Detener Ollama y verificar el aviso y el error 503 sin respuesta inventada.

Cada cambio de codigo debe volver a ejecutar la bateria completa de pruebas (Master Plan §21.3).
