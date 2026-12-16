# ARQ-AI - Respaldo y restauracion de datos locales

**Fecha:** 2026-12-16\
**Scripts:** `scripts/backup.ps1`, `scripts/restore.ps1` y `scripts/backup_restore.py`\
**Pruebas:** `apps/backend/tests/test_backup_restore.py`

## 1. Que respalda

Todo el contenido de `data/`: base SQLite local (por defecto `data/arqai_dev.db`) y la carpeta `projects/` con originales, copias de trabajo, reportes y manifiestos.

- Las bases SQLite se copian con la API de respaldo en linea de `sqlite3`, por lo que el ZIP es consistente aunque el backend este en ejecucion. Los archivos `-wal`, `-shm` y `-journal` no se incluyen por separado.
- `.env` y secretos viven fuera de `data/` y no se incluyen.
- Si `DATABASE_URL` apunta a PostgreSQL, el respaldo solo cubre los archivos de `data/` y el manifiesto emite una advertencia: la base debe respaldarse con `pg_dump` y restaurarse con `pg_restore`.

## 2. Crear un respaldo

```powershell
.\scripts\backup.ps1
.\scripts\backup.ps1 -Output D:\respaldos -Label antes-de-cambios
```

Genera `backups\arqai-backup-AAAAMMDD-HHMMSS[-etiqueta].zip` (ignorado por Git). El archivo contiene:

- `manifest.json`: fecha UTC, `total_files`, `total_bytes`, bases SQLite detectadas con `integrity: ok`, advertencias y por cada archivo su ruta `data/...`, tamano y SHA-256.
- `data/...`: copia de los archivos.

Al terminar, el script verifica el ZIP recien creado (estructura, rutas y checksums) antes de informar exito. El ZIP se escribe primero como archivo temporal y se renombra al final: un fallo no deja un respaldo a medias con el nombre definitivo.

### Uso directo del modulo

```powershell
.\.venv\Scripts\python.exe scripts\backup_restore.py backup --data-dir data --output backups
```

## 3. Restaurar un respaldo

**Detenga el backend antes de restaurar** (uvicorn o `scripts\dev.ps1`).

```powershell
.\scripts\restore.ps1 backups\arqai-backup-20261216-101500.zip -Force
.\scripts\restore.ps1 backups\arqai-backup-....zip -DataDir D:\datos\arqai -Force
```

Comportamiento:

1. Valida el ZIP: manifiesto legible, rutas confinadas a `data/` (sin `..`, rutas absolutas, backslashes ni entradas duplicadas), correspondencia exacta entre manifiesto y contenido y SHA-256 de cada archivo.
2. Extrae en un directorio temporal junto al destino y comprueba `PRAGMA integrity_check` de cada base SQLite.
3. Si `data/` no esta vacio y no se indica `-Force`, se niega sin modificar nada.
4. Con `-Force`, antes de reemplazar guarda un respaldo de seguridad del estado actual en `backups\pre-restore\` (`-NoPreRestoreBackup` lo omite). Luego intercambia el directorio y elimina el estado anterior solo tras completar el intercambio.

La restauracion usa solo la biblioteca estandar de Python y no modifica `.env` ni archivos fuera de `data/`.

## 4. Verificacion y pruebas

`apps/backend/tests/test_backup_restore.py` cubre:

- Ida y vuelta con SQLite en modo WAL, archivos de proyecto y manifiesto verificado; `.env` no se incluye.
- Omision de sidecars SQLite (`-wal`, `-shm`, `-journal`).
- Negativa a restaurar sobre un destino no vacio sin `--force` y creacion del respaldo previo al forzar.
- Deteccion de contenido manipulado (checksum), archivos no declarados y rutas con `..`.
- Advertencia cuando la base configurada es PostgreSQL.
- Rechazo de un directorio de salida dentro de `data/`.
- Flujo de linea de comandos `backup` y `restore` con codigo de salida.

## 5. Limites

- El respaldo no cifra el ZIP: guardelo en un lugar protegido y no lo suba al repositorio.
- PostgreSQL y pgvector no se incluyen por ahora; use `pg_dump`/`pg_restore`.
- No hay respaldo automatico programado: los scripts se ejecutan manualmente (o desde el programador de tareas del sistema).
- No se restauran configuraciones de `.env`, Ollama ni el entorno Python.
