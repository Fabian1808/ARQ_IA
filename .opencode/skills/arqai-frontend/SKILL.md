---
name: ARQ-AI Frontend
description: Convenciones, arquitectura y pruebas de la interfaz React 19 + TypeScript + Vite de ARQ-AI (apps/frontend).
---

# ARQ-AI: interfaz web

Usa esta skill cuando modifiques `apps/frontend/` (componentes, cliente API, tipos, estilos o pruebas).

## 1. Principios

- La UI **presenta** resultados; no calcula geometria ni decide cumplimiento normativo.
- No lee archivos locales ni llama a Ollama directamente. Todo pasa por `/api/v1`.
- No inventa unidades: usa `source.units`, `units_known` y `unitSymbol()`.
- Textos en espanol, claros y sin promesas de aprobacion o certificacion.
- Estado de negocio en el backend. El navegador solo guarda estado de sesion/UI.

## 2. Estructura

```text
apps/frontend/src/
  App.tsx          Orquesta proyectos, archivos, tareas, reportes y chat
  api.ts           Cliente tipado, API_BASE, ApiError, DOCS_URL
  types.ts         Contratos espejo de los esquemas Pydantic
  format.ts        Formato es-PE, unidades, hashes, bytes, plural
  styles.css       Tokens y layout responsive; sin framework externo
  components/
    ProjectSidebar.tsx   Proyectos y creacion
    FileWorkspace.tsx    Carga DXF, archivos e historial
    AnalysisView.tsx     Resumen, areas, advertencias, inventario, descargas
    ReportsView.tsx      Listado y descargas
    ChatPanel.tsx        Contexto, conversacion y metadatos
    AiStatusBadge.tsx    Estado de Ollama
    Notice.tsx           Avisos accesibles
  test/
    setup.ts       jest-dom + cleanup
    mockApi.ts     fetch falso por metodo + ruta
    fixtures.ts    Datos tipados de prueba
    App.test.tsx   Flujos de usuario
    format.test.ts Formateo
```

## 3. Reglas de implementacion

### API y tipos

- Toda llamada HTTP va en `api.ts`; los componentes no usan `fetch`.
- `types.ts` debe reflejar los esquemas Pydantic. Si cambias un contrato del backend, actualiza ambos y agrega una prueba.
- Los errores se normalizan con `ApiError` y se muestran con `describeApiError`; nunca se muestra un JSON crudo.
- En desarrollo `API_BASE` apunta a `http://127.0.0.1:8000/api/v1`; en build usa `/api/v1` (mismo origen).
- No agregues dependencias (router, estado global, UI kit) sin justificarlo en un ADR; el build debe seguir siendo pequeno y auditable.

### Componentes y estado

- `App.tsx` es el unico dueno del estado de negocio; los componentes reciben datos y callbacks.
- Evita `useEffect` en cascada: carga por proyecto en un efecto, seleccion explicita del usuario.
- Manten los estados de carga, vacio y error visibles; el usuario debe saber que esta pasando.
- El chat envia `task_id` o `report_id` segun el selector, permite desactivar el contexto y muestra cuantos caracteres se enviaron.
- No renderices HTML del modelo: texto plano (`white-space: pre-wrap`).

### Accesibilidad y estilo

- Etiquetas asociadas (`label` + `id`), `aria-label` en controles sin texto visible.
- Tabs con `role="tablist"`/`tab` y `aria-selected`; avisos con `role="alert"` o `status`.
- No comuniques estado solo con color; agrega texto o icono.
- Usa las variables de `styles.css` (`--navy`, `--accent`, `--ok`, `--warning`, `--danger`) y clases existentes antes de crear nuevas.
- Diseno responsive: sidebar en escritorio, columna unica por debajo de 820 px.

## 4. Como agregar una funcionalidad

1. **Contrato:** agrega el tipo en `types.ts` y el metodo en `api.ts`.
2. **Estado:** incorpora la carga en `App.tsx` (efecto por proyecto) y pasa props.
3. **UI:** crea o extiende un componente en `components/`; reutiliza `Notice`, `pill` y `stat`.
4. **Prueba:** agrega un handler en `installFetchMock` y un caso en `App.test.tsx`.
   - Verifica texto visible y llamadas (`calls`) antes que clases CSS.
   - Para inputs de archivo usa `fireEvent.change(input, { target: { files: [file] } })`.
   - Para chat verifica `task_id`/`report_id`, `include_analysis_context` y metadatos de respuesta.
5. **Docs:** actualiza `docs/development/FRONTEND.md`, `docs/api/API.md` si cambia el contrato y `CHANGELOG.md`.

## 5. Pruebas y build

```powershell
cd apps\frontend
npm run typecheck
npm test
npm run build   # tsc + vite build en dist/
```

- Vitest + jsdom + Testing Library; no MSW.
- Evita snapshots: son fragiles y no explican el comportamiento.
- Cada prueba debe ser determinista: sin red, sin reloj real y sin depender del orden de otra prueba.
- `dist/` esta ignorado por Git; FastAPI lo sirve en `/app/` cuando existe.

## 6. Checklist de entrega

- [ ] Typecheck estricto sin `any` nuevos.
- [ ] Pruebas de UI actualizadas (camino feliz + error).
- [ ] Estados de carga, vacio y error revisados.
- [ ] Textos en espanol y unidades correctas.
- [ ] Sin llamadas directas a Ollama ni al sistema de archivos.
- [ ] Build de produccion probado en `/app/` si cambia el enrutamiento o los assets.
- [ ] Docs y changelog actualizados.
