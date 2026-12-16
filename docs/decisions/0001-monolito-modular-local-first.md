# ADR-0001: Monolito modular, local-first y calculo geometrico determinista

- **Estado:** Aceptado
- **Fecha:** 2026-12-15
- **Responsable:** Propietario del proyecto ARQ-AI

## Contexto

ARQ-AI es un proyecto academico y tecnico de una estudiante de Arquitectura. Debe funcionar en una estacion de trabajo Windows con recursos potencialmente limitados, conectarse a CAD/BIM (AutoCAD, Revit, SketchUp) y mantener trazabilidad y privacidad sobre planos privados.

## Problema

Se necesita una arquitectura inicial que permita entregar valor por fases sin introducir complejidad operativa prematura, que aislada las integraciones CAD/BIM del nucleo conversacional y que garantice exactitud geometrica y trazabilidad.

## Alternativas consideradas

1. **Microservicios desde el inicio** (servicios separados para API, IA, geometria, CAD): mayor aislamiento, pero demasiada complejidad de despliegue, pruebas y operacion para un MVP academico.
2. **Aplicacion de escritorio monolitica** sin API: sencilla, pero dificulta la extension web, los adaptadores CAD y las pruebas de integracion.
3. **Monolito modular con backend FastAPI, adaptadores independientes y frontend web local**: un solo despliegue, modulos con contratos claros y adaptadores por software.

## Decision

Adoptar un **monolito modular local-first** con backend FastAPI + Pydantic, persistencia relacional (PostgreSQL + pgvector cuando este disponible), archivos binarios en disco bajo `data/projects/<project_id>/`, modelos de IA intercambiables via interfaz comun (Ollama local por defecto) y adaptadores independientes por software CAD/BIM.

Los calculos geometricos y metricos se implementan en codigo determinista dentro de paquetes Python; el LLM solo interpreta, planifica y explica, nunca calcula ni inventa geometria.

## Consecuencias

- Positivas: despliegue simple, pruebas locales sencillas, facil evolucion a servicios si una necesidad real lo justifica, privacidad por defecto.
- Negativas: un fallo del proceso afecta a todos los modulos; las tareas pesadas deben ejecutarse fuera del ciclo de peticion HTTP (cola de trabajos en proceso o hilo/segundo plano).
- Restriccion operativa: sin PostgreSQL/Docker instalados, la persistencia se validara primero con una estrategia local compatible (ver `docs/development/ENVIRONMENT.md`), manteniendo el contrato SQLAlchemy/Alembic.
