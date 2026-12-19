# ARQ-AI - Arquitectura tecnica (borrador inicial)

**Version:** 0.5 (Fase 1, Dia 10 + robustez 2026-12-16 + analisis asincrono 2026-12-17)\
**Referencia:** `ARQ-AI_MASTER_PLAN.md` Parte II, Parte III, Parte VII y Parte VIII.

## 1. Vision general

```text
FRONTEND WEB LOCAL (React + TypeScript + Vite)
        | HTTPS / REST  /api/v1
API GATEWAY (FastAPI + Pydantic)
        |
APPLICATION CORE (proyectos, tareas, permisos, auditoria, eventos)
     /                          \
AI ORCHESTRATOR            DOMAIN SERVICES
(planificacion, tool        (geometria, documentos,
 registry, LLM)             reportes, validacion)
     \                          /
        ADAPTERS (DXF/AutoCAD, Revit API, SketchUp Ruby, PDF/Office)
        |
DATA LAYER (PostgreSQL + pgvector, almacenamiento de archivos, audit logs)
```

## 2. Decisiones vigentes

- Monolito modular local-first (ADR-0001).
- Procesamiento pesado fuera del ciclo HTTP: el analisis DXF se encola en un `ThreadPoolExecutor` en proceso y el cliente consulta su estado por polling (ADR-0007).
- Archivos binarios fuera de la base de datos; la base guarda metadatos, hashes y rutas relativas confinadas al directorio del proyecto.
- Modelos de IA intercambiables mediante interfaz comun; Ollama local por defecto.
- Escrituras siempre sobre copia de trabajo con previsualizacion y aprobacion (modos read-only, propuesta y ejecucion autorizada).
- Acceso local seguro por defecto (solo loopback), exposicion remota explicita y token opcional (ADR-0006).
- Operacion observable: request ID por peticion, readiness real, recuperacion de tareas interrumpidas y limites de costo geometrico con advertencias (ADR-0006).

## 3. Estructura de codigo prevista

```text
apps/backend/app/
  api/        Routers FastAPI versionados (/api/v1)
  core/       Configuracion, seguridad, logging, auditoria
  schemas/    Contratos Pydantic de entrada/salida
  services/   Casos de uso y orquestacion
  main.py     Punto de entrada FastAPI (API + build web en /app/)
apps/frontend/src/
  api.ts      Cliente HTTP tipado y errores
  components/ Vistas de proyectos, analisis, reportes y asistente
  App.tsx     Estado y orquestacion de la interfaz
packages/
  domain/              Entidades y reglas de negocio
  contracts/           Contratos compartidos y JSON Schema
  geometry/            Motor geometrico determinista (areas, perimetros, validaciones)
  document_processing/ Procesamiento DXF/PDF/Office
  reporting/           Exportacion CSV/Excel/PDF/DOCX
  ai/                  Contrato ChatProvider y proveedor Ollama local
```

La estructura de carpetas se creo en la Fase 0 y los modulos de los Dias 3-10 ya estan implementados. Las fases posteriores agregaran adaptadores y agentes sin crear archivos vacios que simulen avance.

## 4. Flujo obligatorio de una tarea (§6.1)

1. Recibir solicitud.
2. Identificar usuario y proyecto.
3. Clasificar intencion.
4. Validar archivos disponibles.
5. Seleccionar agente.
6. Validar esquema de entrada.
7. Comprobar permisos.
8. Ejecutar en modo lectura o preparar propuesta.
9. Validar salida.
10. Guardar resultado y auditoria.
11. Presentar evidencia y advertencias.

## 5. Contratos de tarea

Los contratos definitivos se implementaran con Pydantic y JSON Schema en la Fase 1. Campos de referencia del Master Plan §8: `task_id`, `project_id`, `agent_id`, `action`, `input`, `options`, `execution(mode, timeout_seconds)`; respuesta con `status`, `summary`, `results`, `warnings` y `source(file_id, file_hash, units)`.

## 6. Asistente IA (Dia 9, ADR-0004)

- `packages/ai` define `ChatProvider`; `OllamaProvider` implementa `chat`, `list_models` y `available` mediante HTTP local.
- `app/services/assistant.py` resuelve el proyecto, arma un contexto acotado desde `tasks`/`reports` (fuente, hash, unidades, resumen, areas validas, advertencias e inventario), agrega el historial reciente y llama al proveedor.
- **Nunca** se envia el DXF completo ni geometria cruda; no se leen archivos desde el servicio del asistente.
- La conversacion se persiste en `chat_messages` por `conversation_id`; se audita `assistant.chat` / `assistant.chat_failed` sin contenido de mensajes.
- Si Ollama no esta disponible o falta el modelo, se devuelve `503 ai_unavailable`; no se genera una respuesta de respaldo.

## 7. Interfaz web (Dia 10, ADR-0005)

