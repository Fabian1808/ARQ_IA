# ADR-0009: Retencion, limpieza controlada y deduplicacion por hash

- **Estado:** Aceptado
- **Fecha:** 2026-12-17
- **Responsable:** Propietario del proyecto ARQ-AI
- **Referencias:** `docs/audit/2026-12-15-product-and-engineering-audit.md` (P1-8), `docs/development/BACKUP.md`

## Contexto

Cada analisis DXF crea una tarea, su ejecucion, un reporte y hasta tres archivos (JSON, CSV y XLSX). Sin una politica de retencion, `data/` crece de forma indefinida. Ademas, volver a cargar el mismo DXF en un proyecto duplicaba el original, la copia de trabajo y el manifiesto aunque el SHA-256 fuera identico. La auditoria P1-8 pide una politica de retencion, deduplicacion por hash y un comando de limpieza con confirmacion.

## Decision

1. **Deduplicacion por hash en la carga.** `POST /api/v1/projects/{project_id}/files` calcula el SHA-256 durante la carga; si el proyecto ya tiene un archivo con ese hash, elimina el temporal y devuelve el registro existente (misma respuesta `201`) sin crear otra copia en `originals/`, `working/` ni `manifests/`. Se audita `file.deduplicated`. La deduplicacion es por proyecto: el mismo plano en otro proyecto crea su propio registro. Es una comprobacion a nivel de aplicacion (sin indice unico en base de datos para no exigir migracion).
2. **Politica de retencion configurable.** Nuevas variables `RETENTION_DAYS` (30 por defecto) y `RETENTION_KEEP_LATEST` (1 por defecto). Solo se consideran tareas de analisis (`analyze_dxf`) en estado terminal (`completed`, `completed_with_warnings`, `failed`, `cancelled`) y sus reportes asociados. Siempre se conservan los ultimos `RETENTION_KEEP_LATEST` analisis por archivo (o por proyecto si la tarea no tiene archivo), aunque superen la antiguedad.
3. **Planificacion separada de ejecucion.** `app/services/retention.py` expone `plan_cleanup` (solo lectura, calcula tareas, reportes, archivos y bytes) y `apply_cleanup` (elimina registros y archivos). `apply_cleanup` limpia `chat_messages.context_task_id` de las tareas eliminadas, borra reportes y tareas, elimina archivos de `reports/` y `exports/` asociados, y registra auditoria `retention.cleanup`.
4. **Archivos huerfanos y temporales.** La limpieza tambien elimina archivos antiguos de `reports/` y `exports/` sin registro en base de datos y temporales `.upload-*.tmp` de `working/`. Nunca toca `originals/`, `manifests/`, proyectos, archivos cargados ni mensajes de chat.
5. **Comando con confirmacion.** `scripts/cleanup.py` (y `scripts/cleanup.ps1`) simula por defecto (dry-run). Con `--apply` muestra el plan y exige escribir `CONFIRMAR`; `--yes` omite la confirmacion para automatizacion y `--json` devuelve el resultado estructurado. Soporta `--days`, `--keep-latest`, `--database-url` y `--storage-root`.

## Consecuencias

- **Positivas:** el crecimiento de `data/` queda acotado y auditable; recargar el mismo DXF no duplica almacenamiento; la simulacion permite revisar que se borrara antes de aplicar; los originales y el ultimo analisis de cada archivo quedan protegidos.
- **Negativas y limites:** la retencion solo aplica a analisis/reportes, no a proyectos ni archivos cargados (el CRUD completo sigue en P2-4); no hay tarea programada, el comando se ejecuta manualmente o desde el Programador de tareas; la deduplicacion por hash no reemplaza una restriccion unica de base de datos ante cargas concurrentes; si un archivo de reporte no se puede borrar se emite advertencia y queda como huerfano para la siguiente pasada.
- **Compatibilidad:** no hay migracion de base de datos; la respuesta de carga mantiene el contrato `FileRead` y el codigo `201`; las pruebas existentes de carga duplicada se actualizaron para reflejar la reutilizacion por hash.
- **Pruebas:** `apps/backend/tests/test_retention.py` y `apps/backend/tests/test_files.py`.

## Alternativas consideradas

- **Borrar automaticamente al superar un umbral:** podria eliminar evidencia que el usuario necesita sin aviso; se prefiere comando explicito con simulacion y confirmacion.
- **Eliminar proyectos o archivos antiguos:** rompe la trazabilidad de originales y el alcance de P1-8; se limita a analisis/reportes y queda para el CRUD (P2-4).
- **Rechazar cargas duplicadas con `409`:** rompe el flujo de la interfaz al recargar el mismo plano; reutilizar el registro existente mantiene el flujo y evita duplicados.
