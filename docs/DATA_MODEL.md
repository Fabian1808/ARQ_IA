# ARQ-AI - Modelo de datos

**Version:** 0.3 (Fase 1, Dias 6-9)\
**Referencia:** `ARQ-AI_MASTER_PLAN.md` §14 y §15.

## 1. Convenciones

- Claves primarias UUID (`uuid4`).
- Fechas almacenadas en UTC; la API las expone en ISO 8601 con `Z`.
- Hash SHA-256 por archivo.
- Binarios fuera de la base de datos: la base guarda metadatos y rutas relativas al directorio del proyecto.
- Migraciones versionadas con Alembic (`infrastructure/database/migrations/`).
- Dialecto objetivo: PostgreSQL. Alternativa local de desarrollo: SQLite mediante el mismo contrato SQLAlchemy/Alembic (ADR-0002).

## 2. Tablas implementadas (migraciones `0001_initial`, `0002_tasks_reports` y `0003_chat_messages`)

### `projects`

| Columna | Tipo | Notas |
| --- | --- | --- |
| `id` | UUID (PK) | |
| `name` | VARCHAR(200) | obligatorio |
| `description` | TEXT | default `""` |
| `disciplines` | JSON | lista de cadenas |
| `status` | VARCHAR(32) | default `active` |
| `created_at` | TIMESTAMP WITH TZ | UTC |
| `updated_at` | TIMESTAMP WITH TZ | UTC, se actualiza en cambios |

### `files`

| Columna | Tipo | Notas |
| --- | --- | --- |
| `id` | UUID (PK) | |
| `project_id` | UUID (FK -> `projects.id`, ON DELETE CASCADE, indexado) | |
| `filename` | VARCHAR(255) | nombre saneado |
| `extension` | VARCHAR(16) | p. ej. `.dxf` |
| `media_type` | VARCHAR(128) | |
| `size_bytes` | BIGINT | |
| `sha256` | VARCHAR(64) | hash del contenido |
| `current_version` | INTEGER | default 1 |
| `status` | VARCHAR(32) | default `ready` |
| `created_at` | TIMESTAMP WITH TZ | UTC |

### `file_versions`

| Columna | Tipo | Notas |
| --- | --- | --- |
| `id` | UUID (PK) | |
| `file_id` | UUID (FK -> `files.id`, ON DELETE CASCADE, indexado) | |
| `version_number` | INTEGER | unico por `file_id` (`uq_file_version`) |
| `sha256` | VARCHAR(64) | |
| `size_bytes` | BIGINT | |
| `original_path` | VARCHAR(512) | ruta relativa al proyecto, p. ej. `originals/<id>.dxf` (v1) u `originals/<id>.v2.dxf` |
| `working_path` | VARCHAR(512) | ruta relativa, p. ej. `working/<id>.dxf` (v1) o `working/<id>.v2.dxf` |
| `created_by` | VARCHAR(100) | `local_user` en version local |
| `created_at` | TIMESTAMP WITH TZ | UTC |

### `audit_events`

| Columna | Tipo | Notas |
| --- | --- | --- |
| `id` | UUID (PK) | |
| `project_id` | UUID (FK -> `projects.id`, ON DELETE SET NULL, nullable, indexado) | |
| `actor` | VARCHAR(100) | `local_user` |
| `action` | VARCHAR(100) | p. ej. `project.created`, `file.uploaded` |
| `entity_type` | VARCHAR(50) | `project`, `file`, ... |
| `entity_id` | VARCHAR(64) | UUID en texto |
| `details` | JSON | datos adicionales no sensibles |
| `created_at` | TIMESTAMP WITH TZ | UTC |

### `tasks`

Tarea de agente (por ahora el agente CAD en modo solo lectura).

| Columna | Tipo | Notas |
| --- | --- | --- |
| `id` | UUID (PK) | |
| `project_id` | UUID (FK -> `projects.id`, ON DELETE CASCADE, indexado) | |
| `file_id` | UUID (FK -> `files.id`, ON DELETE SET NULL, nullable, indexado) | |
| `agent_id` | VARCHAR(50) | p. ej. `cad_agent` |
| `action` | VARCHAR(100) | p. ej. `analyze_dxf` |
| `status` | VARCHAR(32) | `pending`, `running`, `cancelling`, `cancelled`, `completed`, `completed_with_warnings`, `failed`, `pending_approval`, `approved` |
| `execution_mode` | VARCHAR(32) | `read_only` en el analisis actual |
| `input_data` | JSON | entradas de la tarea y etapa actual (`progress`) |
| `options` | JSON | opciones de analisis solicitadas |
| `summary` | JSON | resumen de resultados |
| `result` | JSON | contrato completo de respuesta (nullable) |
| `warnings` | JSON | lista de advertencias |
| `error` | JSON | detalle de error (nullable) |
| `created_at` | TIMESTAMP WITH TZ | UTC |
| `updated_at` | TIMESTAMP WITH TZ | UTC |
| `completed_at` | TIMESTAMP WITH TZ | UTC (nullable) |

