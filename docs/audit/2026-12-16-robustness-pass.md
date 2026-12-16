# Avance de auditoria - refuerzo de robustez y acceso local

**Fecha:** 2026-12-16
**Base de partida:** `7d85cae` (auditoria del 2026-12-15)
**Alcance:** backend, paquetes, frontend, pruebas, CI y documentacion. No se modificaron fixtures DXF, `data/`, `.env` ni secretos.

## 1. Resumen

En esta pasada se cerraron los riesgos operativos de mayor impacto de la auditoria del 2026-12-15 sin cambiar las reglas del dominio: la geometria sigue calculandose con codigo determinista, las unidades siguen viniendo de `$INSUNITS` y el asistente solo recibe resumenes verificados.

Resultado verificado: **71 pruebas backend aprobadas** (mas 1 opt-in de Ollama omitida), **14 pruebas frontend aprobadas**, `ruff check .`, `mypy .`, `tsc --noEmit` y `npm run build` en verde. Se agrego CI para repetir esta verificacion en cada push/PR.

## 2. Hallazgos atendidos

| ID | Hallazgo | Estado | Evidencia |
| --- | --- | --- | --- |
| P0-1 | Sin integracion continua | **Cerrado** | `.github/workflows/ci.yml`: backend (Python 3.13, pytest, Ruff, mypy) y frontend (Node 22, typecheck, Vitest, build) |
| P0-2 | Analisis DXF sincrono y sin limites | **Parcial** | Limites configurables de autointerseccion/superposicion con advertencias explicitas, limpieza de reportes parciales y validacion DXF por cabecera acotada; falta cola asincrona con polling |
| P0-3 | Sin control de acceso ni proteccion de red | **Cerrado para API local** | Bloqueo de clientes no loopback (403 `remote_not_allowed`), `ALLOW_REMOTE=true` explicito y `API_TOKEN` opcional (401 `unauthorized`); la UI integrada no envia token y se documenta como local |
| P0-4 | Sin respaldo ni restauracion | **Pendiente** | No se agregaron scripts de backup/restore en esta pasada |
| P1-1 | Actividad truncada sin paginacion | **Pendiente** | La UI sigue cargando las primeras 20 tareas/reportes |
| P1-2 | Chat pierde el hilo al recargar | **Cerrado** | Restauracion desde `/chat/history`, `conversation_id` en `localStorage` y boton "Nueva conversacion" |
| P1-3 | Contratos TypeScript manuales | **Pendiente** | Sin generacion desde OpenAPI |
| P1-4 | Sin E2E automatizado | **Pendiente** | Sin Playwright; se conserva validacion manual/opt-in |
| P1-5 | PostgreSQL no validado | **Pendiente** | Sin servicio Postgres en CI |
| P1-6 | Sin lint de frontend | **Pendiente** | Solo `tsc`; sin ESLint/Prettier |
| P1-7 | Observabilidad minima | **Cerrado** | `X-Request-ID` en respuestas y errores, log de acceso con duracion, `/health/live` y `/health/ready` con DB/storage |
| P1-8 | Crecimiento sin control | **Pendiente** | Sin politica de retencion/limpieza |
| P1-9 | Chat sin control de concurrencia | **Cerrado** | Semaforo (`AI_MAX_CONCURRENT_REQUESTS`), espera acotada (`AI_QUEUE_TIMEOUT_SECONDS`), 503 `ai_busy` y auditoria `assistant.chat_busy` |
| P1-10 | Accesibilidad no automatizada | **Parcial** | Pestanas con `aria-controls`, foco, flechas/Home/End y pruebas; falta auditoria axe |
| P2-10 | Sin error boundary en React | **Cerrado** | `ErrorBoundary` con recarga y copia de diagnostico; pruebas en Vitest |

Tambien se corrigieron dos defectos detectados durante la revision:

- `AI_PROVIDER=ollama` se rechazaba aunque el mensaje de error lo listaba como implementado; ahora se acepta como alias de `local`.
- Un fallo al escribir reportes podia dejar archivos parciales en `reports/` o `exports/`; ahora se eliminan al revertir la transaccion.

## 3. Cambios por capa

### Backend y paquetes

- `app/core/security.py`: utilidades de loopback, extraccion de token y comparacion en tiempo constante.
- `app/main.py`: middleware de acceso/trazabilidad y semaforo de chat; CORS por fuera del middleware.
- `app/core/handlers.py`: `request_id` en todas las respuestas de error.
- `app/api/health.py`: `/health/live` y `/health/ready` con comprobacion de base de datos y almacenamiento.
- `app/services/tasks.py`: `recover_interrupted_tasks` al iniciar.
- `packages/geometry/polyline.py` y `app/services/analysis.py`: limites de costo, linealizacion unica por contorno y advertencias trazables.
- `app/services/assistant.py`: semaforo, `ai_busy` y alias de proveedor.
- `app/services/validation.py` y `app/services/files.py`: lectura acotada para validar cabecera y limpieza de reportes parciales.
- `app/core/config.py` y `.env.example`: nuevas variables documentadas.

### Frontend

- `ChatPanel.tsx`: restauracion de historial por proyecto y nueva conversacion.
- `App.tsx`: pestanas ARIA con navegacion por teclado y `tabpanel` etiquetado.
- `ErrorBoundary.tsx` y `main.tsx`: fallback de render con diagnostico copiable.

### Pruebas y CI

- Nuevas pruebas backend de acceso, token, readiness, request ID, recuperacion de tareas, limites de geometria, alias de proveedor y `ai_busy`.
- Nuevas pruebas frontend de historial, nueva conversacion, teclado y error boundary.
- Workflow de CI para backend y frontend.

## 4. Verificacion ejecutada

| Comando | Resultado |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pytest -q` | 71 passed, 1 skipped (Ollama opt-in) |
| `.\.venv\Scripts\python.exe -m ruff check .` | All checks passed |
| `.\.venv\Scripts\python.exe -m mypy .` | Success: no issues found in 65 source files |
| `npm run typecheck` | Sin errores |
| `npm test` | 3 archivos, 14 pruebas aprobadas |
| `npm run build` | Build Vite correcto |

No se ejecuto la prueba real con Ollama ni un flujo manual completo en navegador con datos reales en esta pasada; la integracion cubierta es la de pruebas deterministas y build.

## 5. Siguientes pasos recomendados

1. **P0-2 completo:** convertir el analisis en tarea de fondo con estados `pending`/`running`/`completed` y polling desde la UI (las tablas ya existen).
2. **P0-4:** agregar `scripts/backup.ps1` y `scripts/restore.ps1`, con prueba de restauracion sobre `data/`.
3. **P1-1:** paginacion incremental de tareas y reportes con "cargar mas".
4. **P1-4 / P1-5:** E2E con Playwright y validacion de migraciones en PostgreSQL dentro de CI.
5. **P2-6:** visor 2D de solo lectura para revisar contornos y advertencias sin confiar solo en la tabla.
6. **Seguridad de red:** definir si la UI atendera equipos remotos; en ese caso agregar manejo de token en el cliente y descargas autenticadas.
