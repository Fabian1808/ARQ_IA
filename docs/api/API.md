# ARQ-AI - API HTTP

**Version:** v1 (Fase 1, Dias 3-10)\
**Prefijo:** `/api/v1`\
**Base local:** `http://127.0.0.1:8000`\
**Interfaz web:** `http://127.0.0.1:8000/app/` (build) o `http://127.0.0.1:5173/` (Vite)\
**OpenAPI interactivo:** `/docs` (Swagger UI) y `/openapi.json`\
**Referencia:** `ARQ-AI_MASTER_PLAN.md` §16.

## 1. Convenciones

- Todas las peticiones y respuestas usan JSON UTF-8, salvo la carga de archivos (`multipart/form-data`).
- Identificadores UUID v4.
- Fechas en UTC con sufijo `Z` en las respuestas.
- **Acceso local:** por defecto solo se aceptan clientes loopback (`127.0.0.1` / `::1`). Para aceptar otros equipos defina `ALLOW_REMOTE=true`; si ademas define `API_TOKEN`, las peticiones a `/api/v1` (salvo `/api/v1/health*`) deben enviar `X-API-Token: <token>` o `Authorization: Bearer <token>`. Sin token configurado no se exige autenticacion (uso local de un solo usuario).
- **Trazabilidad:** todas las respuestas incluyen la cabecera `X-Request-ID` (se reutiliza la enviada por el cliente o se genera un UUID); el sobre de error incluye `request_id` y los logs registran metodo, ruta, estado, duracion y host del cliente.
- Formato de error consistente en todos los endpoints:

```json
{
  "error": {
    "code": "not_found",
    "message": "Proyecto no encontrado",
    "details": {"project_id": "..."},
    "request_id": "uuid"
  }
}
```

Codigos de error usados: `validation_error` (422), `not_found` (404), `unsupported_media_type` (415), `payload_too_large` (413), `invalid_input` (422), `invalid_path` (400), `conflict` (409), `service_unavailable` (503), `ai_unavailable` (503; detalle `ai_busy` si el modelo esta ocupado), `remote_not_allowed` (403), `unauthorized` (401), `internal_error` (500), `http_error` (otros).

## 2. Endpoints implementados

### GET `/api/v1/health`

Estado basico del servicio (no toca base de datos ni disco).

Respuesta 200:

```json
{"status": "ok", "app": "ARQ-AI", "version": "0.0.0", "environment": "development"}
```

### GET `/api/v1/health/live`

Sonda de vida: mismo contrato que `/health`; confirma que el proceso responde.

### GET `/api/v1/health/ready`

Sonda de disponibilidad: prueba una conexion `SELECT 1` contra la base de datos y la escritura de un archivo temporal en `storage_root`.

Respuesta 200 cuando todo esta listo:

```json
{"status": "ready", "checks": {"database": "ok", "storage": "ok"}}
```

Respuesta 503 cuando algo falla (no detiene la API):

```json
{"status": "not_ready", "checks": {"database": "error", "storage": "ok"}}
```

Los endpoints bajo `/api/v1/health` estan exentos de `API_TOKEN` para permitir sondas locales. Deben configurarse en `127.0.0.1` y quedar detras de un proxy si se expone la red.

### POST `/api/v1/projects`

Crea un proyecto, su estructura de carpetas en `data/projects/<project_id>/` y su manifiesto inicial.

Cuerpo:

```json
{
  "name": "Vivienda unifamiliar",
  "description": "Proyecto academico de diseno",
  "disciplines": ["ARQUITECTURA", "ELECTRICAS", "SANITARIAS"]
}
```

- `name`: obligatorio, 1-200 caracteres tras `strip`.
- `description`: opcional, hasta 2000 caracteres.
- `disciplines`: opcional, hasta 20 elementos; se limpian y deduplican.

Respuesta 201: recurso `Project` con `id`, `name`, `description`, `disciplines`, `status`, `created_at`, `updated_at`.

### POST `/api/v1/projects/demo`

Crea o reutiliza el proyecto de demostracion `Proyecto de ejemplo (FX-01)` con el fixture `fx01_rect_closed_m.dxf` (rectangulo cerrado de `5 x 4 m`, `20 m2`, perimetro `18 m`) sin modificar el fixture original ni duplicar copias si ya existe. Si se crea o no hay una tarea reutilizable, encola el analisis DXF asincrono (`pending`/`running`). Registra auditoria `project.demo_requested`.

