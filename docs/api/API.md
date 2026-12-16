# ARQ-AI - API HTTP

**Version:** v1 (Fase 1, Dias 3-5)\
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

## 3. Endpoints previstos (aun no implementados)

- `POST /api/v1/files/{id}/analyze` (Dia 6-7)
- `GET /api/v1/tasks/{id}` y `POST /api/v1/tasks/{id}/approve` (Dia 6+)
- `POST /api/v1/projects/{id}/chat` (Dia 9)
- `GET /api/v1/reports/{id}` (Dia 8)
