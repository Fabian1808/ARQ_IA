# ADR-0018: Busqueda y filtros en listados

- **Estado:** Aceptado
- **Fecha:** 2026-12-19
- **Responsable:** Propietario del proyecto ARQ-AI
- **Referencias:** `docs/audit/2026-12-15-product-and-engineering-audit.md` (P2-11), `docs/api/API.md`, `docs/development/FRONTEND.md`

## Contexto

Las listas de proyectos, archivos, analisis, reportes y auditoria crecen con el uso local. Sin criterios de busqueda, el usuario debe recorrer paginas completas para encontrar un proyecto archivado, un archivo concreto, un analisis fallido, un reporte generado en una fecha o un evento de auditoria. Los listados paginados ya devuelven `total`, pero no aceptaban filtros.

## Decision

1. **Filtros del lado del servidor en listados paginados.** `GET /projects`, `GET /projects/{id}/tasks`, `GET /projects/{id}/reports` y `GET /projects/{id}/audit` aceptan parametros opcionales de consulta y devuelven `total` filtrado. `GET /projects/{id}/files` acepta `q` sobre el nombre. Sin parametros, las respuestas y el orden actuales no cambian.
2. **Busqueda de texto normalizada.** `app/services/filters.py` recorta espacios (`clean_search`); un texto vacio equivale a sin filtro. Las busquedas por nombre, descripcion, nombre de archivo y titulo usan `icontains(..., autoescape=True)`, por lo que `%` y `_` se comparan como caracteres literales en SQLite y PostgreSQL.
3. **Rango de fechas inclusivo en UTC.** `created_from` y `created_to` son fechas `YYYY-MM-DD`; `created_range` las convierte en `[inicio, fin)` con `created_at >= from 00:00 UTC` y `created_at < (to + 1 dia) 00:00 UTC`. Si la fecha inicial es posterior a la final se responde `422 invalid_input` con `details.created_from` y `details.created_to`.
4. **Estados validados.** `GET /projects` acepta `status=active|archived` (validado con `Literal`; otro valor devuelve `422 validation_error`). `GET /projects/{id}/tasks` acepta `status` repetible con cualquiera de los estados de tarea (`pending`, `running`, `cancelling`, `completed`, `completed_with_warnings`, `failed`, `cancelled`, `pending_approval`, `approved`) y los combina con `IN`.
5. **Interfaz.** El sidebar de proyectos busca por texto (debounce de 250 ms) y filtra por estado, mostrando el total filtrado y un boton "Limpiar filtros". El workspace busca archivos localmente por nombre (el listado no es paginado) y filtra el historial de analisis por estado y fechas. Reportes filtra por titulo y fechas; Auditoria por accion y fechas. Cada vista distingue lista vacia de "sin coincidencias" y ofrece limpiar filtros. Los filtros de actividad se reinician al cambiar de proyecto y las peticiones de filtros usan contadores de ejecucion para descartar respuestas obsoletas.
6. **Paginacion incremental coherente.** "Cargar mas" envia los filtros activos junto con `limit`/`offset`; refrescar tras analizar, eliminar o actualizar respeta los filtros vigentes del proyecto.

## Consecuencias

- **Positivas:** el usuario encuentra rapidamente proyectos, archivos, analisis, reportes y eventos; el filtrado es determinista y se prueba en backend y frontend; el contrato existente sin filtros se mantiene; los comodines SQL no amplian las busquedas.
- **Negativas y limites:** la busqueda es por subcadena sensible a mayusculas/minusculas segun la base (`icontains`) pero no por palabras clave ni por contenido del DXF; no hay orden configurable; el rango de fechas se interpreta en UTC; los filtros de proyectos no se conservan al recargar la pagina; la busqueda de archivos es en cliente porque el endpoint de archivos no pagina.
- **Compatibilidad:** no requiere migracion ni cambios de esquema; los parametros nuevos son opcionales y las llamadas existentes siguen funcionando igual.
