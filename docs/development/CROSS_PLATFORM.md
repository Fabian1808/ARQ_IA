# macOS y Linux

El flujo principal de ARQ-AI esta validado en Windows 10/11 con PowerShell y CI usa runners Linux para backend y frontend. En macOS o Linux los comandos equivalentes son los siguientes; el proyecto no mantiene scripts `.sh` propios y la validacion local en esas plataformas es responsabilidad del usuario.

## Requisitos

Python 3.12 o superior (validado con 3.13), Node.js LTS con npm, Git y Chrome/Chromium solo si ejecuta Playwright localmente. Ollama es opcional para el asistente.

## Puesta en marcha

```bash
git clone <url-del-repositorio>
cd ARQ-AI
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
cp .env.example .env
# En .env usar SQLite local si no hay PostgreSQL:
# DATABASE_URL=sqlite:///./data/arqai_dev.db
alembic upgrade head
(cd apps/frontend && npm ci)
```

## Desarrollo

Dos terminales con el entorno virtual activado:

```bash
# Backend
uvicorn app.main:app --app-dir apps/backend --host 127.0.0.1 --port 8000 --reload

# Frontend
cd apps/frontend && npm run dev
```

Abrir `http://127.0.0.1:5173/`. Para usar la interfaz integrada en el backend:

```bash
cd apps/frontend && npm run build && cd ../..
uvicorn app.main:app --app-dir apps/backend --host 127.0.0.1 --port 8000
```

## Verificacion

```bash
python -m pytest -q
python -m ruff check .
python -m mypy .
cd apps/frontend
npm run lint
npm run format:check
npm run typecheck
npm test
npm run build
npm run test:e2e   # opcional; requiere navegador (npx playwright install chromium)
```

## Scripts multiplataforma

Estos scripts son Python puro y funcionan en Windows, macOS y Linux con el entorno virtual activado:

```bash
python scripts/demo_seed.py
python scripts/cleanup.py
python scripts/cleanup.py --apply --yes
python scripts/benchmark_dxf.py --sizes 1000,10000
python scripts/backup_restore.py backup
python scripts/backup_restore.py restore <respaldo.zip> --force
python scripts/e2e_server.py --port 8010
```

Los envoltorios `scripts/setup.ps1`, `dev.ps1`, `check.ps1`, `backup.ps1`, `restore.ps1` y `cleanup.ps1` son solo para Windows/PowerShell. En macOS/Linux ejecute los comandos manuales o los scripts Python equivalentes; la CI de GitHub Actions valida backend y frontend sobre `ubuntu-latest`.

## Notas

- El servidor sigue escuchando en `127.0.0.1` por defecto; no lo cambie a `0.0.0.0` sin `ALLOW_REMOTE` y `API_TOKEN`.
- En macOS el puerto `5000` lo usa AirPlay; el proyecto usa `8000`/`5173`/`8010`, sin conflicto.
- Si Playwright no encuentra navegador, instale Chromium con `cd apps/frontend && npx playwright install chromium` (en Linux pueden faltar dependencias del sistema: `npx playwright install --with-deps chromium`).
