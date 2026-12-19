# Contribuir a ARQ-AI

Gracias por querer mejorar el proyecto. Esta guia resume como preparar el entorno, donde vive cada cosa, como se prueba y que se espera de un cambio.

Si usas un agente de IA, empieza por `AGENTS.md` y las skills en `.opencode/skills/`.

## 1. Requisitos

- Windows 10/11 con PowerShell es el flujo validado localmente; en macOS/Linux consulte [`docs/development/CROSS_PLATFORM.md`](docs/development/CROSS_PLATFORM.md).
- Python 3.12 o superior (el entorno validado usa 3.13.17).
- Node.js LTS y npm (validado con Node 24 y npm 11).
- Git.
- Opcional: Ollama con `qwen3.5:4b` para el asistente; PostgreSQL/Docker para produccion.

## 2. Puesta en marcha

```powershell
git clone <url-del-repositorio>
cd ARQ-AI
.\scripts\setup.ps1
```

El script crea `.venv`, instala dependencias, copia `.env.example` a `.env` si falta (con SQLite local por defecto), aplica migraciones e instala el frontend.

Despues:

```powershell
.\scripts\dev.ps1        # backend en :8000 y Vite en :5173
```

Abre `http://127.0.0.1:5173/`. Para el asistente, inicia Ollama en otra terminal:

```powershell
ollama serve
ollama pull qwen3.5:4b
```

Si prefieres el paso a paso manual, esta en el `README.md` y en `docs/development/ENVIRONMENT.md`.

## 3. Mapa del repositorio

```text
apps/backend/       API FastAPI: routers, servicios, esquemas, modelos, tests
apps/frontend/      React 19 + TypeScript + Vite; UI y pruebas Vitest
packages/           Codigo reutilizable y testeable:
  domain/             entidades y reglas
  contracts/          contratos compartidos
  geometry/           calculo determinista
  document_processing/lectura DXF
  reporting/          JSON/CSV/XLSX
  ai/                 contrato de proveedor y Ollama
agents/             futuros agentes por dominio (fase 2+)
integrations/       futuros adaptadores AutoCAD/Revit/SketchUp
infrastructure/     Alembic, generador de fixtures, lock de dependencias
tests/              fixtures DXF, integracion, regresion y aceptacion
docs/               arquitectura, API, decisiones, desarrollo, auditoria
data/               datos locales (ignorado por Git)
```

Regla de oro: la logica de negocio va en `packages/` o `services/`, no en routers ni componentes.

## 4. Convenciones de codigo

- Python: tipado en funciones publicas, `ruff` (linea 100) y `mypy` limpios.
- TypeScript estricto; evita `any` y el estado global innecesario.
- Nombres de archivos y funciones en `snake_case` (Python) y `PascalCase` para componentes.
- Sin dependencias nuevas sin justificacion: el proyecto prioriza builds pequenos y auditables.
- Textos de interfaz y documentacion en espanol; unidades y fechas con formato local.
- Cada resultado tecnico debe poder rastrearse a un archivo, hash, unidad y metodo.

## 5. Pruebas

```powershell
.\scripts\check.ps1
```

Equivale a:

- Backend: `pytest`, `ruff check .`, `mypy .`.
- Frontend: `tsc --noEmit`, `eslint .`, `prettier --check .`, `vitest run`, `vite build` (con presupuesto de bundle).
- E2E opcional: `.\scripts\check.ps1 -WithE2E` ejecuta Playwright contra un backend aislado con SQLite temporal; en local usa Chrome con `ARQAI_E2E_CHANNEL=chrome` o el Chromium de Playwright.

Politica:

- Ninguna prueba se elimina o relaja para "hacer pasar" un cambio.
- Todo defecto corregido lleva una prueba que falla antes del arreglo.
- Los fixtures DXF (`tests/fixtures/dxf/`) tienen hashes congelados. No los edites a mano; usa `infrastructure/scripts/generate_dxf_fixtures.py` y pide revision antes de regenerarlos.
- La prueba real con Ollama es opt-in: `ARQAI_TEST_OLLAMA=1`.
- La validacion manual del flujo completo esta descrita en `docs/TEST_PLAN.md`.

## 6. Flujo de un cambio

1. Crea una rama descriptiva: `feat/visor-dxf`, `fix/unidades-insunits`.
2. Lee el ADR o documento del area; si cambias una decision, agrega un ADR en `docs/decisions/`.
3. Implementa el cambio minimo y sus pruebas.
4. Ejecuta `.\scripts\check.ps1`.
5. Actualiza `CHANGELOG.md` y los docs afectados.
6. Abre un Pull Request con: que cambia, por que, como se probo, capturas si hay UI y riesgos.

Commits en espanol, estilo Conventional Commits:

```text
feat(dxf): soporta polilineas 3D en el inventario
fix(web): evita asumir metros cuando units_known es false
docs(adr): registra el visor de geometria
test(api): cubre paginacion de reportes
```

## 7. Donde agregar cada cosa

| Necesidad | Ubicacion |
| --- | --- |
| Endpoint nuevo | `app/api/` + `app/services/` + `app/schemas/` |
| Regla de geometria | `packages/geometry/` + pruebas unitarias |
| Lectura de DXF | `packages/document_processing/dxf_reader.py` |
| Campo en reporte | `packages/reporting/area_report.py` + docs/API |
| Pantalla o componente | `apps/frontend/src/components/` |
| Llamada HTTP | `apps/frontend/src/api.ts` |
| Tipo compartido UI | `apps/frontend/src/types.ts` |
| Migracion | modelo + `alembic revision --autogenerate` |
| Fixture de prueba | `infrastructure/scripts/generate_dxf_fixtures.py` |
| Respaldo/restauracion | `scripts/backup_restore.py`, `scripts/backup.ps1`, `scripts/restore.ps1` + `docs/development/BACKUP.md` |
| Decision de arquitectura | `docs/decisions/NNNN-titulo.md` |

## 8. Datos, privacidad y seguridad

- No subas planos reales, datos de clientes, `.env`, `data/` ni secretos.
- El proyecto es local por defecto; no lo expongas en una red sin autenticacion.
- El asistente usa Ollama local. No habilites proveedores externos sin autorizacion explicita (`ENABLE_EXTERNAL_AI`).
- Los reportes y archivos descargados pueden contener informacion del proyecto: tratalos como material privado.
- Los respaldos de `backups/` (incluidos `pre-restore/`) contienen copia de `data/`: quedan ignorados por Git, no se cifran y deben guardarse en un lugar protegido.

## 9. Problemas comunes

| Sintoma | Solucion |
| --- | --- |
| `ModuleNotFoundError: app` | Ejecuta desde la raiz o usa `--app-dir apps/backend`. |
| La UI no carga datos | Verifica backend en `:8000` y `VITE_API_BASE_URL`; en build debe usar `/api/v1`. |
| `ollama` no responde | `ollama serve` y revisa `GET /api/v1/ai/status`. |
| Error de migraciones | `alembic upgrade head`; borra solo la base local si es descartable. |
| Vite no encuentra el backend | CORS solo permite `localhost:5173`/`127.0.0.1:5173`. |
| PowerShell bloquea scripts | `Set-ExecutionPolicy -Scope Process Bypass`. |

## 10. Que sigue

El estado, los riesgos y la hoja de ruta priorizada estan en `docs/audit/2026-12-15-product-and-engineering-audit.md`. Antes de empezar una mejora grande, revisa ese documento para no duplicar trabajo.
