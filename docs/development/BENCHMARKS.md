# Benchmarks de rendimiento DXF y geometria

Este documento registra como medir el rendimiento determinista de ARQ-AI con planos sinteticos y los objetivos acordados (auditoria P2-13, ADR-0016).

## Comando

```powershell
.\.venv\Scripts\python.exe scripts\benchmark_dxf.py
.\.venv\Scripts\python.exe scripts\benchmark_dxf.py --sizes 1000,10000,100000
.\.venv\Scripts\python.exe scripts\benchmark_dxf.py --sizes 10000 --json
.\.venv\Scripts\python.exe scripts\benchmark_dxf.py --sizes 10000 --keep-dir C:\temp\arqai-bench
```

El script:

1. Genera en un directorio temporal (o en `--keep-dir`) un DXF ASCII R2010 en metros (`$INSUNITS=6`) con rectangulos cerrados de 2 x 2 m en una grilla, sin tocar fixtures ni `data/`.
2. Mide `read_dxf_inventory` (lectura e inventario con `ezdxf`) y `analyze_contour` para cada polilinea (area, perimetro, validacion).
3. Informa entidades, bytes, milisegundos de lectura, geometria y total, contornos, vertices, vertices/segundo y contornos/segundo.

No sustituye una prueba de carga de la API completa: no incluye base de datos, generacion de reportes JSON/CSV/XLSX, HTTP ni el chequeo O(n^2) de autointerseccion o superposiciones (que ya tiene limites configurables documentados en `docs/api/API.md`).

## Objetivos

Sobre un equipo de desarrollo con SSD (sin virtualizacion pesada):

| Entidades | Tamano aproximado | Tiempo total objetivo |
| --- | --- | --- |
| 1 000 | ~0.2 MB | <= 2 s |
| 10 000 | ~2 MB | <= 15 s |
| 100 000 | ~20 MB | <= 180 s |

Los objetivos son cotas superiores amplias para detectar regresiones graves; no son promesas de rendimiento en cualquier hardware.

## Resultados de referencia (2026-12-17)

Windows, Python 3.13, `ezdxf` 1.4, SSD local, contornos rectangulares cerrados:

| Entidades | Bytes | Lectura (ms) | Geometria (ms) | Total (ms) | Vertices/s |
| --- | --- | --- | --- | --- | --- |
| 1 000 | 205 368 | 104.73 | 4.81 | 109.54 | 36 517 |
| 10 000 | 1 954 621 | 1 004.42 | 45.95 | 1 050.37 | 38 082 |
| 100 000 | 19 655 052 | 10 812.84 | 521.82 | 11 334.67 | 35 290 |

La lectura DXF domina el tiempo (mas del 90 %); la geometria por contorno crece de forma lineal. Los tres tamanos cumplen los objetivos con amplio margen.

## Pruebas automatizadas

`apps/backend/tests/test_benchmark.py` valida la generacion sintetica, las metricas basicas (50 contornos, 200 vertices, todos validos), la salida JSON de la CLI y el rechazo de tamanos no positivos. Las pruebas usan tamanos pequenos para no alargar `pytest`.
