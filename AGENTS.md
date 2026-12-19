# AGENTS.md

Guia operativa para agentes de IA y colaboradores que trabajen en ARQ-AI. Si eres nuevo, lee tambien `README.md` y `docs/INDEX.md`.

## Que es este proyecto

Prototipo local-first de asistente tecnico de Arquitectura: analiza planos DXF, calcula geometria de forma determinista, genera reportes y responde preguntas con un resumen verificado usando un modelo local (Ollama). No certifica normativa, no aprueba expedientes y no modifica planos originales.

## Reglas que nunca se rompen

1. **La geometria la calcula el codigo**, no el modelo.
2. **Las unidades salen de `$INSUNITS`.** Nunca asumir metros.
3. **Los originales no se tocan.** Analisis sobre `data/projects/<id>/working/`.
4. **El chat solo recibe resumenes** (`tasks.result`, `reports.metadata`), nunca el DXF.
5. **Toda salida cita fuente, hash, unidades, metodo, tolerancia y advertencias.**
6. **Un contorno cerrado no es un ambiente** ni un area util.
7. **No secretos, planos reales ni `data/` en Git.**
8. **Sin placeholders que simulen funcionalidad.**
9. Responde y documenta en espanol; el codigo y sus identificadores en ingles cuando el contexto lo requiera.

## Comandos

```powershell
.\scripts\setup.ps1                  # entorno, dependencias, .env, migraciones
.\scripts\dev.ps1                    # backend 8000 + Vite 5173
.\scripts\check.ps1                  # pytest, ruff, mypy, typecheck, vitest, build
.\scripts\check.ps1 -WithE2E         # agrega Playwright E2E (requiere navegador)
.\scripts\backup.ps1                  # respaldo verificable de data/ en backups/
.\scripts\restore.ps1 <ruta.zip> -Force  # restauracion con respaldo previo
.\scripts\cleanup.ps1                # simulacion de limpieza de analisis antiguos
.\scripts\cleanup.ps1 -Apply         # limpieza con confirmacion CONFIRMAR
.\.venv\Scripts\python.exe scripts\demo_seed.py   # proyecto demo con FX-01
```

Manual:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m mypy .
cd apps\frontend; npm run typecheck; npm test; npm run build
```

Servicios locales:

- API: `http://127.0.0.1:8000/api/v1` (salud en `/health`, docs en `/docs`).
- UI de desarrollo: `http://127.0.0.1:5173/` (Vite).
- UI integrada: `http://127.0.0.1:8000/app/` (build en `apps/frontend/dist`).
- Ollama: `http://127.0.0.1:11434`, modelo por defecto `qwen3.5:4b`. Requiere `ollama serve`.

## Donde esta cada cosa

- `apps/backend/app/`: API FastAPI (routers, servicios, esquemas, modelos, core).
- `packages/`: logica reutilizable (geometria, DXF, reportes, IA, dominio, contratos).
- `apps/frontend/src/`: React 19 + TypeScript + Vite.
- `infrastructure/database/migrations/`: Alembic (`0001` a `0003`).
- `tests/fixtures/dxf/`: fixtures FX-01..FX-10 con hashes congelados.
- `docs/`: arquitectura, API, decisiones, desarrollo, auditoria.
- `data/`: datos locales de ejecucion, ignorados por Git.

## Skills del proyecto

- `arqai-project`: flujo general, mapa, comandos y checklist.
- `arqai-dxf-geometry`: cambios de DXF, geometria, unidades, fixtures y reportes.
- `arqai-frontend`: cambios de UI, cliente API y pruebas.

Carga la skill del area antes de tocar codigo de esa capa.

## Como trabajar

1. Identifica la capa y lee el ADR o doc relevante.
2. Haz el cambio minimo; no reescribas areas no relacionadas.
3. Agrega o ajusta pruebas que fallen sin el cambio.
4. Ejecuta `.\scripts\check.ps1`.
5. Actualiza `CHANGELOG.md`, el doc del area y, si cambia una decision, un ADR.
6. Commit en espanol con Conventional Commits (`feat`, `fix`, `docs`, `test`, `refactor`, `chore`).

## Verificacion minima antes de entregar

- [ ] `pytest` en verde (actualmente 145 pruebas + 2 opt-in: Ollama y PostgreSQL).
- [ ] `ruff` y `mypy` sin errores.
- [ ] `tsc`, ESLint, Prettier, Vitest (27 pruebas) y build de Vite con presupuesto de bundle en verde.
- [ ] E2E Playwright en verde si tocaste UI o flujos criticos (`.\scripts\check.ps1 -WithE2E`), incluida la auditoria axe WCAG 2.1 A/AA.
- [ ] Flujo manual probado si tocaste UI, IA o reportes.
- [ ] Documentacion y changelog actualizados.
- [ ] Sin cambios en fixtures, `data/`, `.env` ni secretos.

## Errores frecuentes

- Editar `tests/fixtures/dxf/*.dxf` o regenerarlos sin aprobacion: rompe hashes y expectativas.
- Asumir metros o convertir unidades "a ojo".
- Llamar `fetch` desde un componente en vez de `api.ts`.
- Usar `TestClient.app.state`: en pruebas existe el helper `get_state(client)`.
- Escribir `Query(...)` directo en la firma: Ruff B008 exige `Annotated[..., Query()]`.
- Dejar el backend en `0.0.0.0`: por defecto es local (`127.0.0.1`).
- Enviar el DXF o rutas absolutas al modelo.
