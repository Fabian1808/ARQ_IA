# ARQ-AI - Modelo de datos

**Version:** 0.1 (Fase 1, Dias 4-5)\
**Referencia:** `ARQ-AI_MASTER_PLAN.md` §14 y §15.

## 1. Convenciones

- Claves primarias UUID (`uuid4`).
- Fechas almacenadas en UTC; la API las expone en ISO 8601 con `Z`.
- Hash SHA-256 por archivo.
- Binarios fuera de la base de datos: la base guarda metadatos y rutas relativas al directorio del proyecto.
- Migraciones versionadas con Alembic (`infrastructure/database/migrations/`).
- Dialecto objetivo: PostgreSQL. Alternativa local de desarrollo: SQLite mediante el mismo contrato SQLAlchemy/Alembic (ADR-0002).

## 2. Tablas implementadas (migracion `0001_initial`)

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
| `original_path` | VARCHAR(512) | ruta relativa al proyecto, p. ej. `originals/<id>.dxf` |
| `working_path` | VARCHAR(512) | ruta relativa, p. ej. `working/<id>.dxf` |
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

## 3. Relaciones

```text
projects 1 ─── N files 1 ─── N file_versions
projects 1 ─── N audit_events (opcional)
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

Segun el Master Plan §14: `users`, `project_members`, `tasks`, `task_runs`, `agent_registry`, `tool_registry`, `observations`, `reports`, `documents`, `document_chunks`. Se agregaran mediante nuevas migraciones Alembic cuando se implementen las funcionalidades asociadas.
