# ADR-0017: Versionado de archivos con historial y comparacion de hashes

- **Estado:** Aceptado
- **Fecha:** 2026-12-19
- **Responsable:** Propietario del proyecto ARQ-AI
- **Referencias:** `docs/audit/2026-12-15-product-and-engineering-audit.md` (P2-5), `docs/api/API.md`

## Contexto

El modelo ya tenia `files.current_version` y la tabla `file_versions`, pero no existia un flujo para reemplazar un plano por una revision nueva. Subir otro DXF creaba un archivo distinto, sin relacion con el anterior ni comparacion de hashes. En arquitectura interesa conservar cada revision como evidencia, no sobrescribir el original y poder atribuir cada analisis a la version exacta que lo produjo.

## Decision

1. **Rutas por version.** La version 1 conserva las rutas historicas `originals/<file_id><ext>` y `working/<file_id><ext>`. Las versiones 2 o superiores usan `originals/<file_id>.v<n><ext>` y `working/<file_id>.v<n><ext>`. Nunca se sobrescribe una copia anterior.
2. **Nueva version sin cambiar el archivo.** `POST /api/v1/files/{file_id}/versions` recibe un DXF multipart (mismo campo `file`), valida extension, tamano y contenido como en la carga inicial, y agrega una fila en `file_versions`. Actualiza `files.filename`, `size_bytes`, `sha256`, `current_version` y `status="ready"`; el `id` del archivo se mantiene. El manifiesto `manifests/<file_id>.json` describe la version actual e incluye `previous_sha256` y `version_created_at`.
3. **Integridad y conflictos.** Se responde `409 conflict` si el contenido tiene el mismo SHA-256 que la version actual o si existen tareas activas (`pending`, `running`, `cancelling`); `415` si la extension no es `.dxf`; `422` si el contenido no es un DXF valido o la extension no coincide con la del archivo; `404` si el archivo no existe. Los temporales y copias parciales se limpian ante cualquier fallo.
4. **Historial y comparacion.** `GET /api/v1/files/{file_id}/versions` devuelve las versiones de la mas reciente a la mas antigua con `is_current`, `previous_sha256` y `hash_changed` calculados respecto a la version inmediatamente anterior (`null` para la inicial), mas `total` y `current_version`.
5. **Trazabilidad del analisis.** `POST /files/{file_id}/analyze` guarda en `task.input_data` el `file_version` y `file_sha256` de la version vigente al encolar y resuelve la copia de trabajo con `resolve_working_path`. Asi un analisis nuevo usa la version actual y la vista previa de un analisis antiguo sigue leyendo la version que analizo. Los registros previos sin fila en `file_versions` caen a las rutas historicas.
6. **Auditoria y limpieza.** Cada nueva version registra `file.version_created` con `previous_version`, `version`, `previous_sha256`, `sha256`, `size_bytes` y `hash_changed: true`. `DELETE /files/{file_id}` elimina todas las copias de todas las versiones y el manifiesto.
7. **Interfaz.** `FileWorkspace` muestra el historial de versiones del archivo seleccionado (version actual/anterior, tamano, fecha, SHA-256, autor y comparacion con la anterior) y permite cargar una revision con `.dxf`; al terminar refresca archivos, tareas y versiones. Cargar una revision no lanza el analisis automaticamente.

## Consecuencias

- **Positivas:** los originales y copias de trabajo de revisiones anteriores se conservan; cada analisis y su vista previa quedan ligados a la version exacta; el usuario compara hashes sin abrir archivos; la API y la UI exponen el mismo contrato cubierto por la prueba de tipos.
- **Negativas y limites:** no hay restauracion ni promocion de una version anterior a "actual" (solo carga de una nueva); el almacenamiento crece con cada revision y la limpieza no borra versiones antiguas porque son evidencia; la comparacion es de hash de contenido, no geometrica (no hay diff de contornos entre versiones).
- **Compatibilidad:** no requiere migracion; `file_versions` ya existia desde la Fase 1. Los archivos locales cargados antes de este cambio sin filas de version siguen funcionando con las rutas historicas.