Respuesta 201: `{project, file, task, reused}`. Responde `404 not_found` si no se encuentra el fixture FX-01.

### GET `/api/v1/projects`

Listado paginado ordenado por creacion descendente.

Parametros de consulta:

| Parametro | Tipo | Default | Limites |
| --- | --- | --- | --- |
| `limit` | entero | 20 | 1-100 |
| `offset` | entero | 0 | >= 0 |
| `q` | texto | sin filtro | 1-100 caracteres; busca en nombre y descripcion (sin distinguir mayusculas; `%` y `_` literales) |
| `status` | texto | sin filtro | `active` o `archived` |
| `created_from` | fecha `YYYY-MM-DD` | sin filtro | inclusive, desde 00:00 UTC |
| `created_to` | fecha `YYYY-MM-DD` | sin filtro | inclusive, hasta 23:59:59.999 UTC del dia |

`q` vacio o solo espacios equivale a sin filtro. Si `created_from` es posterior a `created_to` se responde `422 invalid_input` con `details.created_from` y `details.created_to`. `total` refleja el resultado filtrado.

Respuesta 200:

```json
{"items": [], "total": 0, "limit": 20, "offset": 0}
```

### GET `/api/v1/projects/{project_id}`

Devuelve un proyecto o 404 `not_found`.

### PATCH `/api/v1/projects/{project_id}`

Actualiza metadatos o el estado del proyecto (`active`/`archived`). Cuerpo parcial con al menos un campo: `name`, `description`, `disciplines` (lista sin duplicados) o `status`. Devuelve el proyecto actualizado, reescribe `manifests/project.json` y audita `project.updated` (422 si el cuerpo esta vacio o hay valores invalidos; 404 si no existe).

```json
{"name": "Vivienda ampliada", "description": "Nueva descripcion", "disciplines": ["ARQUITECTURA"], "status": "archived"}
```

### DELETE `/api/v1/projects/{project_id}`

Elimina el proyecto con sus archivos, tareas, reportes y su directorio local en `data/projects/<project_id>/`; audita `project.deleted` (con `project_id: null` para conservar el evento tras borrar). Responde `204` sin cuerpo. Si el proyecto tiene tareas activas (`pending`, `running`, `cancelling`) responde `409 conflict` y no elimina nada.

### GET `/api/v1/projects/{project_id}/audit`

Consulta de solo lectura de los eventos de auditoria del proyecto, del mas reciente al mas antiguo. Parametros opcionales: `action` y `entity_type` (filtros exactos), `created_from`/`created_to` (`YYYY-MM-DD`, rango inclusivo UTC; `422 invalid_input` si el rango es invalido), `limit` (1-100, por defecto 20) y `offset` (>= 0). Devuelve `404 not_found` si el proyecto no existe.

```json
{
  "items": [
    {
      "id": "uuid",
      "project_id": "uuid",
      "actor": "local_user",
      "action": "project.updated",
      "entity_type": "project",
      "entity_id": "uuid",
      "details": {"fields": ["status"], "status": "archived", "previous_status": "active"},
      "created_at": "2026-12-17T10:00:00Z"
    }
  ],
  "total": 1,
  "limit": 20,
  "offset": 0
}
```

### POST `/api/v1/projects/{project_id}/files`

Carga segura de un archivo (`multipart/form-data`, campo `file`).

Validaciones aplicadas:

1. El proyecto existe (404 si no).
2. Nombre saneado: se eliminan componentes de ruta enviados por el cliente (`../../evil.dxf` -> `evil.dxf`).
3. Extension en lista permitida: `.dxf` (415 si no).
4. Tamano maximo `MAX_UPLOAD_MB` (413 si se supera) y archivo no vacio (422).
5. Contenido real validado con `ezdxf` (422 si no es un DXF ASCII valido; el DXF binario se rechaza con indicacion de guardar como ASCII).
6. SHA-256 calculado durante la carga.
7. **Deduplicacion por hash:** si el proyecto ya tiene un archivo con el mismo SHA-256, se reutiliza ese registro (misma respuesta `201`, mismo `id`), se descarta el temporal y se registra `file.deduplicated`; no se crea otra copia. El mismo contenido en otro proyecto crea un registro nuevo.
8. Original almacenado en `originals/<file_id>.dxf`; copia de trabajo en `working/<file_id>.dxf`; manifiesto en `manifests/<file_id>.json`.
9. Se registran `files`, `file_versions` (version 1) y un evento `audit_events` (`file.uploaded` o `file.deduplicated`).

