# Integraciones CAD/BIM

Adaptadores de escritorio para Windows (solo lectura por defecto, sin modificar originales):

| Subcarpeta | Estado | Que incluye |
| --- | --- | --- |
| `autocad/autolisp/` | Base implementada (no probada en AutoCAD real) | `arqai_tools.lsp` con 8 comandos (`ARQ-INFO`, `ARQ-LAYERS`, `ARQ-AREAS`, `ARQ-ROOMS`, `ARQ-OPEN`, `ARQ-DUP`, `ARQ-EXPORT`, `ARQ-REPORT`) y [guia de carga](autocad/autolisp/README.md) |
| `autocad/dotnet/` | Reservado (fase futura) | Complemento .NET para AutoCAD |
| `autocad/dxf/` | Cubierto por `packages/document_processing` | Lectura DXF determinista sin AutoCAD abierto |
| `revit/addin/` | Base implementada (no compilada en Revit real) | Complemento C# `TransactionMode.ReadOnly` para habitaciones, puertas, ventanas, parametros vacios y exportacion JSON/CSV; [guia de compilacion](revit/addin/README.md) |
| `sketchup/extension/` | Base implementada (no probada en SketchUp real) | Extension Ruby (`SketchupExtension`) con menu ARQ-AI, panel `HtmlDialog`, seleccion, grupos/componentes, dimensiones, exportacion JSON/CSV y copias repetitivas con `Ctrl+Z`; [guia](sketchup/extension/README.md) |

Para empaquetar la extension de SketchUp en un `.rbz` instalable: `python scripts/package_sketchup.py`.

Ningun adaptador debe modificar planos o modelos originales: las inspecciones son de solo lectura y toda operacion de escritura (como `ArrayTool` en SketchUp) exige confirmacion y permite deshacer.