### `task_runs`

Cada ejecucion registrada de una tarea (base para reintentos e historial).

| Columna | Tipo | Notas |
| --- | --- | --- |
| `id` | UUID (PK) | |
| `task_id` | UUID (FK -> `tasks.id`, ON DELETE CASCADE, indexado) | |
| `status` | VARCHAR(32) | estado de la ejecucion |
| `started_at` | TIMESTAMP WITH TZ | UTC |
| `finished_at` | TIMESTAMP WITH TZ | UTC (nullable) |
| `duration_ms` | INTEGER | duracion en milisegundos (nullable) |
| `details` | JSON | modo, parser, error, etc. |

### `reports`

Reportes generados y sus archivos en disco.

| Columna | Tipo | Notas |
| --- | --- | --- |
| `id` | UUID (PK) | |
| `project_id` | UUID (FK -> `projects.id`, ON DELETE CASCADE, indexado) | |
| `file_id` | UUID (FK -> `files.id`, ON DELETE SET NULL, nullable, indexado) | |
| `task_id` | UUID (FK -> `tasks.id`, ON DELETE SET NULL, nullable, indexado) | |
| `report_type` | VARCHAR(50) | p. ej. `area_report` |
| `title` | VARCHAR(200) | titulo legible |
| `json_path` | VARCHAR(512) | ruta relativa, `reports/<report_id>.json` |
| `csv_path` | VARCHAR(512) | ruta relativa, `exports/<report_id>.csv` (nullable) |
| `xlsx_path` | VARCHAR(512) | ruta relativa, `exports/<report_id>.xlsx` (nullable) |
| `metadata` | JSON | resumen, fuente y formatos disponibles |
| `created_at` | TIMESTAMP WITH TZ | UTC |

### `chat_messages`

Mensajes de las conversaciones del asistente IA, por proyecto.

| Columna | Tipo | Notas |
| --- | --- | --- |
| `id` | UUID (PK) | |
| `project_id` | UUID (FK -> `projects.id`, ON DELETE CASCADE, indexado) | |
| `conversation_id` | UUID (indexado) | agrupa los mensajes de un hilo |
| `role` | VARCHAR(16) | `user` o `assistant` (el prompt de sistema no se persiste) |
| `content` | TEXT | mensaje completo |
| `provider` | VARCHAR(50) | p. ej. `ollama`; nulo en mensajes de usuario |
| `model` | VARCHAR(100) | modelo usado; nulo en mensajes de usuario |
| `context_task_id` | UUID (FK -> `tasks.id`, ON DELETE SET NULL, nullable) | tarea de analisis usada como contexto |
| `metadata` | JSON | caracteres de contexto, truncamiento, uso de tokens y duracion |
| `created_at` | TIMESTAMP WITH TZ | UTC |

## 3. Relaciones

```text
projects 1 ─── N files 1 ─── N file_versions
projects 1 ─── N audit_events (opcional)
projects 1 ─── N tasks 1 ─── N task_runs
projects 1 ─── N reports
projects 1 ─── N chat_messages (agrupadas por conversation_id)
files    1 ─── N tasks (opcional)
files    1 ─── N reports (opcional)
tasks    1 ─── N reports (opcional)
tasks    1 ─── N chat_messages (contexto, opcional)
```

## 4. Organizacion en disco

```text
data/
└── projects/
    └── <project_id>/
        ├── originals/     solo lectura para la aplicacion (nunca se sobrescribe)
        ├── working/       copias de trabajo
        ├── exports/       exportaciones generadas
        ├── reports/       reportes
        ├── previews/      previsualizaciones
        ├── references/    referencias del proyecto
        └── manifests/     project.json, <file_id>.json (metadatos y hashes)
```

- Las rutas se validan y confinan al directorio del proyecto (`app.services.storage.ProjectStorage`).
- Se rechazan rutas absolutas, `..`, separadores y subcarpetas no permitidas.

## 5. Tablas previstas para fases posteriores

Segun el Master Plan §14: `users`, `project_members`, `agent_registry`, `tool_registry`, `observations`, `documents`, `document_chunks`. Se agregaran mediante nuevas migraciones Alembic cuando se implementen las funcionalidades asociadas. Las tablas `tasks`, `task_runs`, `reports` y `chat_messages` ya estan implementadas (migraciones `0002_tasks_reports` y `0003_chat_messages`).