Respuesta 201:

```json
{
  "id": "uuid",
  "project_id": "uuid",
  "filename": "plano_arquitectura.dxf",
  "extension": ".dxf",
  "media_type": "image/vnd.dxf",
  "size_bytes": 12345,
  "sha256": "64 caracteres hex",
  "version": 1,
  "status": "ready",
  "created_at": "2026-12-15T00:00:00Z"
}
```

Las rutas internas no se exponen en la API.

### GET `/api/v1/projects/{project_id}/files`

Lista los archivos del proyecto (metadatos), ordenados por creacion descendente. Acepta `q` opcional (hasta 150 caracteres) para buscar por nombre de archivo sin distinguir mayusculas; `%` y `_` se tratan como literales y `total` refleja el filtro:

```json
{"items": [], "total": 0}
```

### GET `/api/v1/files/{file_id}`

Metadatos de un archivo registrado o 404 `not_found`.

### GET `/api/v1/files/{file_id}/versions`

Devuelve el historial de versiones del archivo, de la mas reciente a la mas antigua, con el hash de la version inmediatamente anterior:

```json
{
  "items": [
    {
      "id": "uuid",
      "file_id": "uuid",
      "version_number": 2,
      "sha256": "64 caracteres hex",
      "size_bytes": 12345,
      "created_by": "local_user",
      "created_at": "2026-12-16T09:00:00Z",
      "is_current": true,
      "previous_sha256": "64 caracteres hex de v1",
      "hash_changed": true
    },
    {
      "id": "uuid",
      "file_id": "uuid",
      "version_number": 1,
      "sha256": "64 caracteres hex de v1",
      "size_bytes": 10000,
      "created_by": "local_user",
      "created_at": "2026-12-15T10:00:00Z",
      "is_current": false,
      "previous_sha256": null,
      "hash_changed": null
    }
  ],
  "total": 2,
  "current_version": 2
}
```

`previous_sha256` y `hash_changed` son `null` para la version inicial. Responde `404 not_found` si el archivo no existe.

### POST `/api/v1/files/{file_id}/versions`

Agrega una nueva version del archivo (`multipart/form-data`, campo `file`) sin sobrescribir las anteriores. Respeta las mismas validaciones de extension, tamano y contenido que la carga inicial y conserva el `id` del archivo.

- La extension debe coincidir con la del archivo (`415` si no es `.dxf`, `422` si cambia la extension).
- El contenido debe ser distinto de la version actual por SHA-256 (`409 conflict` si es identico).
- No se permite si hay tareas activas (`409` con `active_tasks`).
- La version 1 conserva `originals/<file_id>.dxf` y `working/<file_id>.dxf`; las versiones `n >= 2` se guardan en `originals/<file_id>.v<n>.dxf` y `working/<file_id>.v<n>.dxf`. Se actualiza el manifiesto con `previous_sha256` y `version_created_at` y se registra la version en `file_versions` y la auditoria `file.version_created`.

Responde `201` con el mismo contrato `FileRead` de la carga inicial, con `version` y `sha256` actualizados.

### DELETE `/api/v1/files/{file_id}`

Elimina el archivo, todas sus versiones, todas las copias locales (`originals/`, `working/` de cada version y el manifiesto) y audita `file.deleted`. El historial de tareas y los reportes se conservan con `file_id: null` en `TaskResponse` y en el resultado persistido. Responde `204` sin cuerpo; `409 conflict` si el archivo tiene tareas activas.

### POST `/api/v1/files/{file_id}/analyze`

Encola el analisis de la copia de trabajo de la version vigente (`working/<file_id>.dxf` o `working/<file_id>.v<n>.dxf`) en modo **solo lectura** y responde de inmediato. Nunca modifica el original. La tarea registra en `input_data` el `file_version` y el `file_sha256` usados, de modo que la vista previa geometrica de analisis antiguos sigue leyendo la version que analizaron. El analisis se ejecuta en segundo plano en una cola en proceso (`ANALYSIS_MAX_WORKERS`, 2 por defecto; ADR-0007).

