# ADR-0016: Benchmark sintetico de DXF y geometria

- **Estado:** Aceptado
- **Fecha:** 2026-12-17
- **Responsable:** Propietario del proyecto ARQ-AI
- **Referencias:** `docs/audit/2026-12-15-product-and-engineering-audit.md` (P2-13), `docs/development/BENCHMARKS.md`

## Contexto

No existian mediciones reproducibles de rendimiento para planos grandes. La auditoria P2-13 recomienda un benchmark con 10k y 100k entidades y tiempos objetivo para detectar regresiones antes de que el uso real las vuelva incidentes. Los fixtures FX-01..FX-10 son pequenos y no deben modificarse ni usarse como carga.

## Decision

1. **Script determinista.** `scripts/benchmark_dxf.py` genera DXFs sinteticos en un directorio temporal (o `--keep-dir`), con rectangulos cerrados en metros, y mide por separado la lectura (`read_dxf_inventory`) y la geometria (`analyze_contour`). Nunca toca `tests/fixtures/` ni `data/`.
2. **Salida legible y JSON.** Por defecto imprime una tabla; `--json` devuelve la lista de resultados para comparar entre ejecuciones. `--sizes` acepta cualquier lista de enteros positivos (por defecto `1000,10000`).
3. **Objetivos documentados.** `docs/development/BENCHMARKS.md` fija cotas superiores amplias (10k <= 15 s, 100k <= 180 s) y registra los resultados de referencia del 2026-12-17 (1.05 s para 10k y 11.3 s para 100k).
4. **Pruebas.** `apps/backend/tests/test_benchmark.py` valida generacion, metricas, salida JSON y validacion de argumentos con tamanos pequenos.

## Consecuencias

- **Positivas:** medicion reproducible sin dependencias externas; permite comparar cambios de geometria o de lectura; los objetivos quedan versionados en el repositorio.
- **Negativas y limites:** el benchmark no mide base de datos, reportes, HTTP ni chequeos de autointerseccion/superposicion; usa rectangulos simples sin arcos ni textos. Para una medicion completa de la API se puede complementar con `scripts/demo_seed.py` sobre un DXF sintetico grande.
- **Compatibilidad:** solo agrega script, pruebas y documentacion.
