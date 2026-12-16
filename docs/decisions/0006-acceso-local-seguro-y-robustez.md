# ADR-0006: acceso local seguro, observabilidad y limites de robustez

- **Estado:** Aceptado
- **Fecha:** 2026-12-16
- **Responsable:** Propietario del proyecto ARQ-AI
- **Referencias:** `docs/audit/2026-12-15-product-and-engineering-audit.md` (P0-1, P0-2, P0-3, P0-4, P1-1, P1-7, P1-9, P1-10, P2-10)

## Contexto

La auditoria del 2026-12-15 identifico que el prototipo funcionaba de extremo a extremo, pero tenia brechas operativas: la API aceptaba clientes de cualquier interfaz aunque la intencion fuera local-first, no habia trazabilidad por peticion, `/health` no comprobaba dependencias, las tareas podian quedar colgadas tras un reinicio, los chequeos geometricos O(n^2) no tenian limite y la interfaz perdia el hilo de chat al recargar y podia quedar en blanco ante un error de render.

## Decision

1. **Acceso local por defecto.** Un middleware de `app/main.py` rechaza con 403 `remote_not_allowed` a los clientes que no sean loopback (`127.0.0.1` / `::1`) o `testclient`. La exposicion en red requiere `ALLOW_REMOTE=true`. Si `API_TOKEN` esta definido, las rutas `/api/v1` (excepto `/api/v1/health*`) exigen `X-API-Token` o `Authorization: Bearer` comparado en tiempo constante. CORS envuelve este middleware para que los errores 401/403 tambien lleguen al navegador.
2. **Trazabilidad y salud real.** Cada peticion recibe o conserva `X-Request-ID`, se devuelve en la respuesta, se incluye como `request_id` en el sobre de error y se registra con metodo, ruta, estado, duracion y host del cliente. `/api/v1/health/live` no toca dependencias; `/api/v1/health/ready` comprueba `SELECT 1` en la base de datos y escritura temporal en `storage_root`, respondiendo 503 si algo falla.
3. **Recuperacion al arrancar.** Las tareas `pending`/`running` que quedaron de un proceso interrumpido se marcan como `failed` con error `interrupted`; sus `task_runs` se cierran y se audita `task.interrupted`.
4. **Limites deterministas con advertencia.** El motor geometrico sigue siendo exacto dentro de la tolerancia `1e-6`, pero omite el chequeo O(n^2) de autointerseccion por encima de `max_self_intersection_edges` y el servicio omite la comparacion de superposiciones por encima de los limites configurados. En ambos casos el resultado parcial se conserva y se emite una advertencia explicita (`self_intersection_check_skipped` u `overlap_check_skipped`) con los limites aplicados. Nunca se descarta un area valida en silencio. La linealizacion de contornos se calcula una vez por contorno.
5. **Concurrencia del asistente.** Un semaforo por aplicacion limita las llamadas simultaneas al modelo (`AI_MAX_CONCURRENT_REQUESTS`). Si no hay una ranura disponible dentro de `AI_QUEUE_TIMEOUT_SECONDS`, se devuelve 503 con `details.code = "ai_busy"` y se audita `assistant.chat_busy`. `AI_PROVIDER=ollama` se acepta como alias de `local`.
6. **Frontend resiliente.** El chat recupera el ultimo hilo del proyecto desde `/chat/history`, guarda solo el `conversation_id` activo en `localStorage` y ofrece "Nueva conversacion". Las pestanas usan el patron ARIA con navegacion por flechas/Home/End. Un `ErrorBoundary` envuelve la aplicacion y muestra un fallback con recarga y copia de diagnostico.
7. **Integracion continua.** `.github/workflows/ci.yml` ejecuta pytest, Ruff y mypy en Python 3.13 y typecheck, Vitest y build en Node 22.
8. **Respaldo, restauracion y actividad paginada.** `scripts/backup.ps1` y `scripts/restore.ps1` (sobre `scripts/backup_restore.py`) generan un ZIP con `manifest.json` (SHA-256 por archivo), copia SQLite en linea con `integrity_check` y advertencia para PostgreSQL; restaurar valida estructura, rutas, checksums e integridad, exige `--force` sobre `data/` no vacio y conserva un respaldo previo en `backups/pre-restore/`. `backups/` se ignora en Git. La UI carga tareas y reportes en paginas de 20 con "Cargar mas" (`limit`/`offset`), usando `total` como contador.

## Consecuencias

- **Positivas:** el uso local predeterminado queda acotado a loopback; las sondas y logs permiten diagnosticar fallos; un reinicio no deja tareas colgadas; un DXF patologico no bloquea el analisis por un chequeo cuadratico; la UI conserva el hilo, no queda vacia ante un error de render y permite revisar actividad mas alla de las primeras 20 entradas; hay respaldo y restauracion verificables de `data/`; las regresiones se detectan en CI.
- **Negativas y limites:** el analisis DXF sigue siendo sincrono (la cola con polling queda pendiente); la interfaz web no envia `API_TOKEN`, por lo que su uso documentado es local; los limites reducen verificaciones en dibujos muy grandes y el resultado lo advierte, pero no sustituye una revision profesional; el respaldo no cubre PostgreSQL (usar `pg_dump`), no cifra el ZIP y es manual; las pruebas de PostgreSQL en CI y E2E siguen pendientes.
- **Compatibilidad:** las respuestas de error agregan `request_id` sin quitar campos; clientes existentes que solo leen `code`, `message` y `details` siguen funcionando. Los tests que comparan el sobre de error deben usar subconjuntos o incluir `request_id`.
- **Pruebas:** la decision queda cubierta por `apps/backend/tests/test_security_and_health.py`, nuevas pruebas en `test_geometry.py`, `test_dxf_analysis.py`, `test_assistant.py` y `test_backup_restore.py`, y en el frontend por `App.test.tsx` y `ErrorBoundary.test.tsx`.

## Alternativas consideradas

- **Confiar solo en CORS:** insuficiente; CORS protege al navegador, no a clientes HTTP locales o remotos.
- **Obligar token siempre:** friccion innecesaria para un prototipo de un solo usuario en loopback; se mantiene opcional y documentado para exposicion en red.
- **Marcar invalido todo contorno que supere los limites:** descartaria areas utiles y no aporta precision; se prefiere resultado parcial con advertencia trazable.
- **Anadir autenticacion multiusuario ahora:** fuera del alcance de la Fase 1; requiere modelo de usuarios, sesiones y auditoria de identidad.
