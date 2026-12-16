# ARQ-AI - API HTTP

**Version:** v1 (Fase 1, Dias 3-8)\
**Prefijo:** `/api/v1`\
**Base local:** `http://127.0.0.1:8000`\
**OpenAPI interactivo:** `/docs` (Swagger UI) y `/openapi.json`\
**Referencia:** `ARQ-AI_MASTER_PLAN.md` §16.

## 1. Convenciones

- Todas las peticiones y respuestas usan JSON UTF-8, salvo la carga de archivos (`multipart/form-data`).
- Identificadores UUID v4.
- Fechas en UTC con sufijo `Z` en las respuestas.
- Autenticacion: no habilitada en la version local de un solo usuario (actor `local_user`). La separacion logica de permisos se mantiene para futuras ampliaciones.
- Formato de error consistente en todos los endpoints:

```json
{
  "error": {
    "code": "not_found",
    "message": "Proyecto no encontrado",
    "details": {"project_id": "..."}
  }
}
```

Codigos de error usados: `validation_error` (422), `not_found` (404), `unsupported_media_type` (415), `payload_too_large` (413), `invalid_input` (422), `invalid_path` (400), `internal_error` (500), `http_error` (otros).

## 2. Endpoints implementados

### GET `/api/v1/health`

Estado del servicio.

Respuesta 200:

```json
{"status": "ok", "app": "ARQ-AI", "version": "0.0.0", "environment": "development"}
```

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

### GET `/api/v1/projects`

Listado paginado ordenado por creacion descendente.

Parametros de consulta:

| Parametro | Tipo | Default | Limites |
| --- | --- | --- | --- |
| `limit` | entero | 20 | 1-100 |
| `offset` | entero | 0 | >= 0 |

Respuesta 200:

```json
{"items": [], "total": 0, "limit": 20, "offset": 0}
```

### GET `/api/v1/projects/{project_id}`

Devuelve un proyecto o 404 `not_found`.

### POST `/api/v1/projects/{project_id}/files`

Carga segura de un archivo (`multipart/form-data`, campo `file`).

Validaciones aplicadas:

1. El proyecto existe (404 si no).
2. Nombre saneado: se eliminan componentes de ruta enviados por el cliente (`../../evil.dxf` -> `evil.dxf`).
3. Extension en lista permitida: `.dxf` (415 si no).
4. Tamano maximo `MAX_UPLOAD_MB` (413 si se supera) y archivo no vacio (422).
5. Contenido real validado con `ezdxf` (422 si no es un DXF ASCII valido; el DXF binario se rechaza con indicacion de guardar como ASCII).
6. SHA-256 calculado durante la carga.
7. Original almacenado en `originals/<file_id>.dxf`; copia de trabajo en `working/<file_id>.dxf`; manifiesto en `manifests/<file_id>.json`.
8. Se registran `files`, `file_versions` (version 1) y un evento `audit_events` (`file.uploaded`).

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

Lista los archivos del proyecto (metadatos), ordenados por creacion descendente:

```json
{"items": [], "total": 0}
```

### GET `/api/v1/files/{file_id}`

Metadatos de un archivo registrado o 404 `not_found`.

### POST `/api/v1/files/{file_id}/analyze`

Analiza la copia de trabajo (`working/<file_id>.dxf`) en modo **solo lectura** y genera reportes. Nunca modifica el original.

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
2. Lee el DXF con `ezdxf` (unidades desde `$INSUNITS`, capas, entidades, textos, bloques anidados, cotas, polilineas, limites y duplicados).
3. Calcula area/perimetro de forma determinista (arcos con bulge incluidos) y detecta contornos abiertos, invalidos, autointersectados, duplicados y superpuestos.
4. Persiste `tasks`, `task_runs` y `reports`, y registra auditoria (`dxf.analyzed`, `report.generated`).
5. Escribe `reports/<report_id>.json` y, si se solicita, `exports/<report_id>.csv|xlsx`.

Respuesta 201 (contrato `TaskResponse`):

```json
{
  "task_id": "uuid",
  "project_id": "uuid",
  "file_id": "uuid",
  "agent_id": "cad_agent",
  "action": "analyze_dxf",
  "status": "completed | completed_with_warnings | failed",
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
  "error": null,
  "created_at": "2026-12-15T00:00:00Z",
  "completed_at": "2026-12-15T00:00:01Z"
}
```

Notas:

- `area`/`perimeter` se expresan en **unidades del dibujo**; `area_m2`/`perimeter_m` solo se rellenan si las unidades son conocidas. Si `$INSUNITS` es 0 o desconocido se emite la advertencia `units_unknown` y las conversiones quedan en `null`.
- Las polilineas abiertas no tienen area ni perimetro de contorno; se informa su longitud como dato auxiliar y la advertencia `open_polyline`.
- Las advertencias incluyen `code`, `message`, `severity`, `entity_handle`, `layer` y `details`.

Cada advertencia usa uno de estos codigos: `open_polyline`, `self_intersection`, `invalid_contour`, `units_unknown`, `duplicate_entities`, `overlapping_contours`, `text_out_of_bounds`, `no_polylines`.

### GET `/api/v1/tasks/{task_id}`

Devuelve el mismo contrato `TaskResponse` con el estado actual de la tarea (404 `not_found` si no existe).

### POST `/api/v1/tasks/{task_id}/approve`

Aprueba una tarea en estado `pending_approval` (flujo reservado para acciones con escritura; el analisis actual es `read_only` y termina en `completed*`). Respuesta `TaskResponse`; 409 `conflict` si la tarea no esta pendiente; 404 si no existe.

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

Contenido de los reportes:

- **JSON:** el objeto completo de analisis (fuente, hash, unidades, tolerancia, resumen, resultados, inventario y advertencias).
- **CSV:** cabecera `#` con metadatos (archivo, hash, unidades, tolerancia, metodo, nota) y filas por polilinea; las advertencias se anexan al final. Codificacion UTF-8 con BOM para Excel.
- **XLSX:** hojas `Resumen`, `Areas`, `Capas`, `Bloques`, `Textos`, `Inventario` y `Advertencias`.

## 3. Endpoints previstos (aun no implementados)

- `POST /api/v1/projects/{id}/chat` (Dia 9, asistente IA local).
- Endpoints de Revit/SketchUp/MEP y RAG (fases posteriores).