Cuerpo opcional (`application/json`); todos los campos tienen default `true`:

```json
{
  "calculate_area": true,
  "calculate_perimeter": true,
  "detect_open_boundaries": true,
  "detect_self_intersections": true,
  "detect_duplicates": true,
  "detect_overlaps": true,
  "check_text_bounds": true,
  "export_csv": true,
  "export_xlsx": true
}
```

Comportamiento:

1. Resuelve el archivo (404 `not_found` si no existe) y su copia de trabajo.
2. Crea la tarea en estado `pending` con `progress = "queued"` y la encola; registra auditoria `dxf.analysis_queued`.
3. En segundo plano lee el DXF con `ezdxf` (unidades desde `$INSUNITS`, capas, entidades, textos, bloques anidados, cotas, polilineas, limites y duplicados), calcula area/perimetro de forma determinista (arcos con bulge incluidos) y detecta contornos abiertos, invalidos, autointersectados, duplicados y superpuestos.
4. Persiste `tasks`, `task_runs` y `reports`, y registra auditoria (`dxf.analyzed`, `report.generated`).
5. Escribe `reports/<report_id>.json` y, si se solicita, `exports/<report_id>.csv|xlsx`.

Respuesta 202 Accepted (contrato `TaskResponse` inicial; el resultado completo llega al consultar `GET /tasks/{task_id}`):

```json
{
  "task_id": "uuid",
  "project_id": "uuid",
  "file_id": "uuid",
  "agent_id": "cad_agent",
  "action": "analyze_dxf",
  "status": "pending",
  "progress": "queued",
  "execution_mode": "read_only",
  "summary": {
    "detected": 0, "valid": 0, "open": 0, "invalid": 0, "warnings": 0,
    "entities_total": 0, "layers": 0, "texts": 0,
    "blocks_definitions": 0, "block_inserts": 0
  },
  "results": [],
  "inventory": {
    "entity_counts": {},
    "layers": [],
    "texts": [],
    "blocks": {"definitions": [], "inserts": [], "total_insert_entities": 0, "modelspace_inserts": 0},
    "dimensions": []
  },
  "warnings": [],
  "source": null,
  "report_id": null,
  "report_formats": ["json", "csv", "xlsx"],
  "error": null,
  "created_at": "2026-12-15T00:00:00Z",
  "completed_at": null
}
```

Cuando la tarea termina, `GET /api/v1/tasks/{task_id}` devuelve el mismo contrato con `status` terminal (`completed`, `completed_with_warnings`, `failed` o `cancelled`), `progress` (`done`, `failed` o `cancelled`), `results`, `inventory`, `source` y `report_id`:

```json
{
  "task_id": "uuid",
  "project_id": "uuid",
  "file_id": "uuid",
  "agent_id": "cad_agent",
  "action": "analyze_dxf",
  "status": "completed | completed_with_warnings | failed | cancelled",
  "execution_mode": "read_only",
  "summary": {
    "detected": 1, "valid": 1, "open": 0, "invalid": 0, "warnings": 0,
    "entities_total": 1, "layers": 2, "texts": 0,
    "blocks_definitions": 0, "block_inserts": 0
  },
  "results": [
    {
      "handle": "2F", "entity_type": "LWPOLYLINE", "layer": "MUROS",
      "closed": true, "valid": true, "status": "valid",
      "vertex_count": 4, "has_bulges": false,
      "area": 20.0, "area_signed": 20.0, "perimeter": 18.0, "length": 18.0,
      "area_m2": 20.0, "perimeter_m": 18.0,
      "self_intersecting": false, "issues": []
    }
  ],
  "inventory": {
    "entity_counts": {"LWPOLYLINE": 1},
    "layers": [{"name": "MUROS", "color": 7, "linetype": "Continuous", "entity_count": 1}],
    "texts": [],
    "blocks": {"definitions": [], "inserts": [], "total_insert_entities": 0, "modelspace_inserts": 0},
    "dimensions": []
  },
  "warnings": [],
  "source": {
    "file_id": "uuid", "filename": "plano.dxf", "file_hash": "sha256",
    "units_code": 6, "units": "m", "units_label": "metros", "units_known": true,
    "dxf_version": "AC1024", "tolerance": 1e-06
  },
  "report_id": "uuid",
  "report_formats": ["json", "csv", "xlsx"],
  "progress": "done",
  "error": null,
  "created_at": "2026-12-15T00:00:00Z",
  "completed_at": "2026-12-15T00:00:01Z"
}
```

