# ARQ-AI - Retencion y limpieza de datos

**Fecha:** 2026-12-17\
**Scripts:** `scripts/cleanup.py` y `scripts/cleanup.ps1`\
**Pruebas:** `apps/backend/tests/test_retention.py`, `apps/backend/tests/test_files.py`\
**Decision:** ADR-0009

## 1. Que limpia y que conserva

La limpieza actua solo sobre analisis DXF y sus reportes:

- **Elimina:** tareas `analyze_dxf` en estado terminal (`completed`, `completed_with_warnings`, `failed`, `cancelled`) mas antiguas que `RETENTION_DAYS`, sus `task_runs`, sus reportes y los archivos asociados en `reports/` (JSON) y `exports/` (CSV/XLSX). Tambien elimina reportes/exportaciones antiguos sin registro en base de datos y temporales `.upload-*.tmp` antiguos en `working/`.
- **Conserva siempre:** los ultimos `RETENTION_KEEP_LATEST` analisis por archivo (o por proyecto si la tarea no tiene archivo), aunque superen la antiguedad; proyectos, archivos cargados, `originals/`, `manifests/`, el historial de chat (solo se limpia `context_task_id` si apuntaba a una tarea eliminada) y los eventos de auditoria.
- Cada ejecucion registra un evento `audit_events` con accion `retention.cleanup`, corte, cantidad de tareas/reportes/archivos y bytes planificados.

## 2. Configuracion

En `.env`:

```dotenv
RETENTION_DAYS=30
RETENTION_KEEP_LATEST=1
```

- `RETENTION_DAYS`: antiguedad minima en dias para considerar antiguo un analisis/reporte.
- `RETENTION_KEEP_LATEST`: cantidad minima de analisis recientes que se conservan por archivo (debe ser >= 1).

## 3. Uso

```powershell
# Simulacion: muestra que se eliminaria sin tocar nada
.\scripts\cleanup.ps1
.\scripts\cleanup.ps1 -Days 60 -KeepLatest 2

# Aplicar: muestra el plan y pide escribir CONFIRMAR
.\scripts\cleanup.ps1 -Apply

# Aplicar sin confirmacion interactiva (automatizacion)
.\scripts\cleanup.ps1 -Apply -Yes
```

Uso directo del modulo:

```powershell
.\.venv\Scripts\python.exe scripts\cleanup.py --days 30 --keep-latest 1
.\.venv\Scripts\python.exe scripts\cleanup.py --apply --yes --json
```

Opciones utiles: `--database-url` y `--storage-root` sobrescriben `DATABASE_URL` y `STORAGE_ROOT`; `--json` devuelve el plan o el resultado en JSON.

Recomendacion: ejecute `.\scripts\backup.ps1` antes de una limpieza con `-Apply` y revise primero la simulacion.

## 4. Deduplicacion por hash

Al cargar un DXF, el backend calcula su SHA-256. Si el proyecto ya contiene un archivo con el mismo hash, reutiliza ese registro (misma respuesta `201` y mismo `id`), elimina el temporal y audita `file.deduplicated`; no crea otro original, copia de trabajo ni manifiesto. El mismo contenido en otro proyecto crea un registro independiente. Si se necesita una garantia estricta ante cargas concurrentes, la restriccion unica en base de datos queda como mejora futura.

## 5. Limites

- No elimina proyectos ni archivos cargados (CRUD pendiente en P2-4).
- No hay limpieza automatica programada: ejecutela manualmente o desde el Programador de tareas.
- No limpia la tabla `audit_events` ni `chat_messages`; son trazabilidad e historial.
- Si un archivo no se puede borrar por permisos, se informa como advertencia y queda para la siguiente ejecucion.
- Con PostgreSQL el script funciona igual mediante `DATABASE_URL`; para respaldo de la base use `pg_dump`.
