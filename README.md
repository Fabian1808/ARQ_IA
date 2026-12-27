# ARQ-AI

Asistente tecnico y educativo de Arquitectura que conecta herramientas de inteligencia artificial con flujos de trabajo CAD, BIM y modelado 3D (AutoCAD/DXF, Revit, SketchUp), con enfasis en planos arquitectonicos 2D, instalaciones electricas y sanitarias (Peru).

> **Aviso:** ARQ-AI no sustituye el criterio de arquitectos, ingenieros ni docentes. No aprueba expedientes, no certifica cumplimiento normativo y no dimensiona instalaciones o elementos estructurales sin datos, metodos de calculo y revision profesional.

## Principios no negociables

- La geometria se calcula con codigo determinista, no se adivina con un LLM.
- La IA no inventa cotas, escalas, niveles, materiales ni especificaciones.
- Los archivos originales nunca se sobrescriben automaticamente.
- Toda escritura se hace sobre una copia de trabajo, con previsualizacion y autorizacion.
- Todo resultado indica archivo de origen, version, unidades y metodo.
- La normativa siempre lleva fuente, edicion, fecha y ambito de aplicacion.
- Los hallazgos son observaciones, no certificaciones.
- Local-first por defecto: nada confidencial sale a servicios externos sin autorizacion.

## Estado del proyecto