Etapas de `progress`: `queued`, `reading_dxf`, `analyzing_geometry`, `writing_reports`, `done`, `failed`, `cancelled`, `cancelling`. El campo es opcional en el contrato para mantener compatibilidad con tareas antiguas.

Notas:

- `area`/`perimeter` se expresan en **unidades del dibujo**; `area_m2`/`perimeter_m` solo se rellenan si las unidades son conocidas. Si `$INSUNITS` es 0 o desconocido se emite la advertencia `units_unknown` y las conversiones quedan en `null`.
- Las polilineas abiertas no tienen area ni perimetro de contorno; se informa su longitud como dato auxiliar y la advertencia `open_polyline`.
- Las advertencias incluyen `code`, `message`, `severity`, `entity_handle`, `layer` y `details`.
- Limites de costo: si una polilinea supera `ANALYSIS_MAX_SELF_INTERSECTION_EDGES` (2000 por defecto) no se ejecuta el chequeo O(n^2) y se emite `self_intersection_check_skipped`; si el proyecto supera `ANALYSIS_MAX_OVERLAP_CONTOURS` (300) o `ANALYSIS_MAX_OVERLAP_EDGES` (20000) no se comparan superposiciones y se emite `overlap_check_skipped`. Las areas individuales se conservan, pero el resultado advierte que esa verificacion no se realizo.
- Si el analisis falla antes de completar los reportes, los archivos parciales se eliminan y la tarea queda `failed` con `error.code = "analysis_failed"`.
- Si el proceso se reinicia con tareas activas, al arrancar se marcan como `failed` con error `interrupted` y auditoria `task.interrupted`; no se reanudan automaticamente.

Cada advertencia usa uno de estos codigos: `open_polyline`, `self_intersection`, `self_intersection_check_skipped`, `invalid_contour`, `units_unknown`, `duplicate_entities`, `overlapping_contours`, `overlap_check_skipped`, `text_out_of_bounds`, `no_polylines`.

### GET `/api/v1/tasks/{task_id}`

Devuelve el mismo contrato `TaskResponse` con el estado actual de la tarea (404 `not_found` si no existe). Es el endpoint de polling para las tareas `pending`/`running`/`cancelling`.

### GET `/api/v1/tasks/{task_id}/geometry`

Vista previa 2D de solo lectura para el visor. Solo aplica a tareas `analyze_dxf` en estado `completed` o `completed_with_warnings` (409 `conflict` si no esta completada; 404 si la tarea o la copia de trabajo no existen). Recalcula los contornos linealizados desde la copia de trabajo con codigo determinista (arcos con bulge incluidos), sin persistir vertices ni modificar el DXF original.

- `bounds` contiene `min_x`, `min_y`, `max_x`, `max_y` de los contornos visibles, o `null` si no hay puntos.
- `units`, `units_label`, `units_known` y `tolerance` provienen del analisis (`$INSUNITS` y tolerancia geometrica).
- `contours` incluye `handle`, `entity_type`, `layer`, `closed`, `valid`, `status`, `has_bulges`, `points` (`[{x, y}]` redondeados a 6 decimales), `area`, `area_m2`, `perimeter`, `perimeter_m`, `issues` y `truncated`.
- `layers` replica las capas del inventario (incluidas las implicitas) y `warnings` las advertencias del analisis.
- Limites: hasta 200 contornos y 2000 puntos por contorno; al excederlos se marca `contours_truncated` o `truncated` y la interfaz lo advierte. El analisis y los reportes conservan la geometria completa.

