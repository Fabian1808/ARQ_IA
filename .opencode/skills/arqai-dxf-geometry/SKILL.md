---
name: ARQ-AI DXF and Geometry
description: Reglas, checklist y pruebas para cambios de lectura DXF, geometria determinista, unidades, fixtures y reportes de ARQ-AI.
---

# ARQ-AI: DXF, geometria y reportes

Usa esta skill cuando modifiques `packages/geometry`, `packages/document_processing`, `packages/reporting` o `apps/backend/app/services/analysis.py`.

## 1. Principio rector

La geometria es determinista. El LLM no calcula, no corrige ni completa datos. Si un dato no esta en el DXF, se reporta como desconocido.

## 2. Reglas duras

### Unidades

- Se leen de `$INSUNITS` (`units_code`). Codigo 0 o desconocido => `unitless`, `units_known=false` y advertencia.
- Nunca se asume "metros" ni se aplica un factor de escala inventado.
- Las areas/perimetros se publican en unidades del dibujo; la conversion a m²/m solo cuando la unidad es conocida.
- La UI muestra `u` cuando no hay unidad, nunca `m`.

### Calculo

- Tolerancia geometrica por defecto: `1e-6` en unidades del dibujo.
- Polilineas con bulge: `bulge = tan(theta/4)`; el area del segmento circular se suma con signo al shoelace.
- Arcos se linealizan a 5° solo para perimetro/longitud; no para decision de cierre.
- Un contorno abierto no tiene area valida: se marca `open` y no se "cierra" por conveniencia.
- Autointerseccion => `invalid`; no se repara sin autorizacion explicita.
- No se fusionan contornos, no se anidan huecos, no se interpretan ambientes ni areas utiles.
- Duplicados: firma canonica (tipo, cierre, vertices redondeados) + comparacion de conjuntos; no se eliminan automaticamente, solo se reportan.

### Inventario

- Entidades, capas, textos, bloques/inserciones y cotas se cuentan desde el modelo.
- Una capa referenciada por una entidad pero ausente de la tabla `LAYER` es valida: se reporta con `defined_in_table=false` y sin color/linetype inventados.
- Las cotas no se convierten en medidas confiables sin unidad y referencia.

### Archivos

- `originals/` es solo lectura. El analisis trabaja sobre `working/`.
- Se valida extension `.dxf`, tamano y hash SHA-256 antes de procesar.
- Toda salida cita archivo, hash, version DXF, unidades, tolerancia y advertencias.

## 3. Flujo para cambiar una regla

1. Reproduce el caso con un fixture existente o crea uno nuevo en `tests/fixtures/dxf/` mediante `infrastructure/scripts/generate_dxf_fixtures.py`.
2. Escribe primero la prueba que falla (unitaria en `apps/backend/tests/test_geometry.py` o integracion en `test_dxf_analysis.py`).
3. Implementa el cambio minimo en `packages/`.
4. Congela el resultado esperado con tolerancia explicita (`pytest.approx` o comparacion con `1e-6`).
5. Si el cambio altera fixtures existentes: **detente y pide aprobacion**. Los hashes y resultados estan referenciados en docs y pruebas.
6. Actualiza `docs/TEST_PLAN.md`, `docs/architecture/ARCHITECTURE.md` o el ADR-0003 si cambia una convencion.
7. Ejecuta `.\scripts\check.ps1` y una prueba manual con FX-01.

## 4. Fixtures de referencia

- Ubicacion: `tests/fixtures/dxf/fx01..fx10*.dxf`.
- Generador determinista: `infrastructure/scripts/generate_dxf_fixtures.py`.
- Cada fixture tiene resultado esperado revisado y congelado en las pruebas.
- No edites un DXF a mano ni lo reemplaces por un plano real: usa el generador y documenta el caso.
- Casos cubiertos: rectangulo cerrado, polilineas abiertas, autointerseccion, duplicados, arcos/bulges, capas, textos, bloques y unidades desconocidas.

## 5. Depuracion rapida

```powershell
# Ver estructura basica de un DXF con ezdxf
.\.venv\Scripts\python.exe -c "import ezdxf; d=ezdxf.readfile(r'tests/fixtures/dxf/fx01_rect_closed_m.dxf'); print(d.dxfversion, d.header.get('$INSUNITS')); print([l.dxf.name for l in d.layers]); print([(e.dxftype(), e.dxf.layer) for e in d.modelspace()])"

# Pruebas de geometria
.\.venv\Scripts\python.exe -m pytest apps/backend/tests/test_geometry.py -q

# Analisis y reportes
.\.venv\Scripts\python.exe -m pytest apps/backend/tests/test_dxf_analysis.py -q
```

## 6. Checklist de entrega

- [ ] Unidades desde `$INSUNITS`, sin suposiciones.
- [ ] Tolerancia y metodo documentados en la respuesta.
- [ ] Casos abierto/invalido/duplicado cubiertos.
- [ ] Ningun original modificado; rutas confinadas al proyecto.
- [ ] Fixture y hash intactos, o aprobacion registrada.
- [ ] Pruebas unitarias + integracion en verde.
- [ ] Reporte JSON/CSV/XLSX coherente con la UI.
- [ ] Docs/ADR/changelog actualizados.
