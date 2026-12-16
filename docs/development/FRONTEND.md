# ARQ-AI - Interfaz web (Dia 10)

**Version:** 0.1 · **Fecha:** 2026-12-15\
**Stack:** React 19 + TypeScript 5.9 + Vite 8\
**Pruebas:** Vitest 5 + jsdom + Testing Library

## 1. Proposito

La interfaz web del prototipo permite ejecutar el flujo CAD basico sin usar `curl` ni Swagger: crear proyectos, cargar DXF, analizar geometria, revisar advertencias e inventario, descargar reportes y consultar al asistente local. No edita archivos, no aprueba cumplimiento normativo y no sustituye la revision profesional.

## 2. Estructura

```text
apps/frontend/
  index.html
  package.json
  vite.config.ts        Configuracion de Vite/Vitest y base /app/ en build
  tsconfig.json
  src/
    main.tsx            Punto de entrada
    App.tsx             Estado y orquestacion de la aplicacion
    api.ts              Cliente HTTP tipado y errores
    types.ts            Contratos de la API v1
    format.ts           Formato es-PE, unidades, hashes y estados
    styles.css          Diseno responsive sin framework externo
    components/
      ProjectSidebar.tsx
      FileWorkspace.tsx
      AnalysisView.tsx
      ReportsView.tsx
      ChatPanel.tsx
      AiStatusBadge.tsx
      Notice.tsx
    test/
      setup.ts          jest-dom + limpieza
      mockApi.ts        fetch falso por metodo y ruta
      fixtures.ts       Proyecto, archivo, analisis, reporte y chat
      App.test.tsx
      format.test.ts
```

## 3. Comandos

```powershell
cd apps/frontend
npm install
npm run dev        # http://127.0.0.1:5173/
npm run typecheck  # tsc --noEmit
npm test           # Vitest, 10 pruebas
npm run build      # typecheck + build en dist/
npm run preview    # vista previa del build
```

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

1. **Proyecto:** listado, creacion con nombre/descripcion/disciplinas y seleccion. Al cambiar de proyecto se cargan archivos, tareas y reportes.
2. **Carga DXF:** validacion de extension en cliente y servidor; se muestra tamano, version y SHA-256. Tras cargar, se ejecuta el analisis automaticamente.
3. **Analisis:** resumen (polilineas, validas, abiertas, invalidas, advertencias, entidades, capas, textos), fuente, unidades `$INSUNITS`, version DXF, tolerancia, tabla de areas/perimetros en unidades del dibujo y en m²/m cuando se conocen, advertencias e inventario. El inventario de capas incluye las capas usadas por entidades aunque falten en la tabla `LAYER` del DXF; se marcan como "capa implicita" para distinguirlas de las definidas.
4. **Reportes:** descarga directa JSON/CSV/XLSX desde el resultado y listado paginado del proyecto.
5. **Asistente:** contexto automatico (ultimo analisis), tarea o reporte; opcion de desactivar el contexto; conversacion con `conversation_id`; respuesta con proveedor, modelo, duracion, tokens y detalle del contexto enviado. Si Ollama no esta disponible, se muestra un aviso accionable y el error 503 del backend.

## 6. Privacidad y limites

- El frontend **no envia el archivo DXF al modelo**; el backend construye un resumen acotado. La interfaz muestra cuantos caracteres se enviaron y si hubo truncamiento.
- El contexto de analisis puede desactivarse; en ese caso solo se comparte nombre/descripcion del proyecto y la pregunta.
- No hay autenticacion: es una aplicacion local de un solo usuario. No debe exponerse a una red no confiable.
- No hay visor grafico de geometria ni edicion; el alcance del Dia 10 es verificar datos y reportes.
- Las conversaciones se guardan en el backend, pero la interfaz inicia un hilo nuevo al recargar. El endpoint de historial ya existe para una fase posterior.
- Las respuestas del modelo se muestran como texto plano (el prompt prohibe Markdown y tablas) y no se ejecutan.

## 7. Pruebas

```powershell
npm test
npm run typecheck
```

Cobertura funcional:

- Carga inicial de proyectos, actividad y estado de IA.
- Creacion de proyecto y seleccion posterior.
- Carga de un DXF simulado, analisis automatico, visualizacion de 20 m²/18 m, advertencia y enlace XLSX; pestana de reportes con enlace CSV.
- Chat con contexto de tarea (`task_id`), historial local y metadatos del contexto.
- Error 503 del asistente con mensaje que indica `ollama serve`.
- Formato de numeros, areas, longitudes, bytes, unidades y hashes.

La validacion manual con backend real y Ollama se registro en `docs/development/ENVIRONMENT.md`.

## 8. Accesibilidad y usabilidad

- Etiquetas asociadas en formularios, `aria-label` en cargas y chat, `role="tablist"`/`tab` con `aria-selected`, avisos con `role="alert"` o `status`.
- Navegacion por teclado en formularios y botones; mensajes de error textuales ademas del color.
- Diseno responsive: panel lateral en escritorio y columna unica en pantallas menores.
- Textos en espanol y montos/unidades con formato local.