```json
{
  "task_id": "uuid",
  "file_id": "uuid",
  "filename": "fx01_rect_closed_m.dxf",
  "file_hash": "sha256",
  "units": "m",
  "units_label": "Metros",
  "units_known": true,
  "tolerance": 0.000001,
  "bounds": {"min_x": 0.0, "min_y": 0.0, "max_x": 5.0, "max_y": 4.0},
  "contours": [
    {
      "handle": "2F",
      "entity_type": "LWPOLYLINE",
      "layer": "MUROS",
      "closed": true,
      "valid": true,
      "status": "valid",
      "has_bulges": false,
      "points": [{"x": 0.0, "y": 0.0}, {"x": 5.0, "y": 0.0}, {"x": 5.0, "y": 4.0}, {"x": 0.0, "y": 4.0}],
      "area": 20.0,
      "area_m2": 20.0,
      "perimeter": 18.0,
      "perimeter_m": 18.0,
      "issues": [],
      "truncated": false
    }
  ],
  "layers": [{"name": "MUROS", "color": 7, "linetype": "Continuous", "entity_count": 1, "defined_in_table": false}],
  "warnings": [],
  "contours_truncated": false
}
```

### GET `/api/v1/projects/{project_id}/tasks`

Lista paginada de tareas del proyecto, de la mas reciente a la mas antigua. Parametros `limit` (1-100, por defecto 20) y `offset` (>= 0), mas filtros opcionales: `status` repetible con estados validos (`pending`, `running`, `cancelling`, `completed`, `completed_with_warnings`, `failed`, `cancelled`, `pending_approval`, `approved`; un valor invalido devuelve `422 validation_error`), y `created_from`/`created_to` (`YYYY-MM-DD`, rango inclusivo UTC; `422 invalid_input` si el rango es invalido). `total` refleja el resultado filtrado. Devuelve 404 si el proyecto no existe.

```json
{
  "items": [
    {
      "task_id": "uuid",
      "project_id": "uuid",
      "file_id": "uuid",
      "action": "analyze_dxf",
      "status": "completed",
      "summary": {"detected": 1, "valid": 1, "open": 0, "invalid": 0, "warnings": 0},
      "report_id": "uuid",
      "progress": "done",
      "created_at": "2026-12-15T00:00:00Z",
      "completed_at": "2026-12-15T00:00:01Z"
    }
  ],
  "total": 1,
  "limit": 20,
  "offset": 0
}
```

El cliente usa `GET /tasks/{task_id}` para obtener el resultado completo al seleccionar una entrada y `GET /tasks/{task_id}/geometry` para cargar la vista previa geometrica de solo lectura en el visor SVG.

### POST `/api/v1/tasks/{task_id}/approve`

Aprueba una tarea en estado `pending_approval` (flujo reservado para acciones con escritura; el analisis actual es `read_only` y termina en `completed*`). Respuesta `TaskResponse`; 409 `conflict` si la tarea no esta pendiente; 404 si no existe.

### POST `/api/v1/tasks/{task_id}/cancel`

Cancela un analisis en curso:

- Si la tarea esta `pending`, la marca `cancelled` de inmediato y avisa al runner para que no la ejecute.
- Si esta `running`, activa la cancelacion cooperativa y devuelve `status = "cancelling"`; el analisis se detiene en el siguiente punto de control (etapas o contornos), elimina reportes parciales y termina como `cancelled` con `error.code = "cancelled"`.
- Si ya esta `cancelling`, devuelve el estado actual.
- Si la tarea ya termino (`completed`, `completed_with_warnings`, `failed` o `cancelled`) o no esta en ejecucion en este proceso, responde 409 `conflict`; 404 si no existe.

Audita `task.cancel_requested` (al pedir la detencion de una tarea en ejecucion) y `task.cancelled` (al completar la cancelacion). Respuesta `TaskResponse`.

### GET `/api/v1/reports/{report_id}`

Metadatos del reporte generado:

```json
{
  "id": "uuid",
  "project_id": "uuid",
  "file_id": "uuid",
  "task_id": "uuid",
  "report_type": "area_report",
  "title": "Reporte de areas - plano.dxf",
  "available_formats": ["json", "csv", "xlsx"],
  "files": {
    "json": "/api/v1/reports/<id>/download?format=json",
    "csv": "/api/v1/reports/<id>/download?format=csv",
    "xlsx": "/api/v1/reports/<id>/download?format=xlsx"
  },
  "summary": {"detected": 1, "valid": 1, "...": "..."},
  "source": {"filename": "plano.dxf", "file_hash": "sha256", "units": "m", "...": "..."},
  "created_at": "2026-12-15T00:00:01Z"
}
```

