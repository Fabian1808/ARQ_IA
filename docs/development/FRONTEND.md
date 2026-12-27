# ARQ-AI - Interfaz web (Dia 10 + refuerzo 2026-12-16 + analisis asincrono 2026-12-17 + filtros y facilidad de uso 2026-12-19)

**Version:** 0.7 · **Fecha:** 2026-12-19\
**Stack:** React 19 + TypeScript 5.9 + Vite 8\
**Pruebas:** Vitest 5 + jsdom + Testing Library (32 pruebas) y Playwright E2E (1 flujo)\
**Calidad:** ESLint 10 + Prettier 3 y presupuesto de bundle en el build\
**Accesibilidad:** `@axe-core/playwright` (WCAG 2.1 A/AA) en el flujo E2E

## 1. Proposito

La interfaz web del prototipo permite ejecutar el flujo CAD basico sin usar `curl` ni Swagger: crear proyectos, cargar DXF, analizar geometria, revisar advertencias e inventario, descargar reportes y consultar al asistente local. No edita archivos, no aprueba cumplimiento normativo y no sustituye la revision profesional.

## 2. Estructura

```text
apps/frontend/
  index.html
  package.json
  vite.config.ts        Configuracion de Vite/Vitest y base /app/ en build
  tsconfig.json
  eslint.config.js      ESLint flat (JS/TS, React Hooks y React Refresh)
  .prettierrc.json      Reglas de formato Prettier
  .prettierignore       Excluye dist, reportes de Playwright y lockfile
  scripts/
    check-bundle.mjs    Presupuesto gzip del bundle (JS <= 150 kB, CSS <= 30 kB)
  src/
    main.tsx            Punto de entrada
    App.tsx             Estado y orquestacion de la aplicacion
    api.ts              Cliente HTTP tipado y errores
    types.ts            Contratos de la API v1
    format.ts           Formato es-PE, unidades, hashes y estados
    warningHelp.ts      Glosario de codigos de advertencia del motor geometrico
    styles.css          Diseno responsive sin framework externo
    components/
      ProjectSidebar.tsx
      ProjectHeader.tsx  Edicion, archivado y eliminacion del proyecto
      FileWorkspace.tsx
      AnalysisView.tsx
      GeometryViewer.tsx Visor SVG 2D de solo lectura (capas y handles)
      ReportsView.tsx
      AuditView.tsx      Consulta paginada de eventos de auditoria
      ChatPanel.tsx
      AiStatusBadge.tsx
      Notice.tsx
      ErrorBoundary.tsx  Captura errores de render y copia diagnostico
    test/
      setup.ts          jest-dom + limpieza
      mockApi.ts        fetch falso por metodo y ruta
      fixtures.ts       Proyecto, archivo, analisis, reporte y chat
      App.test.tsx
      GeometryViewer.test.tsx
      ErrorBoundary.test.tsx
      format.test.ts
  e2e/
    start-server.mjs    Arranca el servidor E2E aislado (SQLite y storage temporales)
    flow.spec.ts        Flujo de aceptacion en navegador real (Playwright)
  playwright.config.ts  Configuracion de Playwright y webServer
```

## 3. Comandos

```powershell
cd apps/frontend
npm install
npm run dev        # http://127.0.0.1:5173/
npm run lint       # ESLint (flat config, TS, React Hooks/Refresh)
npm run format     # Prettier --write
npm run format:check  # verifica formato sin modificar
npm run typecheck  # tsc --noEmit
npm test           # Vitest, 32 pruebas
npm run build      # typecheck + build en dist/ + presupuesto de bundle
npm run bundle:check  # valida dist/assets contra el presupuesto gzip
npm run preview    # vista previa del build
npm run test:e2e   # build + Playwright (requiere Chrome o Chromium)
```

### Calidad y presupuesto de bundle

- **ESLint 10 (flat config):** `eslint.config.js` aplica `@eslint/js`, `typescript-eslint`, `eslint-plugin-react-hooks` (incluida la regla `set-state-in-effect`, con una excepcion documentada en el reinicio de proyecto de `App.tsx`) y `eslint-plugin-react-refresh`. `npm run lint` no admite errores.
- **Prettier 3:** `.prettierrc.json` fija `printWidth: 100`, punto y coma, comillas dobles y coma final. `npm run format:check` se ejecuta en CI y en `scripts/check.ps1`.
- **Presupuesto de bundle:** `scripts/check-bundle.mjs` se ejecuta al final de `npm run build`; falla si el total gzip de `dist/assets` supera **150 kB en JavaScript** o **30 kB en CSS**. El build actual ronda 88 kB JS y 4,4 kB CSS gzip, dejando margen para crecer sin descuidar el peso.

