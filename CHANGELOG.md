# Historial de cambios

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).

## [No publicado]

### Añadido (2026-12-15 - Fase 1, Dias 6-8: CAD/DXF, geometria y reportes)

- Paquete `packages/geometry`: polilineas 2D con soporte exacto de arcos (bulge), area por shoelace + segmento circular, perimetro, deteccion de autointersecciones, contornos degenerados, superposiciones, forma canonica para duplicados y conversion explicita de unidades DXF (`$INSUNITS`); tolerancia documentada `1e-6`.
- Paquete `packages/document_processing`: inventario DXF con ezdxf (unidades, version, capas, conteo de entidades, textos, bloques anidados e inserciones, cotas, polilineas, limites del dibujo y posibles duplicados).
- Paquete `packages/reporting`: reporte de areas en CSV y Excel con resumen, fuente, SHA-256, unidades, tolerancia, metodo, advertencias y nota de alcance (area geometrica, no area util).
- Migracion `0002_tasks_reports` con tablas `tasks`, `task_runs` y `reports`; modelos ORM asociados.
- Endpoint `POST /api/v1/files/{id}/analyze` (modo read-only) con opciones, contrato de tarea, persistencia y auditoria.
- Endpoints `GET /api/v1/tasks/{id}`, `POST /api/v1/tasks/{id}/approve`, `GET /api/v1/reports/{id}` y `GET /api/v1/reports/{id}/download?format=json|csv|xlsx`.
- Fixtures DXF de referencia FX-01 a FX-10 generadas por `infrastructure/scripts/generate_dxf_fixtures.py` en `tests/fixtures/dxf/`.
- Pruebas: 12 pruebas unitarias de geometria y 14 de integracion de analisis/reportes; total del proyecto 43 pruebas aprobadas.
- Documentacion: `docs/TEST_PLAN.md` actualizado, `docs/api/API.md`, `docs/DATA_MODEL.md` y ADR-0003.

### Añadido (2026-12-15 - Fase 1, Dias 3-5)

- Backend FastAPI con fabrica de aplicacion, configuracion Pydantic (`Settings`), logging centralizado y manejo de errores con sobre `{"error": {...}}`.
- `GET /api/v1/health`.
- Persistencia SQLAlchemy 2 + Alembic (migracion `0001_initial`) con tablas `projects`, `files`, `file_versions` y `audit_events`; SQLite local como alternativa a PostgreSQL (ADR-0002).
- Endpoints `POST /api/v1/projects`, `GET /api/v1/projects` (paginado), `GET /api/v1/projects/{id}`.
- Carga segura de DXF: `POST /api/v1/projects/{id}/files` con saneamiento de nombre, lista de extensiones permitidas (`.dxf`), limite `MAX_UPLOAD_MB`, validacion de contenido real con ezdxf, hash SHA-256, original en `originals/`, copia en `working/` y manifiesto en `manifests/`; eventos de auditoria.
- `GET /api/v1/projects/{id}/files` y `GET /api/v1/files/{id}`.
- Pruebas automatizadas (17) de salud, proyectos, errores, paginacion, seguridad de rutas, carga valida y rechazos (extension, contenido falso, vacio, tamano).
- Documentacion: `docs/api/API.md`, `docs/DATA_MODEL.md`, ADR-0002 y actualizacion de README/ENVIRONMENT.
- Dependencia `python-multipart` y actualizacion de `infrastructure/scripts/requirements.lock.txt`.

### Añadido (2026-12-15 - Fase 0)

- Estructura inicial del repositorio segun el Master Plan §24 (`apps/`, `packages/`, `agents/`, `integrations/`, `infrastructure/`, `knowledge/`, `data/`, `tests/`, `docs/`).
- Control de versiones Git inicializado (rama `main`).
- `.gitignore` con exclusion de secretos, entornos virtuales, datos de proyectos y archivos privados.
- `.env.example` con las variables de entorno del Master Plan §25.1.
- `pyproject.toml` con dependencias base, dependencias de desarrollo y configuracion de pytest, Ruff y mypy.
- `README.md` con proposito, principios, estado y estructura.
- `REQUIREMENTS.md` con casos de uso P0 (UC-001 a UC-007), requisitos funcionales y no funcionales.
- `docs/architecture/ARCHITECTURE.md` con arquitectura logica inicial.
- `docs/TEST_PLAN.md` con estrategia de pruebas y especificacion de fixtures DXF de referencia.
- `docs/development/ENVIRONMENT.md` con registro de versiones del equipo y bloqueos detectados.
- ADR-0001: monolito modular, local-first y procesamiento determinista.
- Entorno virtual `.venv` (Python 3.13.17) con dependencias instaladas y validadas; versiones congeladas en `infrastructure/scripts/requirements.lock.txt`.