### GET `/api/v1/reports/{report_id}/download?format=json|csv|xlsx`

Descarga el archivo del reporte. `format` por defecto `json`. Devuelve 404 `not_found` si el formato no fue generado o el archivo no existe, y 422 `validation_error` si el formato no es valido. Los tipos MIME son `application/json`, `text/csv; charset=utf-8` y el de hoja de calculo OOXML.

### GET `/api/v1/projects/{project_id}/reports`

Lista paginada de reportes del proyecto, del mas reciente al mas antiguo. Parametros `limit` (1-100, por defecto 20) y `offset` (>= 0), mas filtros opcionales: `q` (hasta 150 caracteres, busca en el titulo sin distinguir mayusculas y escapa `%`/`_`) y `created_from`/`created_to` (`YYYY-MM-DD`, rango inclusivo UTC; `422 invalid_input` si el rango es invalido). `total` refleja el resultado filtrado. Cada elemento usa el contrato `ReportRead` descrito arriba; 404 si el proyecto no existe.

### DELETE `/api/v1/reports/{report_id}`

Elimina el reporte y sus archivos JSON/CSV/XLSX; limpia `report_id` y `report_formats` en el resultado de su tarea y audita `report.deleted`. Responde `204` sin cuerpo; `404` si no existe.

Contenido de los reportes:

- **JSON:** el objeto completo de analisis (fuente, hash, unidades, tolerancia, resumen, resultados, inventario y advertencias).
- **CSV:** cabecera `#` con metadatos (archivo, hash, unidades, tolerancia, metodo, nota) y filas por polilinea; las advertencias se anexan al final. Codificacion UTF-8 con BOM para Excel.
- **XLSX:** hojas `Resumen`, `Areas`, `Capas`, `Bloques`, `Textos`, `Inventario` y `Advertencias`.

## 3. Asistente IA local

El asistente usa Ollama en `http://127.0.0.1:11434` con el modelo configurado (`OLLAMA_MODEL`, por defecto `qwen3.5:4b`). Es **local-first**: no se envian datos a servicios externos y no se requiere autorizacion de red.

Reglas de privacidad y fundamentacion:

1. El modelo **nunca recibe el archivo DXF completo** ni geometria cruda. Solo recibe un resumen acotado (unos 6000 caracteres por defecto) con fuente, hash, unidades, conteos, areas validas (hasta 40), advertencias (hasta 20) e inventario.
2. El usuario puede desactivar el contexto de analisis con `include_analysis_context=false`; en ese caso solo se envia el nombre/descripcion del proyecto y la pregunta.
3. La respuesta incluye `context` con lo que se envio (tarea/reporte, archivo, unidades, resumen, caracteres y si hubo truncamiento) para trazabilidad.
4. Se registra auditoria (`assistant.chat`) con proveedor, modelo, finalidad, longitudes y tarea/reporte, **sin** el contenido de los mensajes.
5. El contexto y los nombres de capas se tratan como datos no confiables (defensa ante inyeccion de prompts). El modelo no ejecuta herramientas ni comandos.

### POST `/api/v1/projects/{project_id}/chat`

Cuerpo:

```json
{
  "message": "Que area se calculo y que no puedo concluir?",
  "conversation_id": "uuid opcional; si se omite se crea una nueva",
  "task_id": "uuid opcional; tarea de analisis a usar como contexto",
  "report_id": "uuid opcional; reporte a usar como contexto (no ambos)",
  "include_analysis_context": true,
  "history_limit": 6
}
```

- `message`: obligatorio, 1-8000 caracteres tras `strip`.
- `task_id` y `report_id` son mutuamente excluyentes; si ambos se envian, 422.
- Si no se indica ninguno, se usa el ultimo analisis completado del proyecto (`context.auto_selected=true`).
- `history_limit`: 0-20; se acota ademas con `AI_MAX_HISTORY_MESSAGES` (8 por defecto).
- La tarea o el reporte deben pertenecer al proyecto; si no, 404 `not_found`.

Respuesta 200:

