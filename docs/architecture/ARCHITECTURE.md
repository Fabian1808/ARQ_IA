# ARQ-AI - Arquitectura tecnica (borrador inicial)

**Version:** 0.3 (Fase 1, Dia 10)\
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
- Procesamiento pesado fuera del ciclo HTTP; cola de trabajos cuando sea necesario.
- Archivos binarios fuera de la base de datos; la base guarda metadatos, hashes y rutas relativas confinadas al directorio del proyecto.
- Modelos de IA intercambiables mediante interfaz comun; Ollama local por defecto.
- Escrituras siempre sobre copia de trabajo con previsualizacion y aprobacion (modos read-only, propuesta y ejecucion autorizada).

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
- La UI no lee archivos ni llama a Ollama directamente; no guarda estado de negocio en el navegador. Los endpoints de listado de tareas y reportes permiten reconstruir la actividad del proyecto.

## 8. Pendientes de definicion (fases siguientes)

- Cola de trabajos en proceso frente a dependencia externa (el analisis DXF actual es sincrono).
- Contratos definitivos de cada agente y herramienta para Revit/SketchUp/MEP y RAG.
- Autenticacion multiusuario, visor grafico de DXF y edicion controlada con aprobacion.
- Restauracion del hilo de conversacion en la interfaz (el backend ya expone historial).
