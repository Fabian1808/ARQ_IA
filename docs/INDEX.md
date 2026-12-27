# Indice de documentacion

Este indice responde una pregunta: **que leo segun lo que quiero hacer**. Si buscas como ejecutar el proyecto, ve directo a [`README.md`](../README.md).

## 1. Por donde empezar

| Perfil | Ruta recomendada |
| --- | --- |
| Usuario nuevo | `README.md` -> `docs/development/FRONTEND.md` -> `docs/TEST_PLAN.md` (validacion manual) |
| Desarrollador backend | `AGENTS.md` -> `docs/architecture/ARCHITECTURE.md` -> `docs/api/API.md` -> `docs/DATA_MODEL.md` |
| Desarrollador frontend | `AGENTS.md` -> `docs/development/FRONTEND.md` -> `.opencode/skills/arqai-frontend/SKILL.md` |
| Trabajo en DXF/geometria | `docs/TEST_PLAN.md` -> `docs/decisions/0003-convenciones-motor-geometrico.md` -> `.opencode/skills/arqai-dxf-geometry/SKILL.md` |
| IA y privacidad | `docs/decisions/0004-asistente-ia-local-resumenes.md` -> `docs/api/API.md` (chat) |
| Planificacion y alcance | `ARQ-AI_MASTER_PLAN.md` -> `REQUIREMENTS.md` -> auditoria |
| Retomar el proyecto | `docs/audit/2026-12-15-product-and-engineering-audit.md` -> `CHANGELOG.md` |

## 2. Documentos

### Vision y alcance

| Documento | Que contiene | Estado |
| --- | --- | --- |
| [`ARQ-AI_MASTER_PLAN.md`](../ARQ-AI_MASTER_PLAN.md) | Plan maestro por fases, requisitos y criterios de aceptacion | Rector |
| [`REQUIREMENTS.md`](../REQUIREMENTS.md) | Requisitos funcionales/no funcionales y casos de uso P0 | Vigente |
| [`README.md`](../README.md) | Presentacion, estado, inicio rapido y estructura | Vigente |

### Arquitectura y decisiones

| Documento | Que contiene |
| --- | --- |
| [`docs/architecture/ARCHITECTURE.md`](architecture/ARCHITECTURE.md) | Capas, flujo de datos, modulos implementados y pendientes |
| [`docs/decisions/0001-monolito-modular-local-first.md`](decisions/0001-monolito-modular-local-first.md) | Monolito modular, local-first y geometria determinista |
| [`docs/decisions/0002-persistencia-sqlite-local-postgres-objetivo.md`](decisions/0002-persistencia-sqlite-local-postgres-objetivo.md) | SQLite local hoy, PostgreSQL como objetivo |
| [`docs/decisions/0003-convenciones-motor-geometrico.md`](decisions/0003-convenciones-motor-geometrico.md) | Bulge, shoelace, tolerancias, duplicados y unidades |
| [`docs/decisions/0004-asistente-ia-local-resumenes.md`](decisions/0004-asistente-ia-local-resumenes.md) | Chat con Ollama y contexto verificado |
| [`docs/decisions/0005-interfaz-web-react-vite.md`](decisions/0005-interfaz-web-react-vite.md) | Stack, despliegue y pruebas de la UI |
| [`docs/decisions/0006-acceso-local-seguro-y-robustez.md`](decisions/0006-acceso-local-seguro-y-robustez.md) | Acceso local, token opcional, observabilidad y limites |
| [`docs/decisions/0007-analisis-dxf-asincrono.md`](decisions/0007-analisis-dxf-asincrono.md) | Analisis DXF asincrono en proceso, progreso y cancelacion |
| [`docs/decisions/0008-e2e-playwright-y-contrato-tipos.md`](decisions/0008-e2e-playwright-y-contrato-tipos.md) | E2E con Playwright, servidor aislado y contrato de tipos |
| [`docs/decisions/0009-retencion-limpieza-deduplicacion.md`](decisions/0009-retencion-limpieza-deduplicacion.md) | Retencion, limpieza controlada y deduplicacion por hash |
| [`docs/decisions/0010-lint-formato-y-presupuesto-frontend.md`](decisions/0010-lint-formato-y-presupuesto-frontend.md) | ESLint, Prettier y presupuesto de bundle en el frontend |
| [`docs/decisions/0011-accesibilidad-axe-e2e.md`](decisions/0011-accesibilidad-axe-e2e.md) | Auditoria de accesibilidad con axe en el E2E |
| [`docs/decisions/0012-postgresql-en-ci.md`](decisions/0012-postgresql-en-ci.md) | Migraciones y flujo base en PostgreSQL dentro de CI |
| [`docs/decisions/0013-visor-geometrico-2d.md`](decisions/0013-visor-geometrico-2d.md) | Visor geometrico 2D de solo lectura |
| [`docs/decisions/0014-crud-proyectos-archivos-reportes.md`](decisions/0014-crud-proyectos-archivos-reportes.md) | CRUD de proyectos, archivos y reportes |
| [`docs/decisions/0015-consulta-auditoria-proyecto.md`](decisions/0015-consulta-auditoria-proyecto.md) | Consulta de auditoria por proyecto |
| [`docs/decisions/0016-benchmark-rendimiento.md`](decisions/0016-benchmark-rendimiento.md) | Benchmark sintetico de DXF y geometria |
| [`docs/decisions/0017-versionado-archivos.md`](decisions/0017-versionado-archivos.md) | Versionado de archivos con historial y comparacion de hashes |
| [`docs/decisions/0018-busqueda-y-filtros.md`](decisions/0018-busqueda-y-filtros.md) | Busqueda y filtros en listados de proyectos, archivos, tareas, reportes y auditoria |
| [`docs/decisions/0019-facilidad-de-uso-interfaz.md`](decisions/0019-facilidad-de-uso-interfaz.md) | Carga por arrastre, guia de Ollama, glosario de advertencias y diagnostico copiable |

