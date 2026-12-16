# Historial de cambios

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).

## [No publicado]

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