### Pruebas E2E

`npm run test:e2e` compila la interfaz y ejecuta `apps/frontend/e2e/flow.spec.ts` contra un backend aislado (`scripts/e2e_server.py`) que usa SQLite y almacenamiento temporales, aplica migraciones Alembic y deshabilita la IA. El flujo crea un proyecto, carga `fx01_rect_closed_m.dxf`, espera el analisis asincrono, comprueba 20 m² / 18 m sin advertencias, descarga el XLSX, carga una nueva version (FX-03) y comprueba la comparacion de hashes, recarga y recupera la actividad y el resultado. Tambien valida el visor geometrico 2D (SVG con contornos visibles y alternancia de capas). Ademas ejecuta axe (WCAG 2.1 A/AA) en inicio, workspace con analisis, workspace con versiones, Reportes, Auditoria, Asistente, reportes filtrados sin resultados y auditoria con filtros (8 escaneos), y valida la navegacion por teclado del `tablist` con flechas, Home y End. Tambien ejercita la busqueda de proyectos, la busqueda de archivos, los filtros de analisis, reportes y auditoria contra el backend real y el boton "Limpiar filtros"; abre la ayuda en contexto del resultado y verifica la presencia del boton de diagnostico en la cabecera.

- En local se puede usar el Chrome instalado con `$env:ARQAI_E2E_CHANNEL="chrome"`; si no, Playwright usa su Chromium (`npx playwright install chromium`).
- El puerto por defecto es `8010` (`ARQAI_E2E_PORT` lo cambia) y Python se busca en `.venv` o en `ARQAI_PYTHON`.
- `.\scripts\check.ps1 -WithE2E` incluye la suite E2E; el job `e2e` de CI instala Chromium y la ejecuta.

## 4. Modos de ejecucion

### Desarrollo

1. Backend: `uvicorn app.main:app --app-dir apps/backend --host 127.0.0.1 --port 8000 --reload`.
2. Frontend: `npm run dev`.
3. Ollama (para el asistente): `ollama serve`.

Vite sirve en `127.0.0.1:5173` y el cliente usa `http://127.0.0.1:8000/api/v1`. El backend ya permite CORS para ese origen. Se puede cambiar la URL con `VITE_API_BASE_URL`.

### Produccion local integrada

```powershell
cd apps/frontend
npm run build
cd ../..
uvicorn app.main:app --app-dir apps/backend --host 127.0.0.1 --port 8000
```

FastAPI monta `apps/frontend/dist` en `/app/` y redirige `/` a `/app/`. El build usa `base: "/app/"` y la API relativa `/api/v1`, por lo que funciona en cualquier puerto y no depende de CORS. Si `dist/` no existe, el backend solo expone la API.

## 5. Flujos cubiertos