| Fase | Estado |
| --- | --- |
| 0. Requisitos y entorno | Completada |
| 1. Backend e IA | Completada: API, proyectos, archivos, analisis DXF asincrono, geometria, reportes, asistente IA local, interfaz web y cierre de la auditoria P0/P1/P2 (salvo `LICENSE` y mejoras opcionales) |
| 2. CAD/DXF | Base completada: inventario, geometria determinista, visor 2D, versionado y reportes; pendiente ampliar la regresion con planos reales anonimizados |
| 3. AutoLISP | Base implementada (`integrations/autocad/autolisp/arqai_tools.lsp`, 8 comandos de solo lectura); pendiente probar dentro de AutoCAD en Windows |
| 4. Revit | Base implementada (`integrations/revit/addin/`, complemento C# `ReadOnly`); pendiente compilar y probar con Revit SDK en Windows |
| 5. SketchUp | Base implementada (`integrations/sketchup/extension/`, extension Ruby + `scripts/package_sketchup.py`); pendiente probar dentro de SketchUp en Windows |
| 6. MEP | Pendiente (fase futura) |
| 7. RAG y normativa | Pendiente (fase futura) |
| 8. Integracion y calidad | En curso: CI (backend, frontend, E2E y PostgreSQL), lint, formato, axe y verificacion local; pendiente validar el job PostgreSQL en GitHub Actions y ampliar cobertura/regresion |

## Que incluye hoy

- **Proyectos y archivos:** crear, listar, editar, archivar/eliminar; carga DXF por selector o arrastrando el archivo, deduplicacion por SHA-256, versionado con historial y comparacion de hashes.
- **Analisis DXF:** cola asincrona con progreso por etapas, polling y cancelacion; geometria determinista en unidades de `$INSUNITS`, advertencias trazables y visor geometrico 2D de solo lectura por capas.
- **Reportes y trazabilidad:** exportacion JSON/CSV/XLSX con fuente, hash, unidades, tolerancia y advertencias; consulta de auditoria por proyecto en la interfaz.
- **Busqueda y filtros:** proyectos, archivos, analisis, reportes y auditoria con filtros por texto, estado y fechas.
- **Asistente local:** Ollama con contexto de resumenes verificados, historial por proyecto, control de concurrencia y guia de instalacion con comandos copiables cuando el servicio no esta listo.
- **Facilidad de uso:** ayuda en contexto y glosario de advertencias, diagnostico copiable en la cabecera, estados vacios claros y accesibilidad WCAG 2.1 A/AA verificada con axe.
- **Operacion y calidad:** respaldo/restauracion verificable, retencion y limpieza con confirmacion, acceso local por defecto con token opcional, readiness/request ID, benchmark sintetico, CI y E2E Playwright.

## Documentacion

- [`docs/INDEX.md`](docs/INDEX.md) - **Indice de documentacion por perfil y tarea**.
- [`AGENTS.md`](AGENTS.md) - Reglas y comandos para agentes de IA y colaboradores.
- [`CONTRIBUTING.md`](CONTRIBUTING.md) - Entorno, convenciones y flujo de cambio.
- [`ARQ-AI_MASTER_PLAN.md`](ARQ-AI_MASTER_PLAN.md) - Plan maestro (documento rector).
- [`REQUIREMENTS.md`](REQUIREMENTS.md) - Requisitos funcionales y casos de uso P0.
- [`docs/architecture/ARCHITECTURE.md`](docs/architecture/ARCHITECTURE.md) - Diseño tecnico inicial.
- [`docs/api/API.md`](docs/api/API.md) - Endpoints y contratos HTTP.
- [`docs/DATA_MODEL.md`](docs/DATA_MODEL.md) - Modelo de datos implementado.
- [`docs/development/ENVIRONMENT.md`](docs/development/ENVIRONMENT.md) - Registro del entorno y versiones detectadas.
- [`docs/development/FRONTEND.md`](docs/development/FRONTEND.md) - Interfaz web: estructura, flujo y pruebas.
- [`docs/development/BACKUP.md`](docs/development/BACKUP.md) - Respaldo y restauracion de `data/`.
- [`docs/development/RETENTION.md`](docs/development/RETENTION.md) - Retencion, limpieza con confirmacion y deduplicacion por hash.
- [`docs/development/CROSS_PLATFORM.md`](docs/development/CROSS_PLATFORM.md) - Comandos equivalentes en macOS/Linux y scripts multiplataforma.
- [`SECURITY.md`](SECURITY.md) - Politica de seguridad y reporte privado de vulnerabilidades.
- [`docs/decisions/`](docs/decisions/) - Registro de decisiones de arquitectura (ADR-0001 a ADR-0019).
- [`docs/TEST_PLAN.md`](docs/TEST_PLAN.md) - Estrategia de pruebas y fixtures DXF de referencia.
- [`docs/user/GUIA_WINDOWS.md`](docs/user/GUIA_WINDOWS.md) - Guia paso a paso para usuarios en Windows (doble clic, primer DXF y respaldo).
- [`docs/audit/2026-12-15-product-and-engineering-audit.md`](docs/audit/2026-12-15-product-and-engineering-audit.md) - Auditoria, riesgos, estado de cierres y hoja de ruta.
- [`docs/audit/2026-12-16-robustness-pass.md`](docs/audit/2026-12-16-robustness-pass.md) - Bitacora de cierres, verificacion y pendientes reales (2026-12-16 a 2026-12-19).
- [`.opencode/skills/`](.opencode/skills/) - Skills del proyecto para asistentes de IA.
- [`CHANGELOG.md`](CHANGELOG.md) - Historial de cambios.

## Estructura del repositorio

```text
apps/backend/         Backend FastAPI: api, services, schemas, models, core y tests
apps/frontend/        Interfaz web React 19 + TypeScript + Vite
packages/             Paquetes reutilizables: dominio, contratos, geometria, documentos, reportes, IA
scripts/              Automatizacion: setup, dev, check, respaldo/restauracion, limpieza y demo
agents/               Futuros agentes por dominio (fase 2+; hoy andamiaje)
integrations/         Futuros adaptadores AutoCAD/DXF, Revit y SketchUp (fase 3+)
infrastructure/       Docker, migraciones Alembic y generador de fixtures
knowledge/            Biblioteca documental (incoming, processed, metadata)
data/                 Datos de proyectos (ignorado por Git, solo .gitkeep)
tests/                Fixtures DXF y pruebas transversales
docs/                 Arquitectura, ADR, API, desarrollo y auditoria
.opencode/skills/     Instrucciones del proyecto para asistentes de IA
```

Las carpetas `agents/`, `integrations/` y algunas subcarpetas de `tests/` solo contienen README de andamiaje y `.gitkeep`: son andamiaje de fases futuras, no funcionalidad implementada.

## Inicio rapido (entorno de desarrollo)

Requisitos: Python >= 3.12, Node.js LTS y Git. PostgreSQL y Docker son opcionales (ver `docs/development/ENVIRONMENT.md`). El flujo automatico con PowerShell esta validado en Windows; para macOS/Linux use los comandos equivalentes de `docs/development/CROSS_PLATFORM.md`.

### Uso rapido en Windows (doble clic, recomendado para usuarios finales)

Si solo quieres usar ARQ-AI sin abrir terminales ni escribir comandos:

1. Instala **Python 3.12+** (marcando *"Add python.exe to PATH"*) y **Node.js LTS**.
2. Haz doble clic en **`Iniciar ARQ-AI.bat`**. La primera vez prepara el entorno y compila la interfaz; luego abre `http://127.0.0.1:8000/app/` automaticamente.
3. Para guardar una copia de seguridad de tus proyectos antes de una entrega, haz doble clic en **`Respaldar ARQ-AI.bat`**.

Guia completa paso a paso: [`docs/user/GUIA_WINDOWS.md`](docs/user/GUIA_WINDOWS.md).

### Automatico para desarrollo (PowerShell)

```powershell
.\scripts\setup.ps1     # .venv, dependencias, .env con SQLite, migraciones y npm
.\scripts\dev.ps1       # backend :8000 + Vite :5173
```

Abrir `http://127.0.0.1:5173/`. Para el asistente local, iniciar Ollama en otra terminal:

```powershell
ollama serve
ollama pull qwen3.5:4b   # o ajustar OLLAMA_MODEL a un modelo ya instalado
```

Crear un proyecto de demostracion con FX-01 (opcional):

```powershell
.\.venv\Scripts\python.exe scripts\demo_seed.py
```

Verificar todo antes de entregar:

```powershell
.\scripts\check.ps1
```

Simular o aplicar limpieza de analisis/reportes antiguos (ver `docs/development/RETENTION.md`):

```powershell
.\scripts\cleanup.ps1              # simulacion
.\scripts\cleanup.ps1 -Apply       # pide confirmacion CONFIRMAR
```

### Paso a paso manual

<details>
<summary>Si prefieres ejecutar cada comando</summary>

```powershell
py -3.13 -m venv .venv      # o py -3.12, segun la version instalada
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
Copy-Item .env.example .env
```

En `.env`, sin PostgreSQL/Docker, usar SQLite local:

```dotenv
DATABASE_URL=sqlite:///./data/arqai_dev.db
```

Aplicar migraciones y levantar el backend:

```powershell
alembic upgrade head
uvicorn app.main:app --app-dir apps/backend --host 127.0.0.1 --port 8000 --reload
```

</details>

### Interfaz web

`scripts\dev.ps1` inicia backend y Vite juntos. Si prefieres hacerlo a mano:

```powershell
cd apps/frontend
npm install
npm run dev
```

Abrir `http://127.0.0.1:5173/`. Para servir la interfaz compilada desde el propio backend:

```powershell
cd apps/frontend
npm run build          # genera apps/frontend/dist
cd ../..
uvicorn app.main:app --app-dir apps/backend --host 127.0.0.1 --port 8000
```

El backend monta el build en `http://127.0.0.1:8000/app/` (la raiz redirige alli). El build usa el mismo origen para la API, sin CORS ni puertos fijos.

### Skills para agentes

El repositorio incluye instrucciones reutilizables en `.opencode/skills/`:

- `arqai-project`: mapa, comandos, invariantes y checklist de entrega.
- `arqai-dxf-geometry`: reglas de unidades, geometria, fixtures y reportes.
- `arqai-frontend`: estructura, cliente API, pruebas y accesibilidad.

OpenCode las descubre automaticamente; tambien sirven como guia si trabajas con otro asistente.

- Salud: `GET http://127.0.0.1:8000/api/v1/health`
- Estado de IA: `GET http://127.0.0.1:8000/api/v1/ai/status`
- Documentacion interactiva: `http://127.0.0.1:8000/docs`
- Verificacion completa: `.\scripts\check.ps1` (151 pruebas backend + 32 frontend, Ruff, mypy, typecheck y build)
- Verificacion E2E opcional: `.\scripts\check.ps1 -WithE2E` (compila y ejecuta Playwright contra un servidor aislado)
- Backend manual: `pytest`, `ruff check .`, `mypy .`
- Frontend manual: `npm run lint`, `npm run format:check`, `npm run typecheck`, `npm test`, `npm run build` (incluye presupuesto de bundle), `npm run test:e2e`
- Respaldo: `.\scripts\backup.ps1` y restauracion: `.\scripts\restore.ps1 <respaldo.zip> -Force` (ver `docs/development/BACKUP.md`)

El prototipo permite crear y gestionar proyectos, cargar y versionar DXF (por selector o arrastrar y soltar), analizarlos de forma asincrona con progreso y cancelacion, revisar contornos en el visor 2D, advertencias con glosario e inventario, descargar reportes JSON/CSV/XLSX, consultar la auditoria y conversar con el asistente local. Tambien incluye busqueda y filtros en los listados, guia de Ollama con comandos copiables y diagnostico tecnico copiable desde la cabecera (ver `CHANGELOG.md` y `docs/development/FRONTEND.md`).

La auditoria del 2026-12-15 se cerro en su alcance P0/P1 y P2 (salvo `LICENSE` y mejoras opcionales): acceso local seguro, readiness, request ID, limites, frontend resiliente, analisis asincrono, backups, retencion, CI/E2E/axe, PostgreSQL en CI, visor 2D, CRUD, auditoria visible, benchmark, versionado, busqueda/filtros y facilidad de uso. El detalle por fecha, la evidencia de verificacion y los pendientes reales estan en `docs/audit/2026-12-16-robustness-pass.md`; las decisiones se registran en los ADR-0001 a ADR-0019 de `docs/decisions/`.

### Acceso local y exposicion en red

Por defecto la API solo acepta conexiones locales (`127.0.0.1` / `::1`). Para permitir otros equipos defina `ALLOW_REMOTE=true` y, preferentemente, `API_TOKEN` (los clientes deben enviar `X-API-Token` o `Authorization: Bearer`). La interfaz web integrada esta pensada para uso local; no envia token. Si va a usar planos reales, mantenga el backend en loopback o detras de un proxy confiable y no publique `data/`.

### Respaldo y restauracion

Detenga el backend para restaurar. El respaldo puede hacerse en caliente:

```powershell
.\scripts\backup.ps1                          # backups\arqai-backup-AAAAMMDD-HHMMSS.zip
.\scripts\restore.ps1 backups\arqai-backup-AAAAMMDD-HHMMSS.zip -Force
```

El ZIP incluye `manifest.json` con SHA-256 por archivo y bases SQLite consistentes; la restauracion valida rutas, checksums e integridad y guarda antes un respaldo del estado actual en `backups\pre-restore\`. `backups/` no se versiona. PostgreSQL no se respalda con este script (use `pg_dump`); detalles y limites en `docs/development/BACKUP.md`.

## Próximos pasos

El flujo MVP local está completo y verificado; los pasos que quedan son decisiones del propietario, mejoras opcionales de producto y las fases futuras del plan maestro, no bloqueos para usar o demostrar el prototipo:

1. **Decisión del propietario:** definir `LICENSE` (académico/privado) y validar el job `postgres` de CI en GitHub Actions (en local no hay PostgreSQL ni Docker).
2. **Producto y facilidad de uso:** instalador/ejecutable para usuarios no técnicos (sin Python/Node), zoom/pan/selección en el visor 2D y respaldos automáticos programados. *(El botón «crear proyecto de ejemplo», los lanzadores `.bat` de doble clic y la guía en `docs/user/GUIA_WINDOWS.md` ya están implementados.)*
3. **Calidad y operación:** regresión con planos reales anonimizados, medición de cobertura (`pytest-cov`/`vitest --coverage`), cola de análisis persistente si se requiere multiproceso y manejo de `API_TOKEN` en la interfaz si se habilita acceso remoto.
4. **Fases futuras y validacion en escritorio:** validar en Windows dentro de AutoCAD, Revit y SketchUp las bases ya creadas en `integrations/` (AutoLISP, complemento C# y extension Ruby `.rbz`); desarrollar MEP (fase 6) y RAG/normativa con fuentes trazables (fase 7).

## Convenciones

- Carpetas y modulos en `snake_case`; clases en `PascalCase`; constantes en `UPPER_SNAKE_CASE`.
- Tipado estatico en funciones publicas; docstrings consistentes.
- Sin secretos ni planos privados en el repositorio.
- Cada etapa entrega codigo ejecutable, pruebas y documentacion; no se crean modulos vacios para aparentar avance.
