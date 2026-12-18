# ADR-0012: Validacion de migraciones y flujo base en PostgreSQL dentro de CI

- **Estado:** Aceptado
- **Fecha:** 2026-12-17
- **Responsable:** Propietario del proyecto ARQ-AI
- **Referencias:** `docs/audit/2026-12-15-product-and-engineering-audit.md` (P1-5), `docs/development/ENVIRONMENT.md`

## Contexto

El proyecto usa SQLAlchemy y migraciones Alembic preparadas para SQLite y PostgreSQL, pero todas las pruebas locales y de CI se ejecutaban sobre SQLite. La auditoria P1-5 advierte que diferencias de dialecto (tipos UUID, JSON, fechas con zona horaria, orden de borrado de tablas) podrian aparecer recien en produccion. La estacion de trabajo no tiene PostgreSQL ni Docker instalados.

## Decision

1. **Job `postgres` en CI.** `.github/workflows/ci.yml` agrega un job con el servicio `postgres:16` (`arqai`/`arqai`, base `arqai_test`) y `DATABASE_URL=postgresql+psycopg://...` (driver `psycopg[binary]` ya declarado en `pyproject.toml`).
2. **Migraciones desde cero y reversibilidad.** El job ejecuta `python -m alembic upgrade head`, luego `downgrade base` y de nuevo `upgrade head` contra una base vacia. Esto valida las revisiones `0001` a `0003` en ambos sentidos.
3. **Prueba opt-in de humo.** `apps/backend/tests/test_postgres.py` se omite por defecto salvo `ARQAI_TEST_POSTGRES=1`. Verifica que existan las tablas migradas y ejecuta con `create_app(init_db=False)` un flujo real: readiness, crear proyecto, cargar `fx01_rect_closed_m.dxf`, analisis asincrono hasta `completed` (1 area valida), listar reportes, descargar XLSX y consultar el historial de tareas.
4. **Sin impacto local.** El flujo local sigue usando SQLite por defecto; quien tenga PostgreSQL puede ejecutar el mismo test definiendo `DATABASE_URL` y `ARQAI_TEST_POSTGRES=1`.

## Consecuencias

- **Positivas:** las migraciones y el flujo principal se validan en PostgreSQL real en cada push/PR; se detectan temprano incompatibilidades de dialecto; el downgrade tambien queda cubierto.
- **Negativas y limites:** la prueba de humo es un subconjunto (no toda la suite contra PostgreSQL); el job depende del servicio `postgres:16` de GitHub Actions y no se pudo ejecutar en la estacion local sin PostgreSQL/Docker; la prueba deja un proyecto de prueba en la base efimera del job.
- **Compatibilidad:** no cambia el contrato HTTP, la configuracion local ni las pruebas existentes; `pytest` local suma una prueba omitida por defecto.
- **Pruebas:** `apps/backend/tests/test_postgres.py` (opt-in) y el job `postgres` de CI.

## Alternativas consideradas

- **Ejecutar toda la suite contra PostgreSQL:** mas lento y con fixtures que hoy crean SQLite temporal; se puede ampliar mas adelante si aparecen defectos de dialecto.
- **Solo `alembic upgrade head`:** valida esquema pero no el uso real de UUID/JSON/fechas por la API; se agrega el flujo de humo.
- **PostgreSQL local obligatorio en Windows:** agrega friccion al desarrollo; se mantiene SQLite local y PostgreSQL en CI.
