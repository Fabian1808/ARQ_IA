# Pruebas y fixtures

Este directorio contiene los recursos de prueba **transversales**. Las pruebas de la aplicacion backend viven junto al codigo, en `apps/backend/tests/`.

## Organizacion

| Ruta | Contenido |
| --- | --- |
| `apps/backend/tests/` | Pruebas pytest de API, servicios, geometria, reportes y asistente |
| `apps/frontend/src/test/` | Pruebas Vitest de UI y formateo |
| `apps/frontend/e2e/` | Flujo E2E Playwright contra build y servidor aislado |
| `tests/fixtures/dxf/` | Fixtures DXF deterministas FX-01..FX-10 |
| `tests/integration/` | Reservado para pruebas que crucen apps/paquetes (hoy sin casos, ver README) |
| `tests/regression/` | Reservado para regresion con planos reales anonimizados (hoy sin casos, ver README) |
| `tests/acceptance/` | Reservado para criterios de aceptacion del MVP (hoy sin casos, ver README) |

Las carpetas reservadas estan documentadas con un `README.md` que aclara que no son funcionalidad implementada.

## Reglas de los fixtures

- Se generan con `infrastructure/scripts/generate_dxf_fixtures.py`; no se editan a mano.
- Sus hashes SHA-256 estan referenciados en pruebas y documentacion. Cambiarlos exige aprobacion explicita y actualizar expectativas.
- `.gitattributes` marca `*.dxf -text` para que Git no convierta fin de linea y altere el hash.
- No se agregan planos reales de clientes. Si se necesita un caso nuevo, se sintetiza y se anonimiza.

## Comandos

```powershell
# Backend
.\.venv\Scripts\python.exe -m pytest -q

# Solo un archivo
.\.venv\Scripts\python.exe -m pytest apps/backend/tests/test_dxf_analysis.py -q

# Frontend
cd apps\frontend; npm test

# E2E (compila y usa servidor aislado)
cd apps\frontend; $env:ARQAI_E2E_CHANNEL="chrome"; npm run test:e2e

# Todo
.\scripts\check.ps1

# Todo + E2E
.\scripts\check.ps1 -WithE2E
```

## Politica

- Ninguna prueba se elimina o se relaja para ocultar un defecto.
- Todo bug corregido lleva una prueba que falla sin el arreglo.
- Las pruebas no escriben en `data/` real: usan `tmp_path` y las fixtures de `conftest.py`.
- La prueba real con Ollama es opt-in (`ARQAI_TEST_OLLAMA=1`) para no depender de un servicio externo.
- Los resultados esperados declaran tolerancia (`1e-6` geometrica por defecto).

Ver `docs/TEST_PLAN.md` para la matriz completa de casos y la validacion manual.
