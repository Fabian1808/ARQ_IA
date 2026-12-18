# ADR-0013: Visor geometrico 2D de solo lectura

- **Estado:** Aceptado
- **Fecha:** 2026-12-17
- **Responsable:** Propietario del proyecto ARQ-AI
- **Referencias:** `docs/audit/2026-12-15-product-and-engineering-audit.md` (P2-6), `docs/audit/2026-12-16-robustness-pass.md`

## Contexto

El resultado del analisis se presenta como tabla de polilineas, advertencias e inventario. El arquitecto no puede verificar visualmente la forma de los contornos ni distinguir capas y handles sin abrir el DXF en otra herramienta. La auditoria P2-6 recomienda un visor 2D de solo lectura con capas y handles, manteniendo la regla de que la geometria la calcula el codigo determinista y los originales no se modifican.

## Decision

1. **Endpoint de solo lectura.** `GET /api/v1/tasks/{task_id}/geometry` devuelve `GeometryPreview`: metadatos de la tarea, archivo, hash, unidades (`$INSUNITS`), etiqueta, tolerancia, limites (`bounds`), capas, advertencias y contornos linealizados. Responde `404` si la tarea o la copia de trabajo no existen y `409` si el analisis no esta completado.
2. **Recalculo determinista desde la copia de trabajo.** `app/services/geometry_preview.py` lee la copia de trabajo en modo read-only, linealiza cada polilinea con `linearize_polyline` (arcos con bulge incluidos) y cruza los resultados con el `task.result` ya calculado. No se guardan vertices en la base de datos ni en los reportes.
3. **Limites de respuesta.** Hasta 200 contornos y 2000 puntos por contorno; si se excede el limite, la respuesta marca `truncated`/`contours_truncated` y la interfaz lo advierte. El analisis y los reportes conservan la geometria completa.
4. **Visor SVG en la interfaz.** `GeometryViewer.tsx` dibuja los contornos con colores por capa, relleno suave para contornos cerrados validos, linea discontinua para abiertos o invalidos, handles opcionales y casillas para ocultar capas. Muestra el error con opcion de reintentar y un aviso cuando la vista previa se trunca.
5. **Integracion en el resultado.** `AnalysisView` muestra el visor solo para analisis completados (no en `failed`/`cancelled`) y reutiliza el contrato tipado `GeometryPreview` en `types.ts` y `api.ts`, cubierto por la prueba de contrato con el backend.

## Consecuencias

- **Positivas:** verificacion visual inmediata de contornos, capas y handles; el backend sigue siendo la unica fuente de verdad geometrica; el contrato es tipado y testeado; el visor es accesible (SVG con `role="img"` y etiqueta, controles con `label`, escaneado por axe en E2E).
- **Negativas y limites:** es un visor de ajuste automatico, sin zoom, pan ni seleccion de contorno; la respuesta se acota a 200 contornos/2000 puntos por contorno; no dibuja textos, bloques, cotas ni huecos; cada carga recalcula la linealizacion desde la copia de trabajo.
- **Compatibilidad:** no cambia el contrato del analisis ni los reportes; agrega un endpoint nuevo y una dependencia de UI sin librerias externas.
- **Pruebas:** `apps/backend/tests/test_geometry_preview.py` (contornos, capas, limites, truncado, errores y copia de trabajo intacta), `apps/frontend/src/test/GeometryViewer.test.tsx` (capas, handles, truncado, error con reintento y sin polilineas), contrato de tipos y E2E con axe.

## Alternativas consideradas

- **Canvas con WebGL:** mas complejo y pesado para el presupuesto de bundle; SVG es suficiente para cientos de contornos y accesible.
- **Persistir vertices en el reporte:** duplicaria datos y aumentaria el tamano de la base y de los reportes; recalcular desde la copia de trabajo mantiene la evidencia original.
- **Enviar el DXF al navegador para parsearlo:** rompe la regla de que la geometria la calcula el codigo del backend y expone el archivo completo.