- React 19 + TypeScript + Vite 8, sin router ni biblioteca de componentes; una pagina con pestanas y CSS propio.
- Consume solo la API `/api/v1`; en desarrollo apunta a `127.0.0.1:8000` y en build usa rutas relativas al mismo origen.
- FastAPI monta `apps/frontend/dist` en `/app/` cuando existe; `/` redirige alli. Vite sirve en `127.0.0.1:5173` durante el desarrollo.
- Flujos: proyectos, carga/analisis DXF, inventario y areas, reportes descargables y chat con contexto verificado.
- La UI no lee archivos ni llama a Ollama directamente; no guarda estado de negocio en el navegador salvo el `conversation_id` activo por proyecto para restaurar el hilo del chat. Los endpoints de listado de tareas y reportes permiten reconstruir la actividad del proyecto.

## 8. Robustez operativa (2026-12-16, ADR-0006)

- **Estructura:** `app/core/security.py` centraliza la comprobacion de loopback, lectura de token y comparacion en tiempo constante; `app/main.py` aplica el middleware de acceso, request ID y logging; `app/core/handlers.py` agrega `request_id` al sobre de error.
- **Salud:** `/api/v1/health/live` responde sin dependencias y `/api/v1/health/ready` comprueba base de datos y escritura en almacenamiento (503 si falla).
- **Limites de geometria:** `packages/geometry` acepta `max_self_intersection_edges`; el servicio de analisis aplica `ANALYSIS_MAX_SELF_INTERSECTION_EDGES`, `ANALYSIS_MAX_OVERLAP_CONTOURS` y `ANALYSIS_MAX_OVERLAP_EDGES`. Al superar un limite no se bloquea el analisis: se conserva el resultado parcial y se emite una advertencia con el detalle.
- **Asistente:** semaforo en `app.state.chat_semaphore` para limitar llamadas concurrentes al modelo (`AI_MAX_CONCURRENT_REQUESTS`, `AI_QUEUE_TIMEOUT_SECONDS`).
- **Tareas:** `recover_interrupted_tasks` se ejecuta en el arranque y marca como fallidas las tareas que quedaron `pending`/`running`/`cancelling` tras un reinicio, con auditoria `task.interrupted`.
- **Frontend:** `ErrorBoundary` evita pantallas en blanco; el chat restaura historial por proyecto; las pestanas cumplen el patron ARIA con navegacion por flechas/Home/End; historial y reportes cargan paginas de 20 con "Cargar mas".
- **Operacion:** `scripts/backup.ps1` y `scripts/restore.ps1` (sobre `scripts/backup_restore.py`) crean/restauran ZIP verificables con `manifest.json`, SHA-256 por archivo y comprobacion SQLite; detalles en `docs/development/BACKUP.md`.

## 9. Analisis DXF asincrono (2026-12-17, ADR-0007)

- **Cola:** `app/services/analysis_jobs.py` (`AnalysisJobRunner`) usa `ThreadPoolExecutor` acotado por `ANALYSIS_MAX_WORKERS` (2 por defecto), se crea en `app/main.py`, se guarda en `app.state.analysis_runner` y se apaga en el `lifespan`.
- **Separacion de responsabilidades:** `create_analysis_task` valida el archivo y persiste la tarea `pending`; `run_analysis_task` la ejecuta en un hilo con su propia sesion SQLAlchemy, `Settings` y almacenamiento.
- **Contrato:** `POST /api/v1/files/{file_id}/analyze` devuelve `202 Accepted`; `GET /api/v1/tasks/{task_id}` es el endpoint de polling; `progress` en `task.input_data` expone la etapa (`queued`, `reading_dxf`, `analyzing_geometry`, `writing_reports`, `done`/`failed`/`cancelled`).
- **Cancelacion:** `POST /api/v1/tasks/{task_id}/cancel` marca tareas pendientes como `cancelled` y solicita cancelacion cooperativa (`threading.Event`) en tareas en ejecucion (`cancelling` -> `cancelled`). El analisis comprueba el evento por etapa y por contorno, elimina reportes parciales y audita `task.cancel_requested` / `task.cancelled`.
- **Reinicio:** `recover_interrupted_tasks` marca `pending`/`running`/`cancelling` como `failed` (`interrupted`); no hay reanudacion automatica.
- **Frontend:** `App.tsx` hace polling cada 400 ms con proteccion contra carreras y cambio de proyecto, muestra etapa/progreso y permite cancelar; `scripts/demo_seed.py` espera la tarea antes de descargar el reporte.

## 10. Pendientes de definicion (fases siguientes)

- Cola de trabajos persistente o con multiples procesos si se requiere ejecucion distribuida; hoy la cola es en memoria del proceso y las tareas interrumpidas no se reanudan.
- Contratos definitivos de cada agente y herramienta para AutoLISP/AutoCAD, Revit, SketchUp, MEP y RAG.
- Autenticacion multiusuario y manejo de token en la interfaz si se habilita acceso remoto.
- Respaldos automaticos programados, ampliacion de cobertura, regresion con planos reales anonimizados y guia de usuario final.
- Decision del propietario sobre `LICENSE`; el job PostgreSQL de CI queda por validar en GitHub Actions (en local no hay PostgreSQL ni Docker).
