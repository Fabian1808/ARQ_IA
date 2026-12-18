# ADR-0015: Consulta de auditoria por proyecto

- **Estado:** Aceptado
- **Fecha:** 2026-12-17
- **Responsable:** Propietario del proyecto ARQ-AI
- **Referencias:** `docs/audit/2026-12-15-product-and-engineering-audit.md` (P2-12), `docs/audit/2026-12-16-robustness-pass.md`

## Contexto

`audit_events` registra altas, cargas, analisis, reportes y eliminaciones, pero no habia forma de consultarlos desde la API ni desde la interfaz. La auditoria P2-12 pide un endpoint de solo lectura por proyecto y el criterio de aceptacion de la fase incluye que la auditoria sea visible.

## Decision

1. **Endpoint de solo lectura.** `GET /api/v1/projects/{project_id}/audit` devuelve `AuditListResponse` (`items`, `total`, `limit`, `offset`) con eventos del proyecto ordenados del mas reciente al mas antiguo. Parametros `action` (filtro exacto), `entity_type` (filtro exacto), `limit` (1-100, por defecto 20) y `offset` (>= 0). Devuelve `404 not_found` si el proyecto no existe y `422` si la paginacion es invalida.
2. **Contrato tipado.** `app/schemas/audit.py` expone `AuditEventRead` (`id`, `project_id`, `actor`, `action`, `entity_type`, `entity_id`, `details`, `created_at` en UTC) y `AuditListResponse`; la prueba de contrato verifica que `AuditEvent` exista en `types.ts`.
3. **Interfaz.** Nueva pestana `Auditoria` (`AuditView.tsx`) que carga la primera pagina al abrirse, muestra accion, fecha, entidad, actor y resumen de detalles, permite actualizar y paginar con "Cargar mas eventos". Se integra en el `tablist` accesible y el E2E la incluye en la navegacion por teclado y el escaneo axe.
4. **Sin mutaciones.** La consulta no registra auditoria propia ni modifica datos; los eventos de proyectos eliminados conservan `project_id: null` y no aparecen en la consulta de un proyecto existente.

## Consecuencias

- **Positivas:** trazabilidad visible para el usuario; filtros utiles para depuracion y soporte; sin migracion ni cambio de datos.
- **Negativas y limites:** no hay busqueda de texto libre ni exportacion de auditoria; la UI no expone filtros (solo paginacion), aunque la API los soporta; los eventos de un proyecto eliminado solo quedan en la base de datos.
- **Compatibilidad:** solo agrega un endpoint y una pestana; no cambia contratos existentes.
- **Pruebas:** `apps/backend/tests/test_audit.py` (eventos del flujo completo, aislamiento entre proyectos, filtros, paginacion, 404 y 422), contrato de tipos y Vitest de la pestana con paginacion.
