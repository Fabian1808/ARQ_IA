# ARQ-AI

Asistente tecnico y educativo de Arquitectura que conecta herramientas de inteligencia artificial con flujos de trabajo CAD, BIM y modelado 3D (AutoCAD/DXF, Revit, SketchUp), con enfasis en planos arquitectonicos 2D, instalaciones electricas y sanitarias (Peru).

> **Aviso:** ARQ-AI no sustituye el criterio de arquitectos, ingenieros ni docentes. No aprueba expedientes, no certifica cumplimiento normativo y no dimensiona instalaciones o elementos estructurales sin datos, metodos de calculo y revision profesional.

## Principios no negociables

- La geometria se calcula con codigo determinista, no se adivina con un LLM.
- La IA no inventa cotas, escalas, niveles, materiales ni especificaciones.
- Los archivos originales nunca se sobrescriben automaticamente.
- Toda escritura se hace sobre una copia de trabajo, con previsualizacion y autorizacion.
- Todo resultado indica archivo de origen, version, unidades y metodo.
- La normativa siempre lleva fuente, edicion, fecha y ambito de aplicacion.
- Los hallazgos son observaciones, no certificaciones.
- Local-first por defecto: nada confidencial sale a servicios externos sin autorizacion.

## Estado del proyecto

| Fase | Estado |
| --- | --- |
| 0. Requisitos y entorno | Completada |
| 1. Backend e IA | Completada: Dias 3-10 (API, proyectos, archivos, analisis DXF, geometria, reportes, asistente IA local e interfaz web) |
| 2. CAD/DXF | En curso: inventario, geometria determinista y reportes completados; pendiente ampliacion de regresion |
| 3. AutoLISP | Pendiente |
| 4. Revit | Pendiente |
| 5. SketchUp | Pendiente |
| 6. MEP | Pendiente |
| 7. RAG y normativa | Pendiente |
| 8. Integracion y calidad | Pendiente |

## Documentacion

- [`ARQ-AI_MASTER_PLAN.md`](ARQ-AI_MASTER_PLAN.md) - Plan maestro (documento rector).
- [`REQUIREMENTS.md`](REQUIREMENTS.md) - Requisitos funcionales y casos de uso P0.
- [`docs/architecture/ARCHITECTURE.md`](docs/architecture/ARCHITECTURE.md) - Diseño tecnico inicial.
- [`docs/api/API.md`](docs/api/API.md) - Endpoints y contratos HTTP.
- [`docs/DATA_MODEL.md`](docs/DATA_MODEL.md) - Modelo de datos implementado.
- [`docs/development/ENVIRONMENT.md`](docs/development/ENVIRONMENT.md) - Registro del entorno y versiones detectadas.
- [`docs/development/FRONTEND.md`](docs/development/FRONTEND.md) - Interfaz web: estructura, flujo y pruebas.
- [`docs/decisions/`](docs/decisions/) - Registro de decisiones de arquitectura (ADR).
- [`docs/TEST_PLAN.md`](docs/TEST_PLAN.md) - Estrategia de pruebas y fixtures DXF de referencia.
- [`CHANGELOG.md`](CHANGELOG.md) - Historial de cambios.

## Estructura del repositorio

```text
apps/backend/         Backend FastAPI (en construccion por fases)
apps/frontend/        Interfaz web React 19 + TypeScript + Vite
packages/             Paquetes reutilizables: dominio, contratos, geometria, documentos, reportes, IA
agents/               Especificacion/implementacion de agentes por dominio
integrations/         Adaptadores AutoCAD/DXF, Revit y SketchUp
infrastructure/       Docker, base de datos y scripts de soporte
knowledge/            Biblioteca documental (incoming, processed, metadata)
data/                 Datos de proyectos (ignorado por Git, solo .gitkeep)
tests/                Fixtures, integracion, regresion y aceptacion
docs/                 Arquitectura, ADR, API, guia de usuario y desarrollo
```

## Inicio rapido (entorno de desarrollo)

Requisitos: Python >= 3.12, Node.js LTS, Git. PostgreSQL y Docker son opcionales por ahora (ver `docs/development/ENVIRONMENT.md`).

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
Copy-Item .env.example .env   # completar valores locales; .env no se versiona
```

Sin PostgreSQL/Docker instalados, en `.env` usar la alternativa local:

```dotenv
DATABASE_URL=sqlite:///./data/arqai_dev.db
```

Aplicar migraciones y levantar el backend:

```powershell
alembic upgrade head
uvicorn app.main:app --app-dir apps/backend --host 127.0.0.1 --port 8000 --reload
```

Para el asistente IA local, iniciar Ollama y verificar el modelo configurado:

```powershell
ollama serve
ollama pull qwen3.5:4b   # o ajustar OLLAMA_MODEL a un modelo ya instalado
```

### Interfaz web

En otra terminal, instalar dependencias y iniciar Vite (proxy directo al backend en `127.0.0.1:8000`):

```powershell
cd apps/frontend
npm install
npm run dev
```

Abrir `http://127.0.0.1:5173/`. Para servir la interfaz desde el propio backend:

```powershell
cd apps/frontend
npm run build          # genera apps/frontend/dist
cd ../..
uvicorn app.main:app --app-dir apps/backend --host 127.0.0.1 --port 8000
```

El backend monta el build en `http://127.0.0.1:8000/app/` (la raiz redirige alli). El build usa el mismo origen para la API, sin CORS ni puertos fijos.

- Salud: `GET http://127.0.0.1:8000/api/v1/health`
- Estado de IA: `GET http://127.0.0.1:8000/api/v1/ai/status`
- Documentacion interactiva: `http://127.0.0.1:8000/docs`
- Backend: `pytest`, `ruff check .`, `mypy .`
- Frontend: `npm run typecheck`, `npm test`, `npm run build`

El prototipo del Dia 10 ya permite crear proyectos, cargar y analizar DXF, revisar areas/perimetros/advertencias/inventario, descargar reportes JSON/CSV/XLSX y conversar con el asistente local (ver `CHANGELOG.md` y `docs/development/FRONTEND.md`).

## Convenciones

- Carpetas y modulos en `snake_case`; clases en `PascalCase`; constantes en `UPPER_SNAKE_CASE`.
- Tipado estatico en funciones publicas; docstrings consistentes.
- Sin secretos ni planos privados en el repositorio.
- Cada etapa entrega codigo ejecutable, pruebas y documentacion; no se crean modulos vacios para aparentar avance.
