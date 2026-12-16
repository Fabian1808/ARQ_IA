# ARQ-AI - Plan de pruebas (Fase 0)

**Version:** 0.1\
**Referencia:** `ARQ-AI_MASTER_PLAN.md` §9.4 y §21.

## 1. Estrategia

| Nivel | Alcance | Herramienta |
| --- | --- | --- |
| Unitarias | Area, perimetro, conversion de unidades, validacion de esquemas, extensiones, permisos, reportes | pytest |
| Integracion | API + base de datos, procesador DXF, almacenamiento, proveedor IA local | pytest + httpx |
| Regresion | Fixtures DXF de referencia con resultados esperados revisados manualmente | pytest + archivos en `tests/fixtures/` |
| Aceptacion | Criterios del MVP (Master Plan §21.4) | pytest/aceptacion |

Toda prueba debe declarar su resultado esperado con tolerancia numerica explicita. La tolerancia por defecto para comparaciones geometricas sera `1e-6` en unidades del dibujo, salvo indicacion contraria en la fixture.

## 2. Fixtures DXF de referencia

Los archivos se generaran de forma determinista con `ezdxf` (script versionado en `tests/fixtures/` o `infrastructure/scripts/`) durante la Fase 2. Cada fixture tendra resultado esperado revisado manualmente.

| ID | Fixture | Unidades (`$INSUNITS`) | Contenido | Resultado esperado (tolerancia 1e-6) |
| --- | --- | --- | --- | --- |
| FX-01 | `fx01_rect_closed_m.dxf` | Metros (6) | LWPOLYLINE rectangular cerrada de 5.00 x 4.00 m en capa `MUROS` | Valida; area = 20.00 m2; perimetro = 18.00 m; cerrada = true |
| FX-02 | `fx02_open_polyline_m.dxf` | Metros (6) | Polilinea abierta (4 vertices en L: (0,0)-(3,0)-(3,2)-(0,2)) | Abierta; area no calculable como contorno cerrado; se reporta advertencia de contorno abierto; longitud de segmentos = 10.00 m si se informa como dato auxiliar |
| FX-03 | `fx03_arc_bulge_m.dxf` | Metros (6) | Polilinea cerrada de 4.00 x 4.00 m con un lado sustituido por arco semicircular (bulge = 1, radio 2.00 m) hacia el exterior o interior segun se defina en el script | Valida; area y perimetro calculados con arco (se fijan valores exactos al crear la fixture); debe detectarse la presencia de bulge y no tratarse como cuerda |
| FX-04 | `fx04_self_intersecting_m.dxf` | Metros (6) | Polilinea cerrada en forma de corbata de boda (0,0)-(4,4)-(4,0)-(0,4) | Cerrada pero autointersectada; invalida para area util; se clasifica como observacion con evidencia; no se reporta area como valida |
| FX-05 | `fx05_nested_blocks_m.dxf` | Metros (6) | Bloque A (linea + circulo) insertado dentro del bloque B; dos inserciones de B en el layout | Inventario: 2 bloques definidos, 3 inserciones en total (1 en definicion B + 2 en modelo); se detecta anidamiento sin expandir erroneamente el conteo |
| FX-06 | `fx06_rect_closed_mm.dxf` | Milimetros (4) | LWPOLYLINE rectangular cerrada de 5000 x 4000 mm (equivalente a 5.00 x 4.00 m) | Unidades detectadas = mm; area = 20 000 000 mm2 (20.00 m2 tras conversion explicita); perimetro = 18 000 mm (18.00 m); no asumir metros |
| FX-07 | `fx07_open_and_closed_mxd.dxf` | Metros (6) | Una polilinea cerrada (2.00 x 3.00 m) y una abierta | detectadas = 2; validas = 1; advertencias/abiertas = 1; area valida = 6.00 m2; perimetro = 10.00 m |
| FX-08 | `fx08_duplicates_m.dxf` | Metros (6) | Dos LINE identicas superpuestas (mismos extremos) y dos polilineas cerradas identicas | Se reportan como posibles duplicados con evidencia (handles); no se elimina nada automaticamente |
| FX-09 | `fx09_texts_out_of_bounds_m.dxf` | Metros (6) | TEXT y MTEXT dentro y fuera de los limites del dibujo/extents | Todos los textos se extraen con posicion, capa y handle; los que estan fuera de limites se señalan como observacion, sin descartarlos |
| FX-10 | `fx10_overlapping_contours_m.dxf` | Metros (6) | Dos polilineas cerradas parcialmente superpuestas (p. ej. 4x4 m y 4x4 m desplazada 2 m en X) | Ambas cerradas; se detecta superposicion como geometria sospechosa; no se fusionan ni se suman areas automaticamente |

Notas sobre fixtures:

- FX-03: los valores exactos de area/perimetro con arco se calcularan manualmente en la Fase 2 (rectangulo 4x4 con lado curvo: area = 16 +/- area del segmento circular; perimetro = 3 lados rectos + longitud del arco) y se documentaran en la prueba.
- Los nombres, capas y handles exactos pueden ajustarse al generar los archivos; los resultados esperados deben quedar congelados junto a la fixture.
- Los dibujos en milimetros y metros son casos obligatorios del Master Plan §9.4.

## 3. Pruebas unitarias minimas de la Fase 1-2

- `settings` y `/health` responden con estructura esperada.
- Creacion/listado/consulta de proyecto; UUID y fechas UTC.
- Carga segura: extension no permitida rechazada, archivo corrupto rechazado, limite de tamano aplicado, path traversal rechazado.
- SHA-256 estable; original intacto tras analisis; copia en `working/` creada.
- Polilinea rectangular cerrada en metros y milimetros (FX-01, FX-06).
- Polilinea abierta (FX-02, FX-07).
- Polilinea con arco/bulge (FX-03).
- Autointerseccion (FX-04).
- Bloques anidados (FX-05).
- Duplicados (FX-08).
- Textos fuera de limites (FX-09).
- Contornos superpuestos (FX-10).
- Exportacion CSV y Excel legibles con fuente, unidad y advertencias.
- Reporte con hash y version del archivo.

## 4. Ejecucion

```powershell
.\.venv\Scripts\Activate.ps1
pytest
ruff check .
mypy .
```

Cada cambio de codigo debe volver a ejecutar la bateria completa de pruebas (Master Plan §21.3).
