# Integraciones CAD/BIM (reservado)

Esta carpeta contiene solo andamiaje de las fases 3 y posteriores. **No hay conectores implementados**; la entrada y salida actual de ARQ-AI es por archivos DXF y la API HTTP local.

| Subcarpeta | Uso previsto |
| --- | --- |
| `autocad/autolisp/` | Automatizacion AutoLISP |
| `autocad/dotnet/` | Complemento .NET para AutoCAD |
| `autocad/dxf/` | Intercambio DXF (hoy cubierto por `packages/document_processing`) |
| `revit/addin/` | Complemento .NET para Revit |
| `sketchup/extension/` | Extension Ruby para SketchUp |

Ningun adaptador debe modificar planos originales: las propuestas se generan sobre copias de trabajo y requieren aprobacion explicita. Cada integracion debe documentar version objetivo, alcance y pruebas antes de agregar codigo.