1. **Proyecto:** listado, creacion con nombre/descripcion/disciplinas, boton "Crear proyecto de ejemplo (FX-01)" en el estado vacio (`POST /projects/demo`) y seleccion. `ProjectHeader` permite editar metadatos, archivar/reactivar y eliminar con confirmacion; el sidebar marca los proyectos archivados. Al cambiar de proyecto se cargan archivos, tareas y reportes.
2. **Carga DXF y versiones:** validacion de extension en cliente y servidor; se muestra tamano, version y SHA-256. La tarjeta de carga acepta el selector o arrastrar y soltar un `.dxf` (con aviso textual mientras se arrastra). Tras cargar, se ejecuta el analisis automaticamente. Al seleccionar un archivo se consulta `GET /files/{id}/versions` y se muestra el historial (version actual/anterior, tamano, fecha, SHA-256, autor y comparacion con la version previa). "Cargar nueva version" sube otro `.dxf` con `POST /files/{id}/versions`, refresca archivos, tareas y versiones y no lanza el analisis automaticamente. Cada version conserva su original y su copia de trabajo.
3. **Analisis:** tras cargar el DXF se envia `POST /files/{id}/analyze` (respuesta `202` con tarea `pending`); la interfaz consulta `GET /tasks/{id}` cada 400 ms hasta un estado terminal, muestra la etapa (`progress`) con barra de progreso y permite cancelar con `POST /tasks/{id}/cancel`. Si el analisis termina, muestra resumen (polilineas, validas, abiertas, invalidas, advertencias, entidades, capas, textos), fuente, unidades `$INSUNITS`, version DXF, tolerancia, tabla de areas/perimetros en unidades del dibujo y en m²/m cuando se conocen, advertencias e inventario. El inventario de capas incluye las capas usadas por entidades aunque falten en la tabla `LAYER` del DXF; se marcan como "capa implicita" para distinguirlas de las definidas. Los estados `failed` y `cancelled` se muestran con aviso y sin resultados. Para analisis completados se muestra el visor geometrico 2D de solo lectura (`GET /tasks/{id}/geometry`) con contornos SVG por capa, casillas para ocultar capas, handles opcionales, aviso de truncado y reintento ante error. La seccion desplegable "Como leer este resultado" resume el alcance del area geometrica, las unidades `$INSUNITS`, la tolerancia y un glosario de los codigos de advertencia presentes (`warningHelp.ts`).
4. **Reportes y eliminacion:** descarga directa JSON/CSV/XLSX desde el resultado y listado paginado del proyecto; archivos y reportes se eliminan con confirmacion y refresco de la actividad (el historial de analisis se conserva al eliminar un archivo).
5. **Auditoria:** pestana con los eventos del proyecto (`GET /projects/{id}/audit`), paginacion incremental ("Cargar mas eventos"), actualizacion manual y resumen de detalles; es de solo lectura.
6. **Asistente:** contexto automatico (ultimo analisis), tarea o reporte; opcion de desactivar el contexto; conversacion con `conversation_id`; restauracion del historial por proyecto desde el backend y boton "Nueva conversacion"; respuesta con proveedor, modelo, duracion, tokens y detalle del contexto enviado. Si Ollama no esta disponible o el semaforo de concurrencia devuelve `ai_busy`, se muestra un aviso accionable y el error 503 del backend; cuando falta el servicio o el modelo, la guia indica los comandos exactos (`ollama serve`, `ollama pull <modelo>`), permite copiarlos, enlaza la descarga de Ollama y ofrece reintentar.
7. **Resiliencia y diagnostico:** `ErrorBoundary` envuelve la aplicacion; ante un error de render muestra un mensaje, permite recargar y copiar un diagnostico (fecha, URL, navegador, error y pila) sin dejar la pantalla en blanco. La cabecera ofrece "Copiar diagnostico" con fecha, vista, proyecto, archivo, tarea, resumen del analisis y estado de IA, sin contenido del DXF ni tokens; confirma con "Diagnostico copiado" o avisa si el portapapeles falla.
8. **Busqueda y filtros:** el sidebar filtra proyectos por texto (debounce de 250 ms) y estado (`active`/`archived`), con contador filtrado y "Limpiar filtros". El workspace filtra archivos por nombre en cliente y el historial de analisis por estado (`active`, `completed`, `completed_with_warnings`, `failed`, `cancelled`) y rango de fechas. Reportes filtra por titulo y fechas; Auditoria por accion y fechas. Los listados paginados consultan al backend con `q`, `status`, `created_from` y `created_to`, conservan los filtros al cargar mas paginas y distinguen "sin datos" de "sin coincidencias". Al cambiar de proyecto se reinician los filtros de actividad y se descartan respuestas obsoletas (ver ADR-0018).

## 6. Privacidad y limites

- El frontend **no envia el archivo DXF al modelo**; el backend construye un resumen acotado. La interfaz muestra cuantos caracteres se enviaron y si hubo truncamiento.
- El contexto de analisis puede desactivarse; en ese caso solo se comparte nombre/descripcion del proyecto y la pregunta.
- No hay autenticacion en la interfaz: es una aplicacion local de un solo usuario. El backend bloquea clientes no loopback salvo `ALLOW_REMOTE=true`; si expone la API en red, use `API_TOKEN` en los clientes (la UI integrada esta pensada para uso local).
- No hay edicion de geometria; el visor 2D es de solo lectura y de ajuste automatico (sin zoom/pan ni seleccion de contorno).
- El `conversation_id` activo se guarda en `localStorage` por proyecto y el historial se recarga desde `GET /projects/{id}/chat/history`; "Nueva conversacion" limpia el hilo en pantalla.
- Las respuestas del modelo se muestran como texto plano (el prompt prohibe Markdown y tablas) y no se ejecutan.

## 7. Pruebas

```powershell
npm run lint
npm run format:check
npm test
npm run typecheck
npm run build
```

Cobertura funcional:

- Carga inicial de proyectos, actividad y estado de IA.
- Creacion de proyecto y seleccion posterior.
- Edicion y archivado del proyecto, y eliminacion de proyecto, archivo y reporte con confirmacion.
- Auditoria del proyecto: carga de eventos, resumen de detalles y paginacion con "Cargar mas eventos".
- Busqueda y filtros: proyectos por texto/estado con contador y limpieza; archivos por nombre con estado vacio especifico; analisis, reportes y auditoria envian `q`, `status` repetible, fechas y `action` al backend, muestran el mensaje de sin coincidencias y limpian filtros.
- Carga de un DXF simulado, analisis automatico, visualizacion de 20 m²/18 m, advertencia, glosario "Como leer este resultado" y enlace XLSX; pestana de reportes con enlace CSV.
- Carga por arrastrar y soltar: `dragEnter` muestra el aviso textual, un archivo no `.dxf` se rechaza sin subir y un `.dxf` valido dispara la carga y el analisis.
- Historial de versiones del archivo seleccionado y carga de una nueva version con refresco del listado de archivos y del historial.
- Analisis asincrono: la UI recibe `202` `pending`, consulta `GET /tasks/{id}` hasta `completed` y muestra la etapa; tambien cubre cancelacion con `POST /tasks/{id}/cancel` y aviso "Analisis cancelado".
- Chat con contexto de tarea (`task_id`), historial local y metadatos del contexto.
- Error 503 del asistente con mensaje que indica `ollama serve`.
- Guia de Ollama no listo: comandos `ollama serve` y `ollama pull <modelo>`, enlace de descarga y copia de ambos comandos al portapapeles.
- Diagnostico copiable desde la cabecera con proyecto, tarea y estado de IA.
- Restauracion del historial del asistente desde el backend y reinicio con "Nueva conversacion".
- Navegacion de pestanas con teclado (flechas/Home/End) y atributos ARIA.
- Paginacion incremental: historial y reportes muestran "Cargar mas (X de Y)" y solicitan `offset` siguiente sin duplicar entradas.
- `ErrorBoundary`: mensaje de respaldo y copia de diagnostico al portapapeles.
- Formato de numeros, areas, longitudes, bytes, unidades y hashes.
- Visor geometrico: `GeometryViewer.test.tsx` cubre contornos, capas, handles, truncado, error con reintento y estado sin polilineas; `App.test.tsx` verifica la carga de la vista previa tras analizar.
- Contrato de tipos: `apps/backend/tests/test_frontend_contract.py` verifica en `pytest` que los campos de los esquemas Pydantic usados por la UI existan en `src/types.ts` y que OpenAPI exponga `202` en analisis, `POST /tasks/{task_id}/cancel`, `progress` y `GET /tasks/{task_id}/geometry`.
- Calidad estatica: `npm run lint` (ESLint) y `npm run format:check` (Prettier) en verde; `npm run build` verifica el presupuesto gzip del bundle.

La validacion manual con backend real y Ollama se registro en `docs/development/ENVIRONMENT.md`. El flujo de aceptacion en navegador real se automatiza con Playwright (`e2e/flow.spec.ts`, ver ADR-0008).

## 7.1 Actividad paginada

La API de proyectos devuelve tareas y reportes con `limit`/`offset`. La interfaz carga las primeras 20 entradas de cada listado al seleccionar un proyecto; si `total` es mayor que lo mostrado, aparece un boton "Cargar mas" que pide la pagina siguiente (`offset = elementos cargados`), agrega solo entradas nuevas y actualiza el contador. El encabezado del proyecto y la pestana de reportes usan el total real devuelto por el backend, no el numero de filas visibles. "Actualizar" en reportes y un analisis nuevo recargan la primera pagina.

## 8. Accesibilidad y usabilidad

- Etiquetas asociadas en formularios, `aria-label` en cargas y chat, `role="tablist"`/`tab` con `aria-selected`, `aria-controls` y navegacion por flechas/Home/End; avisos con `role="alert"` o `status`.
- Navegacion por teclado en formularios y botones; mensajes de error textuales ademas del color.
- Foco visible global con `:focus-visible` (anillo `--accent` y variante clara sobre la cabecera oscura).
- Auditoria automatizada de accesibilidad con `@axe-core/playwright` dentro del flujo E2E: escanea inicio, workspace con analisis, workspace con versiones, pestanas Reportes, Auditoria y Asistente, y estados filtrados de Reportes y Auditoria con las etiquetas WCAG 2.1 A/AA y exige cero violaciones. El primer escaneo detecto y corrigio contraste insuficiente del texto de advertencia (`--warning` paso de `#9a6a09` a `#7f5600`). Los controles de filtro usan `label` asociado, `aria-label`, `role="search"` en los grupos y texto visible; los mensajes de vacio no dependen solo del color.
- El mismo E2E comprueba la navegacion del `tablist` con flechas, Home y End, y que el foco acompana a la pestana activa.
- Diseno responsive: panel lateral en escritorio y columna unica en pantallas menores.
- Textos en espanol y montos/unidades con formato local.
- Fallback de error (`ErrorBoundary`) con recarga y diagnostico copiable, y diagnostico de soporte en la cabecera.
- La ayuda en contexto usa `<details>`/`<summary>` nativos y el estado de arrastre se anuncia con `role="status"`; el glosario y los comandos de Ollama se leen como texto plano.
