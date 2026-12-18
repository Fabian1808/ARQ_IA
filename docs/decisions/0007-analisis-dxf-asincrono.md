# ADR-0007: analisis DXF asincrono en proceso con polling y cancelacion

- **Estado:** Aceptado
- **Fecha:** 2026-12-17
- **Responsable:** Propietario del proyecto ARQ-AI
- **Referencias:** `docs/audit/2026-12-15-product-and-engineering-audit.md` (P0-2), `docs/audit/2026-12-16-robustness-pass.md`

## Contexto

El analisis DXF se ejecutaba dentro de la peticion HTTP: `POST /api/v1/files/{file_id}/analyze` devolvia `201` cuando terminaba. Un DXF grande o con muchas polilineas bloqueaba un worker del servidor y el navegador dependia de un timeout largo. La auditoria P0-2 pedia convertir el analisis en una tarea de fondo con estados `pending`/`running`/`completed` y polling desde la interfaz. Las tablas `tasks` y `task_runs` ya existian.

## Decision

1. **Cola en proceso.** `app/services/analysis_jobs.py` define `AnalysisJobRunner`, un `ThreadPoolExecutor` acotado por `ANALYSIS_MAX_WORKERS` (2 por defecto). Cada trabajo abre su propia sesion SQLAlchemy desde `app.state.session_factory`, usa la misma instancia de `Settings` y el almacenamiento del proyecto. Se registra en `app.state.analysis_runner` y se apaga en el `lifespan`.
2. **Contrato HTTP.** `POST /api/v1/files/{file_id}/analyze` valida el archivo, crea la tarea en estado `pending` con `progress = "queued"`, la encola y responde `202 Accepted` con el `TaskResponse` inicial. El cliente consulta `GET /api/v1/tasks/{task_id}` hasta alcanzar un estado terminal (`completed`, `completed_with_warnings`, `failed` o `cancelled`).
3. **Progreso por etapas.** El avance se guarda en `task.input_data["progress"]` (`queued`, `reading_dxf`, `analyzing_geometry`, `writing_reports`, `done`, `failed`, `cancelled`, `cancelling`) y se expone como campo opcional `progress` en `TaskResponse` y `TaskListItem`. No requiere migracion.
4. **Cancelacion cooperativa.** `POST /api/v1/tasks/{task_id}/cancel` cancela de inmediato una tarea `pending` y marca `cancelling` una `running`, activando un `threading.Event` del runner. El analisis comprueba la cancelacion en los limites de etapa y por cada contorno y superposicion; al detectarla elimina reportes parciales, cierra la tarea como `cancelled` con error `cancelled` y audita `task.cancel_requested` y `task.cancelled`. Cancelar una tarea terminal devuelve `409 conflict`.
5. **Reinicio.** `recover_interrupted_tasks` marca como `failed` (`interrupted`) las tareas `pending`, `running` o `cancelling` que queden de un proceso anterior. No hay cola persistente entre reinicios: las tareas interrumpidas no se reanudan automaticamente.
6. **Interfaz.** `api.analyzeFile` acepta la respuesta `202`; `App.tsx` hace polling cada 400 ms hasta estado terminal, con proteccion contra cambios de proyecto/tarea, muestra la etapa y el porcentaje estimado, ofrece "Cancelar analisis" y refresca la actividad. Si la respuesta ya es terminal (pruebas o cliente antiguo), no hay polling. Los avisos distinguen completado, fallido y cancelado.
7. **Scripts.** `scripts/demo_seed.py` espera la finalizacion de la tarea tras el `POST` antes de descargar el reporte.

## Consecuencias

- **Positivas:** la peticion de analisis responde rapido y no bloquea el servidor; la UI muestra avance y permite cancelar; la trazabilidad (`tasks`, `task_runs`, `audit_events`) se conserva; no se agregan dependencias externas ni migraciones; los fallos en segundo plano quedan registrados en la tarea.
- **Negativas y limites:** la cola vive en memoria del proceso; con varios workers de Uvicorn cada proceso tendria su propia cola y una cancelacion solo alcanza al proceso que ejecuta la tarea (el prototipo corre en un solo proceso local). El avance es por etapas, no por porcentaje exacto de polilineas. Un reinicio no reanuda tareas en curso.
- **Compatibilidad:** el codigo de respuesta de `POST /files/{id}/analyze` cambia de `201` a `202` y el estado inicial es `pending`; los clientes deben consultar la tarea. Las pruebas y `demo_seed.py` se adaptaron a ese flujo.
- **Pruebas:** `apps/backend/tests/test_async_analysis.py` cubre respuesta pendiente y finalizacion en segundo plano, fallo con limpieza de reportes, cancelacion de tarea en ejecucion y pendiente, conflicto al cancelar una tarea terminada; el frontend cubre polling y cancelacion en `App.test.tsx`.

## Alternativas consideradas

- **Dependencia externa (Celery/RQ/Redis):** agrega infraestructura y servicios que el prototipo local-first no necesita todavia; queda como evolucion si se requiere mas de un proceso o durabilidad entre reinicios.
- **Mantener el analisis sincrono con timeout:** no resuelve el bloqueo del servidor ni permite cancelar.
- **Guardar el progreso en una tabla nueva:** exigiria migracion; `input_data` ya es JSON y la tarea se actualiza en cada etapa. Si el progreso crece en detalle, se evaluara una columna o tabla dedicada.
