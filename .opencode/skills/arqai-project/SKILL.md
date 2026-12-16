---
name: ARQ-AI Project Workflow
description: Orientacion para contribuir en ARQ-AI: arquitectura, comandos, invariantes, verificacion, documentacion y convenciones de entrega.
---

# ARQ-AI: flujo de trabajo del proyecto

Usa esta skill cuando vayas a agregar funcionalidad, corregir un defecto o revisar el repositorio ARQ-AI. Complementa a `AGENTS.md` y a `docs/INDEX.md`.

## 1. Lectura minima (5 minutos)

1. `README.md`: proposito, estado y aviso de alcance.
2. `AGENTS.md`: reglas para agentes y colaboradores.
3. `docs/architecture/ARCHITECTURE.md`: capas y decisiones vigentes.
4. ADRs relevantes en `docs/decisions/` (0001 monolito local, 0002 SQLite, 0003 geometria, 0004 IA local, 0005 interfaz web).
5. La skill especifica del area: `arqai-dxf-geometry` o `arqai-frontend`.

## 2. Mapa de responsabilidades

| Ruta | Responsabilidad | No debe contener |
| --- | --- | --- |
| `apps/backend/app/api/` | Routers FastAPI, contratos HTTP, dependencias | Geometria o calculos |
| `apps/backend/app/services/` | Casos de uso, orquestacion, auditoria | SQL crudo duplicado |
| `apps/backend/app/schemas/` | Contratos Pydantic de entrada/salida | Reglas de negocio |
| `apps/backend/app/models/` | Modelos SQLAlchemy | Logica de presentacion |
| `packages/geometry/` | Calculo determinista (areas, perimetros, validaciones) | Llamadas a IA o HTTP |
| `packages/document_processing/` | Lectura DXF y extraccion de inventario | Decisiones de reporte |
| `packages/reporting/` | Exportacion JSON/CSV/XLSX | Lectura de archivos originales |
| `packages/ai/` | Contrato de proveedor y adaptador Ollama | Contexto de negocio |
| `apps/frontend/src/` | Presentacion y estado de UI | Geometrica o reglas normativas |
| `infrastructure/` | Migraciones Alembic y scripts de soporte | Codigo de aplicacion |
| `tests/` | Fixtures y pruebas transversales | Datos privados reales |

Flujo de una peticion: router -> servicio -> paquete de dominio -> base de datos/almacenamiento. La respuesta siempre incluye fuente, hash, unidades, metodo y advertencias cuando aplica.

## 3. Invariantes que no se negocian

- La geometria se calcula con codigo; el LLM nunca calcula ni completa cotas, escalas, materiales o unidades.
- Las unidades se leen de `$INSUNITS`. Si no se conocen, se reporta `unitless`; jamas se asume "metros".
- Los originales viven en `data/projects/<id>/originals/` y no se modifican. El analisis lee la copia en `working/`.
- Un contorno cerrado no es un ambiente: no se infiere area util, huecos, espesores ni cumplimiento normativo.
- Los resultados son observaciones; no son certificaciones ni aprobaciones.
- El chat recibe solo resumenes verificados (`tasks.result`, `reports.metadata`), nunca el DXF ni rutas locales.
- Nada de datos privados, planos reales, `.env` ni `data/` en Git.
- Sin modulos vacios que simulen avance. Si una carpeta es andamiaje, se documenta como tal.

## 4. Comandos del dia a dia

```powershell
# Preparar entorno (una vez)
.\scripts\setup.ps1

# Backend + frontend en desarrollo
.\scripts\dev.ps1

# Verificar TODO antes de entregar
.\scripts\check.ps1

# Respaldo verificable de data/ (la restauracion exige detener el backend)
.\scripts\backup.ps1
.\scripts\restore.ps1 backups\arqai-backup-AAAAMMDD-HHMMSS.zip -Force

# Sembrar un proyecto de demostracion con FX-01
.\.venv\Scripts\python.exe scripts\demo_seed.py
```

Comandos manuales equivalentes:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m mypy .
cd apps\frontend; npm run typecheck; npm test; npm run build
```

## 5. Como agregar algo

### Endpoint nuevo

1. Define el contrato en `app/schemas/` (Pydantic, `ConfigDict`, fechas UTC).
2. Implementa el caso de uso en `app/services/`; si hay calculo, va en `packages/`.
3. Crea el router en `app/api/` y registralo en `app/api/router.py`.
4. Agrega prueba de integracion en `apps/backend/tests/` (camino feliz + error + alcance por proyecto).
5. Documenta en `docs/api/API.md` y actualiza `CHANGELOG.md`.

### Regla geometrica o DXF

Sigue la skill `arqai-dxf-geometry`. Todo cambio necesita prueba unitaria y, si altera un fixture, aprobacion explicita antes de regenerarlo.

### Pantalla o componente

Sigue la skill `arqai-frontend`. Tipos en `types.ts`, llamadas en `api.ts`, estado en `App.tsx`, presentacion en `components/`, prueba con `installFetchMock`.

### Migracion

1. Cambia el modelo SQLAlchemy.
2. `alembic revision --autogenerate -m "descripcion"`.
3. Revisa el archivo generado (no aceptes `drop` accidentales).
4. `alembic upgrade head` y prueba con base limpia.
5. Actualiza `docs/DATA_MODEL.md`.

## 6. Verificacion y entrega

Antes de decir que algo esta listo:

- `.\scripts\check.ps1` en verde (backend + frontend).
- Prueba manual del flujo tocado, si hay UI o IA involucrada.
- Documentacion actualizada: `CHANGELOG.md`, docs del area y, si cambia una decision, un ADR.
- Mensaje de commit en espanol, estilo Conventional Commits: `feat(web): ...`, `fix(dxf): ...`, `docs: ...`.

Checklist de "terminado":

- [ ] Codigo ejecutable, sin `TODO` que oculte una funcionalidad incompleta.
- [ ] Pruebas nuevas o actualizadas; ninguna se elimina para "hacer pasar" la suite.
- [ ] Ruff y mypy limpios; TypeScript estricto sin `any` nuevo.
- [ ] Sin secretos ni datos privados.
- [ ] Resultado con fuente, unidades, metodo, tolerancia y advertencias.
- [ ] Documentacion y changelog.

## 7. Errores comunes en este repositorio

- Hardcodear `http://127.0.0.1:8000` en la UI: usa `API_BASE` de `api.ts`.
- Asumir metros o convertir "a ojo": usa `UnitInfo` y `units_known`.
- Usar `TestClient.app.state`: las pruebas usan el helper `get_state(client)`.
- Declarar `Query(...)` como valor por defecto: Ruff B008 exige `Annotated[..., Query()]`.
- Tocar `tests/fixtures/dxf/*.dxf`: sus hashes estan congelados en pruebas y documentacion.
- Enviar el DXF al modelo o leer archivos desde el frontend: el contexto se construye en el backend.
- Escribir en `data/` desde pruebas: usa `tmp_path` y la fixture `client`.
