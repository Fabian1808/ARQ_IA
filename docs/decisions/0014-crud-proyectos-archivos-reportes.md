# ADR-0014: CRUD de proyectos, archivos y reportes

- **Estado:** Aceptado
- **Fecha:** 2026-12-17
- **Responsable:** Propietario del proyecto ARQ-AI
- **Referencias:** `docs/audit/2026-12-15-product-and-engineering-audit.md` (P2-4), `docs/audit/2026-12-16-robustness-pass.md`

## Contexto

La API y la interfaz permitian crear proyectos, cargar archivos, analizarlos y descargar reportes, pero no editar, archivar ni eliminar nada. El demo acumulaba datos sin forma de corregir metadatos, retirar un proyecto o limpiar archivos y reportes, y la auditoria P2-4 lo senala como brecha de uso diario. La eliminacion debia convivir con el historial de analisis, la auditoria, la retencion y los invariantes de no tocar originales.

## Decision

1. **Proyectos.** `PATCH /api/v1/projects/{project_id}` actualiza `name`, `description`, `disciplines` o `status` (`active`/`archived`) con cuerpo parcial no vacio, reescribe `manifests/project.json` y audita `project.updated`. `DELETE /api/v1/projects/{project_id}` elimina el proyecto y su directorio local, audita `project.deleted` con `project_id: null` para conservar el evento, y responde `409 conflict` si hay tareas activas (`pending`, `running`, `cancelling`).
2. **Archivos.** `DELETE /api/v1/files/{file_id}` borra el registro, sus versiones, `originals/`, `working/` y el manifiesto; audita `file.deleted` y responde `409 conflict` si hay tareas activas. El historial de tareas y los reportes se conservan, con `file_id` en `null` en el contrato y en el resultado persistido.
3. **Reportes.** `DELETE /api/v1/reports/{report_id}` borra el registro y sus exportaciones JSON/CSV/XLSX, limpia `report_id` y `report_formats` en el resultado de la tarea asociada y audita `report.deleted`.
4. **Interfaz.** `ProjectHeader.tsx` permite editar metadatos, archivar/reactivar y eliminar con confirmacion; `ProjectSidebar` marca los proyectos archivados; `FileWorkspace` y `ReportsView` eliminan archivos y reportes con confirmacion y refrescan la actividad. Las acciones destructivas usan `window.confirm` y estilos `button--danger`.
5. **Errores y validacion.** Cuerpos invalidos o vacios devuelven `422`; recursos inexistentes `404`; conflictos con tareas activas `409`; todas las mutaciones registran auditoria.

## Consecuencias

- **Positivas:** ciclo de vida completo sin tocar `data/` manualmente; el historial de analisis y la trazabilidad de auditoria se preservan; el archivado permite retirar proyectos sin perder evidencia.
- **Negativas y limites:** no hay papelera ni restauracion de proyectos eliminados (para respaldo usar `scripts/backup.ps1`); la eliminacion de archivos no borra reportes ni tareas; la UI usa confirmacion nativa del navegador; el CRUD no cambia el versionado de archivos (P2-5).
- **Compatibilidad:** solo agrega endpoints y controles; los contratos existentes no cambian salvo `file_id` que puede quedar `null` tras eliminar el archivo.
- **Pruebas:** `apps/backend/tests/test_crud.py` (edicion/archivo, eliminacion de proyecto con limpieza y auditoria, conflicto con tareas activas, eliminacion de archivo conservando historial, conflicto de archivo con tarea activa y eliminacion de reporte limpiando la tarea), contrato de tipos con `ProjectUpdate`, y pruebas Vitest de edicion/archivo y eliminaciones con confirmacion.

## Alternativas consideradas

- **Borrado logico universal:** complica todas las consultas y el almacenamiento; se prefieren estados explicitos (`archived`) y borrado fisico controlado con respaldo previo.
- **Eliminar en cascada reportes y tareas al borrar un archivo:** perderia trazabilidad de analisis ya ejecutados; se conserva el historial con `file_id: null`.
- **Borrado en segundo plano:** innecesario para el volumen local; la comprobacion de tareas activas evita conflictos.