```json
{
  "conversation_id": "uuid",
  "reply": "Segun el resumen verificado...",
  "provider": "ollama",
  "model": "qwen3.5:4b",
  "duration_ms": 6900,
  "context": {
    "task_id": "uuid",
    "report_id": null,
    "file_id": "uuid",
    "filename": "fx01_rect_closed_m.dxf",
    "units": "m",
    "summary": {"detected": 1, "valid": 1, "open": 0, "invalid": 0, "warnings": 0},
    "warnings_count": 0,
    "context_chars": 1234,
    "truncated": false,
    "auto_selected": false
  },
  "usage": {"prompt_tokens": 812, "completion_tokens": 240},
  "warnings": [],
  "created_at": "2026-12-15T00:00:00Z"
}
```

Errores:

- 503 `ai_unavailable` si Ollama no responde, el modelo no esta instalado, el asistente esta deshabilitado (`AI_ENABLED=false`) o el proveedor no es local.
- El detalle incluye `code`, `reason`, `provider` y `model` para diagnostico local.
- Concurrencia: se permite `AI_MAX_CONCURRENT_REQUESTS` consultas simultaneas (1 por defecto); si todas estan ocupadas se espera hasta `AI_QUEUE_TIMEOUT_SECONDS` (3 s por defecto) y luego se devuelve 503 con `details.code = "ai_busy"`, `max_concurrent` y una indicacion para reintentar. Se audita `assistant.chat_busy`.
- `AI_PROVIDER=ollama` se acepta como alias de `local`; cualquier otro proveedor requiere `ENABLE_EXTERNAL_AI=true` y sigue rechazandose como no implementado.

### GET `/api/v1/projects/{project_id}/chat/history`

Parametros: `conversation_id` (opcional) y `limit` (1-200, por defecto 50). Devuelve los ultimos mensajes en orden cronologico:

```json
{
  "items": [
    {"id": "uuid", "conversation_id": "uuid", "role": "user", "content": "...", "provider": null, "model": null, "created_at": "..."},
    {"id": "uuid", "conversation_id": "uuid", "role": "assistant", "content": "...", "provider": "ollama", "model": "qwen3.5:4b", "created_at": "..."}
  ],
  "total": 2,
  "limit": 50,
  "conversation_id": "uuid"
}
```

### GET `/api/v1/ai/status`

Estado del proveedor sin lanzar error si Ollama esta apagado:

```json
{
  "enabled": true,
  "provider": "local",
  "base_url": "http://127.0.0.1:11434",
  "model": "qwen3.5:4b",
  "available": true,
  "model_available": true,
  "models": ["qwen2.5-coder:7b", "qwen3.5:4b"],
  "think": false,
  "external_ai_enabled": false,
  "timeout_seconds": 120.0,
  "error": null
}
```

## 4. Interfaz web y endpoints previstos

- `GET /app/` sirve la interfaz compilada (si existe `apps/frontend/dist`); `/` redirige alli. En desarrollo se usa Vite en `http://127.0.0.1:5173/` con CORS habilitado para ese origen.
- En el resultado del analisis la interfaz muestra el visor geometrico SVG (`GET /tasks/{id}/geometry`) con contornos linealizados, colores y casillas por capa, handles opcionales, aviso de truncado y reintento ante error; es de solo lectura y no modifica el DXF original.
- Al seleccionar un proyecto la interfaz restaura la ultima conversacion del asistente desde `GET /projects/{id}/chat/history` y guarda el `conversation_id` en `localStorage`; "Nueva conversacion" inicia un hilo limpio.
- Tras `POST /files/{id}/analyze` la interfaz consulta `GET /tasks/{id}` cada 400 ms hasta un estado terminal, muestra la etapa (`progress`) y un boton "Cancelar analisis" que llama a `POST /tasks/{id}/cancel`; si la respuesta inicial ya es terminal no hace polling.
- La interfaz carga las primeras 20 tareas y 20 reportes del proyecto y pide paginas siguientes con `GET /projects/{id}/tasks?limit=20&offset=N` y `GET /projects/{id}/reports?limit=20&offset=N` cuando se usa "Cargar mas"; los totales provienen del campo `total`.
- La interfaz esta pensada para uso local y no envia `API_TOKEN`; si expone la API en red, los clientes deben autenticarse con la cabecera correspondiente.
- Endpoints de Revit/SketchUp/MEP y RAG (fases posteriores).
