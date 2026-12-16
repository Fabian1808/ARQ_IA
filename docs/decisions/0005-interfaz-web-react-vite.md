# ADR-0005: interfaz web local con React, TypeScript y Vite

- **Estado:** Aceptado
- **Fecha:** 2026-12-15
- **Responsable:** Propietario del proyecto ARQ-AI

## Contexto

El Dia 10 exige una interfaz web inicial para consultar proyectos, cargar DXF, mostrar inventario y areas, generar reportes y ejecutar pruebas de aceptacion. El Master Plan propone React + TypeScript + Vite y un despliegue local. La aplicacion debe seguir siendo facil de auditar, sin dependencias de UI innecesarias ni servicios externos.

## Problema

Una interfaz acoplada a un backend fijo en `127.0.0.1:8000` falla cuando el puerto cambia o cuando FastAPI sirve el build. Un framework de componentes pesado agrega superficie de dependencias sin aportar al prototipo. Probar la UI contra un backend real haria las pruebas lentas y no deterministas.

## Decision

1. **Stack:** React 19, TypeScript estricto y Vite 8. Sin router ni biblioteca de componentes: una sola pagina con pestanas y estado local. Los estilos son CSS propio y responsive.
2. **Cliente HTTP:** un unico modulo `api.ts` tipado con los contratos v1, manejo uniforme de errores (`ApiError`) y `AbortSignal` con timeout. En desarrollo usa `http://127.0.0.1:8000/api/v1`; en build usa `/api/v1`.
3. **Despliegue integrado:** `npm run build` genera `apps/frontend/dist` con `base: "/app/"`. FastAPI lo monta en `/app/` y redirige `/`; al compartir origen no se requiere CORS en produccion.
4. **Estado:** hooks de React en `App.tsx`; los componentes reciben datos y callbacks. No se persiste estado en el navegador: la fuente de verdad son `projects`, `files`, `tasks`, `reports` y `chat_messages` del backend.
5. **Recuperacion:** se agregan `GET /projects/{id}/tasks` y `GET /projects/{id}/reports` para reconstruir la actividad tras recargar, sin duplicar datos en el cliente.
6. **Chat:** el panel envia `task_id` o `report_id` segun el selector, permite desactivar el contexto y muestra los metadatos devueltos por el backend. No accede a Ollama directamente ni conoce el DXF.
7. **Pruebas:** Vitest + jsdom + Testing Library con un `fetch` falso por metodo/ruta. Se prueban flujos de UI y formateo; la integracion real con Ollama queda como validacion manual/opt-in. Se evita MSW para mantener el arbol de dependencias pequeno.
8. **Accesibilidad:** formularios etiquetados, roles de tablist/tab, avisos `alert/status`, foco visible y textos alternativos.

## Consecuencias

- Positivas: build pequeno (~252 kB JS, ~78 kB gzip), sin telemetria ni CDN, mismo origen en produccion, pruebas rapidas y deterministas, facilidad para cambiar la URL de API.
- Negativas: sin router no hay enlaces profundos a un proyecto; sin biblioteca de componentes hay mas CSS propio; el estado no se restaura al recargar (solo la actividad del proyecto); no hay visor grafico de DXF en esta fase.
- Requisito: mantener los contratos TypeScript sincronizados con Pydantic y ampliar pruebas de aceptacion cuando se agregue autenticacion, multiples usuarios o edicion de archivos.