### API y datos

| Documento | Que contiene |
| --- | --- |
| [`docs/api/API.md`](api/API.md) | Endpoints, contratos, errores y ejemplos |
| [`docs/DATA_MODEL.md`](DATA_MODEL.md) | Tablas, relaciones, migraciones y campos de auditoria |
| `http://127.0.0.1:8000/docs` | OpenAPI interactivo en ejecucion |

### Desarrollo y calidad

| Documento | Que contiene |
| --- | --- |
| [`docs/development/ENVIRONMENT.md`](development/ENVIRONMENT.md) | Versiones validadas, decisiones de entorno y registro por dia |
| [`docs/development/FRONTEND.md`](development/FRONTEND.md) | Estructura de la UI, modos de ejecucion, flujos y pruebas |
| [`docs/development/BACKUP.md`](development/BACKUP.md) | Respaldo y restauracion verificable de `data/`, limites y pruebas |
| [`docs/development/RETENTION.md`](development/RETENTION.md) | Retencion, limpieza con confirmacion y deduplicacion por hash |
| [`docs/development/BENCHMARKS.md`](development/BENCHMARKS.md) | Benchmark sintetico de DXF/geometria y tiempos objetivo |
| [`docs/development/CROSS_PLATFORM.md`](development/CROSS_PLATFORM.md) | Comandos equivalentes en macOS/Linux y scripts multiplataforma |
| [`SECURITY.md`](../SECURITY.md) | Politica de seguridad y reporte privado de vulnerabilidades |
| [`docs/TEST_PLAN.md`](TEST_PLAN.md) | Estrategia, fixtures FX-01..FX-10, casos y validacion manual |
| [`CONTRIBUTING.md`](../CONTRIBUTING.md) | Entorno, convenciones, flujo de cambio y donde agregar codigo |
| [`AGENTS.md`](../AGENTS.md) | Reglas para agentes de IA y colaboradores |
| [`.opencode/skills/`](../.opencode/skills/) | Skills del proyecto para asistentes: workflow, DXF/geometria, frontend |

### Estado y planificacion

| Documento | Que contiene |
| --- | --- |
| [`CHANGELOG.md`](../CHANGELOG.md) | Historial de cambios por dia/fase |
| [`docs/audit/2026-12-15-product-and-engineering-audit.md`](audit/2026-12-15-product-and-engineering-audit.md) | Auditoria, riesgos, deuda tecnica y hoja de ruta priorizada |
| [`docs/audit/2026-12-16-robustness-pass.md`](audit/2026-12-16-robustness-pass.md) | Bitacora de cierres, verificacion y pendientes reales (2026-12-16 a 2026-12-19) |
| [`docs/user/GUIA_WINDOWS.md`](user/GUIA_WINDOWS.md) | Guia de usuario final en Windows: doble clic, primer DXF, reportes y respaldo |

## 3. Estructura del repositorio

```text
ARQ-AI/
  apps/backend/        FastAPI: api, services, schemas, models, core, tests
  apps/frontend/       React 19 + TypeScript + Vite (src, test)
  packages/            Dominio y logica reutilizable
  agents/              Futuros agentes por dominio (fase 2+; hoy solo README de andamiaje)
  integrations/        Futuros adaptadores CAD/BIM (fase 3+; hoy solo README de andamiaje)
  infrastructure/      Alembic, generador de fixtures, lockfile
  tests/               Fixtures DXF y pruebas transversales
  docs/                Documentacion del proyecto
  data/                Datos locales de ejecucion (ignorado por Git)
  scripts/             Automatizacion de desarrollo
  .opencode/skills/    Instrucciones para agentes de IA
```

Carpetas con solo `.gitkeep` son andamiaje de fases futuras: no contienen codigo y no deben presentarse como funcionalidad existente.

## 4. Reglas para mantener la documentacion

- Cada endpoint nuevo se documenta en `docs/api/API.md` y se refleja en `CHANGELOG.md`.
- Cada decision estructural se registra como ADR (`docs/decisions/NNNN-titulo.md`) y se enlaza en este indice.
- Cada cambio de entorno o version se anota en `docs/development/ENVIRONMENT.md`.
- Cada fixture o caso de prueba nuevo se agrega a `docs/TEST_PLAN.md`.
- Los documentos no duplican contratos completos: enlazan al codigo o a `API.md`.
- La documentacion se escribe en espanol; los nombres de archivos, en minusculas y con guiones.
