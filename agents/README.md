# Agentes por dominio (reservado)

Esta carpeta contiene solo andamiaje de las fases siguientes del plan maestro. **No hay agentes implementados aqui**; el unico agente operativo hoy es el agente CAD de analisis DXF, que vive en `apps/backend/app/services/analysis.py` y los paquetes de `packages/`.

| Subcarpeta | Uso previsto | Fase |
| --- | --- | --- |
| `orchestrator/` | Coordinacion de tareas y seleccion de agentes | Fase 2+ |
| `cad/` | Analisis y validacion CAD | Fase 2+ |
| `bim/` | Interoperabilidad BIM (IFC/Revit) | Fase 3+ |
| `mep/` | Instalaciones MEP | Fase 3+ |
| `sketchup/` | Flujo SketchUp | Fase 3+ |
| `metrics/` | Metricas y presupuestos | Fase 2+ |
| `knowledge/` | Consulta normativa con fuentes (RAG) | Fase 3+ |
| `validator/` | Validacion de salidas y evidencia | Fase 2+ |

Cada modulo debe implementarse con pruebas y documentacion propias antes de dejar de ser andamiaje. No se crean archivos vacios que simulen funcionalidad.
