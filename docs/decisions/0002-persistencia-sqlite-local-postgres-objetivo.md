# ADR-0002: Persistencia con SQLAlchemy/Alembic y SQLite local como alternativa a PostgreSQL

- **Estado:** Aceptado
- **Fecha:** 2026-12-15
- **Responsable:** Propietario del proyecto ARQ-AI

## Contexto

El Master Plan establece PostgreSQL (+ pgvector en la Fase 7) como base de datos. En la estacion de trabajo actual no estan instalados Docker Desktop ni PostgreSQL (`psql` no existe en PATH). El Dia 4 requiere configurar la base de datos, crear migraciones e implementar proyectos y archivos.

## Problema

La ausencia de PostgreSQL bloquea el avance si se exige ese motor desde el inicio, pero no conviene acoplar el codigo a un motor no relacional ni retrasar el MVP P0.

## Alternativas consideradas

1. **Detener la fase hasta instalar PostgreSQL nativo o Docker**: fidelidad total, pero bloquea el avance y depende de permisos/instalacion en el equipo.
2. **Usar solo SQLite sin ORM ni migraciones**: rapido, pero dificulta la migracion posterior y no cumple el requisito de migraciones versionadas.
3. **SQLAlchemy 2 + Alembic con dialecto objetivo PostgreSQL y SQLite habilitado para desarrollo/pruebas locales**: mismo contrato y migraciones; la URL se controla con `DATABASE_URL`.

## Decision

Adoptar la alternativa 3:

- Los modelos ORM y las migraciones Alembic usan tipos portables (UUID, JSON, DateTime con zona) y funcionan tanto en PostgreSQL como en SQLite.
- `DATABASE_URL` en `.env` define el motor; por defecto en desarrollo local se usa `sqlite:///./data/arqai_dev.db` si no hay `.env`, y la configuracion local actual usa SQLite.
- Las pruebas automatizadas usan SQLite temporal aislado por prueba.
- PostgreSQL sigue siendo el objetivo antes de produccion y para pgvector (Fase 7); el cambio solo requiere actualizar `DATABASE_URL` y ejecutar `alembic upgrade head`.

## Consecuencias

- Positivas: avance no bloqueado, pruebas rapidas y deterministas, migraciones versionadas desde el primer dia.
- Negativas: comportamiento de zonas horarias y algunos tipos (JSON, constraints) puede variar entre SQLite y PostgreSQL; se normaliza UTC en la capa de esquemas y se debera ejecutar la bateria de pruebas contra PostgreSQL cuando este disponible.
- Pendiente: instalar PostgreSQL nativo o Docker y validar las migraciones en ese motor antes de considerar estable la persistencia (registrado en `docs/development/ENVIRONMENT.md`).
