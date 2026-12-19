# Auditoria de producto e ingenieria - ARQ-AI

**Fecha:** 2026-12-15
**Base evaluada:** `d2c368a` (Dia 10: interfaz web, analisis DXF y asistente local)
**Alcance:** repositorio completo, backend, frontend, paquetes, pruebas, documentacion y experiencia de uso local.
**Fuera de alcance:** revision normativa, validacion con planos reales de terceros, instalacion de AutoCAD/Revit/SketchUp, despliegue en nube.

## 1. Resumen ejecutivo

ARQ-AI ya es un **prototipo funcional de extremo a extremo**: crea proyectos, carga DXF de forma segura, calcula geometria determinista, genera reportes JSON/CSV/XLSX, permite revisar areas, advertencias e inventario y conversa con un modelo local usando solo resumenes verificados. La base es solida para un MVP academico y la trazabilidad es superior a la media de prototipos similares.

Lo que falta no es "mas pantallas", sino **robustez operativa y facilidad de uso sostenida**:

1. No hay integracion continua: la calidad depende de que alguien ejecute las pruebas localmente.
2. El analisis DXF es sincrono y acepta hasta 100 MB: un archivo grande puede bloquear la UI y consumir el worker.
3. No hay autenticacion ni proteccion explicita si la API se expone fuera de `127.0.0.1`.
4. La actividad se trunca a 20 tareas/reportes en la UI y el chat pierde el hilo al recargar.
5. No hay respaldo/restauracion de `data/` ni politica de retencion de reportes.
6. Los tipos TypeScript se mantienen a mano y no hay E2E automatizado del flujo real.

**Veredicto:** listo para uso local supervisado y demostraciones; **no listo** para multiusuario, red compartida ni planos de clientes sin antes cerrar P0.

## 2. Metodo y evidencia

- Revision de codigo de `apps/backend`, `apps/frontend`, `packages/`, migraciones y scripts.
- Ejecucion de la suite: **56 pruebas backend aprobadas + 1 opt-in de Ollama omitida**; **10 pruebas frontend aprobadas**; `ruff` y `mypy` limpios; build de Vite correcto (~253 kB JS, ~78 kB gzip).
- Prueba manual en navegador real: carga de FX-01, analisis (20 m², 18 m), inventario con capa implicita, descargas y respuesta de `qwen3.5:4b`.
- Revision de documentacion, ADRs, changelog y estructura de carpetas.
- No se ejecutaron pruebas con planos reales anonimizados (no disponibles) ni con PostgreSQL (no instalado).

## 3. Estado actual verificado

| Area | Estado | Evidencia |
| --- | --- | --- |
| Proyectos y archivos | Funcional | CRUD parcial: crear/listar/obtener; carga DXF con hash y copia de trabajo |
| Analisis DXF | Funcional | 10 fixtures FX-01..FX-10; areas, perimetros, arcos, duplicados, capas, textos, bloques y cotas |
| Unidades | Correcto | `$INSUNITS`; `unitless` cuando no se conoce; sin suposicion de metros |
| Reportes | Funcional | JSON, CSV y XLSX con fuente, hash, unidades, tolerancia y advertencias |
| Asistente IA | Funcional local | Ollama `qwen3.5:4b`, contexto acotado y metadatos; prueba real opt-in |
| Interfaz web | Funcional | Proyectos, carga/analisis, inventario, reportes y chat; responsive |
| Persistencia | Funcional local | SQLAlchemy 2 + Alembic 0001..0003; SQLite local |
| Pruebas | Buena base | 56 backend + 10 frontend; sin CI ni E2E automatizado |
| Documentacion | Buena | Plan, requisitos, arquitectura, API, ADRs, entorno, pruebas, frontend |
| Operacion | Debil | Sin backups, metricas, request ID ni health de dependencias |

## 4. Puntaje por area

Escala 1-10, orientada a "que tan lejos esta de un uso sostenido", no a la calidad del prototipo.

| Area | Nota | Comentario |
| --- | --- | --- |
| Funcionalidad MVP | 7.5 | Flujo completo; faltan edicion/borrado, visor y busqueda |
| Correccion geometrica | 8.0 | Reglas claras y pruebas; solo fixtures sinteticos |
| Pruebas | 7.0 | Buena cobertura funcional; sin E2E real ni CI |
| Seguridad y privacidad | 5.0 | Local-first y sin telemetria, pero sin auth ni proteccion de red |
| Escalabilidad y rendimiento | 4.0 | Analisis sincrono, sin cola, sin limites por tiempo, sin metricas |
| Experiencia de usuario | 7.0 | Clara y en espanol; pierde historial de chat y trunca actividad |
| Developer experience | 6.5 | Ahora con scripts y skills; falta CI, lint frontend y tipos generados |
| Documentacion | 8.5 | Completa y navegable; falta guia de usuario final |
| Operacion y observabilidad | 3.0 | Sin backup, readiness real, metricas ni alertas |

## 5. Hallazgos priorizados

Prioridad: **P0** = riesgo alto o bloquea uso sostenido; **P1** = importante para la siguiente iteracion; **P2** = mejora planificada.

**Estado de cierre al 2026-12-19:** P0-1 a P0-4 y P1-1 a P1-10 cerrados; P2-1, P2-2, P2-4 a P2-6, P2-8 a P2-13 cerrados; P2-3 parcial (`SECURITY.md` agregado, `LICENSE` pendiente de decision del propietario) y P2-7 se mantiene en espanol por decision. La evidencia por fecha esta en `docs/audit/2026-12-16-robustness-pass.md` y `CHANGELOG.md`. En la seccion 6 quedan como mejoras opcionales el instalador para usuarios no tecnicos y el boton "crear proyecto de ejemplo" en la interfaz.

### P0 - Cerrar antes de compartir el proyecto

| ID | Hallazgo | Evidencia | Impacto | Recomendacion |
| --- | --- | --- | --- | --- |
| P0-1 | Sin integracion continua | No existe `.github/workflows/`; la verificacion es manual | Regresiones y deriva de entorno pasan desapercibidas | Workflow con Python 3.13, Node 24, `pytest`, `ruff`, `mypy`, `tsc`, Vitest y build; bloquear merge en rojo |
| P0-2 | Analisis DXF sincrono y limite de 100 MB | `analyze_file_endpoint` responde en la misma peticion; `MAX_UPLOAD_MB=100` | Timeouts, UI colgada, agotamiento de workers y posible DoS local | Cola de trabajos + estado `pending/running` (las tablas ya existen) y polling; mientras tanto, timeout y limite menor configurable |
| P0-3 | Sin autenticacion ni control de exposicion | No hay dependencia de auth; CORS solo limita navegador, no clientes HTTP | Fuga de planos y reportes si se publica en LAN | Bind `127.0.0.1` por defecto; exigir token y `ALLOW_REMOTE=1` para otra interfaz; documentar modelo de amenazas |
| P0-4 | Sin respaldo ni restauracion | `data/` contiene SQLite, originales, copias y reportes; no hay script de backup | Perdida total ante fallo de disco o error humano | `scripts/backup.ps1` (zip consistente de DB + `data/`) y `scripts/restore.ps1` con prueba de restauracion |

### P1 - Siguiente iteracion

| ID | Hallazgo | Evidencia | Recomendacion |
| --- | --- | --- | --- |
| P1-1 | Actividad truncada sin paginacion | `listTasks`/`listReports` usan `limit=20&offset=0`; no hay "cargar mas" | Paginacion incremental o virtualizacion; mostrar total real |
| P1-2 | El chat pierde el hilo al recargar | `ChatPanel` usa estado local y `conversationId` inicia indefinido; existe `GET /projects/{id}/chat/history` | Persistir `conversation_id` por proyecto (localStorage), cargar historial y ofrecer "nueva conversacion" |
| P1-3 | Contratos TS mantenidos a mano | `apps/frontend/src/types.ts` duplica esquemas Pydantic | Generar tipos desde `/openapi.json` y verificar en CI; o test de contrato |
| P1-4 | Sin E2E automatizado | Solo Vitest con `fetch` falso; el flujo real se probo manualmente | Playwright contra build + SQLite temporal + proveedor falso; opt-in con Ollama real |
| P1-5 | PostgreSQL no validado | Solo SQLite; migraciones 0001..0003 sin prueba desde cero en Postgres | Servicio Postgres en CI, `alembic upgrade head` limpio y subconjunto de pruebas |
| P1-6 | Sin lint/formato de frontend | No hay ESLint ni Prettier; solo `tsc` | ESLint flat + Prettier + presupuesto de bundle en el build |
| P1-7 | Observabilidad minima | Logs de acceso sin request ID; `/health` no verifica DB ni storage | Request ID, logs estructurados, `/health/ready` con DB/storage y metricas basicas |
| P1-8 | Crecimiento sin control | Cada analisis crea copia de trabajo y 3 reportes; nada se limpia | Politica de retencion, deduplicacion por hash y comando de limpieza con confirmacion |
| P1-9 | Chat sin control de concurrencia | Peticion espera al modelo (1-30 s); sin limite de llamadas | Semaforo/cola, timeout ya existente y mensaje claro de saturacion |
| P1-10 | Accesibilidad no automatizada | Tabs solo con click; sin axe; foco y flechas no probados | Pruebas axe + navegacion con flechas en `tablist` + revision de foco |

### P2 - Deuda y alcance futuro

| ID | Hallazgo | Recomendacion |
| --- | --- | --- |
| P2-1 | Carpetas de andamiaje (`agents/`, `integrations/`, `tests/acceptance`, `tests/integration`, `tests/regression`) solo con `.gitkeep` | README breve por carpeta o eliminar hasta su fase; nunca presentarlas como funcionalidad (cerrado 2026-12-19) |
| P2-2 | Empaquetado ambiguo | `pyproject.toml` declara `packages = []`; se ejecuta por `pythonpath` | Documentar el modelo de workspace o empaquetar los paquetes reales (cerrado 2026-12-19; documentado en `pyproject.toml` y `CONTRIBUTING.md`) |
| P2-3 | Sin licencia ni politica de seguridad | Definir `LICENSE` segun el objetivo (academico/privado) y `SECURITY.md` con reporte de vulnerabilidades (`SECURITY.md` agregado 2026-12-19; `LICENSE` pendiente de decision del propietario) |
| P2-4 | CRUD incompleto | Faltan editar/archivar/eliminar proyecto, archivo y reporte; hoy el demo acumula datos | Editar/archivar/eliminar proyecto, archivo y reporte (cerrado 2026-12-17, ADR-0014) |
| P2-5 | Sin versionado de archivos en la practica | El campo `version` existe, pero no hay flujo de reemplazo/revision | Definir nueva version con historial y comparacion de hashes (cerrado 2026-12-19, ADR-0017) |
| P2-6 | Sin visor geometrico | El usuario no puede ver el contorno ni verificar visualmente | Visor 2D (SVG/Canvas) en fase 2, solo lectura, con capas y handles (cerrado 2026-12-17, ADR-0013) |
| P2-7 | Sin i18n | Textos en espanol hardcodeados | Mantener espanol; extraer textos solo si se internacionaliza |
| P2-8 | Scripts Windows-first | Sin equivalentes bash | Portar la automatizacion a Python multiplataforma o documentar macOS/Linux (cerrado 2026-12-19 con `docs/development/CROSS_PLATFORM.md`) |
| P2-9 | Ruido de fin de linea/BOM en Windows | Sin `.editorconfig`/`.gitattributes`; fixtures DXF sensibles a EOL | Normalizar texto y marcar `*.dxf -text` para no alterar hashes (cerrado: `.editorconfig` y `.gitattributes` vigentes) |
| P2-10 | Sin error boundary en React | Un error de render deja pantalla en blanco | Error boundary con mensaje accionable y boton de recarga (cerrado 2026-12-16, ADR-0006) |
| P2-11 | Sin busqueda/filtros | Listas crecen sin criterio | Busqueda por nombre, filtro por estado/fecha (cerrado 2026-12-19, ADR-0018) |
| P2-12 | Auditoria no visible | `audit_events` se guarda, pero no hay consulta ni UI | Endpoint de auditoria por proyecto (solo lectura) (cerrado 2026-12-17, ADR-0015) |
| P2-13 | Sin pruebas de carga | No se midio DXF grandes ni concurrencia | Benchmark con 10k/100k entidades y tiempos objetivo (cerrado 2026-12-17, ADR-0016) |

## 6. Facilidad de uso: que falta para que "sea facil"

Lo que ya funciona bien: mensajes de error accionables, estados vacios, aviso de alcance, formato local, descarga directa y contexto de IA transparente.

Brechas de facilidad:

1. **Primer arranque:** ahora resuelto con `scripts/setup.ps1` y `scripts/dev.ps1`, pero falta un instalador o executable para usuarios no tecnicos.
2. **Datos de ejemplo:** resuelto con `scripts/demo_seed.py`; falta un boton "crear proyecto de ejemplo" en la UI.
3. **Ollama:** el badge informa, pero no guia la instalacion; agregar enlace y comando copiable cuando no esta disponible (resuelto 2026-12-19, ADR-0019: guia en el Asistente con comandos copiables, enlace de descarga y reintento).
4. **Carga de archivos:** solo selector; agregar arrastrar y soltar y progreso por etapas (subida, analisis, reporte) (arrastrar y soltar resuelto 2026-12-19, ADR-0019; el progreso por etapas y la cancelacion llegaron con P0-2, ADR-0007).
5. **Analisis largos:** no hay progreso ni cancelacion; con P0-2 esto se vuelve critico (resuelto 2026-12-17 con P0-2: cola, progreso por etapas, polling y cancelacion).
6. **Historial:** el chat y la actividad no se recuperan completos tras recargar (P1-1, P1-2) (resuelto con paginacion incremental y restauracion del chat).
7. **Verificacion visual:** sin visor, el arquitecto debe confiar en la tabla; es la mejora de producto mas importante despues de la robustez (resuelto 2026-12-17 con P2-6, ADR-0013).
8. **Gestion:** no se puede renombrar, archivar ni borrar; el espacio se llena y la lista se vuelve ruidosa (resuelto 2026-12-17 con P2-4, ADR-0014).
9. **Ayuda en contexto:** no hay enlaces a "como leer este resultado" ni glosario de advertencias (resuelto 2026-12-19, ADR-0019: seccion "Como leer este resultado" y glosario de advertencias en `warningHelp.ts`).
10. **Diagnostico:** falta un boton "copiar diagnostico" (version, hash, estado de IA, error) para soporte (resuelto 2026-12-19, ADR-0019: boton en la cabecera ademas del diagnostico de `ErrorBoundary`).

## 7. Organizacion y mantenibilidad

Fortalezas:

- Separacion clara: routers -> servicios -> paquetes; UI solo presentacion.
- Convenciones de geometria documentadas en ADR-0003.
- Documentacion navegable y ahora con indice (`docs/INDEX.md`).
- Skills del proyecto para que un agente retome sin redescubrir el contexto.
- Comandos unicos de setup, desarrollo y verificacion.

Debilidades y acciones:

| Tema | Accion |
| --- | --- |
| Carpetas vacias de fases futuras | Documentarlas como andamiaje (hecho en `docs/INDEX.md`) y agregar README breve al iniciar cada fase |
| `tests/` raiz vs `apps/backend/tests/` | Regla explicita: pruebas de aplicacion junto al backend; fixtures y pruebas transversales en `tests/` (ver `tests/README.md`) |
| Duplicacion de contratos | Generar tipos TS desde OpenAPI (P1-3) |
| Documentos largos sin indice | `docs/INDEX.md` centraliza la navegacion; mantenerlo al agregar docs |
| Scripts dispersos | Centralizados en `scripts/` con nombres claros |
| Migraciones sin prueba en limpio | CI con `alembic upgrade head` en SQLite y PostgreSQL (P1-5) |

## 8. Hoja de ruta recomendada (ejecutada al 2026-12-19; se conserva como registro)

### Bloque A - Confiabilidad y facilidad (1-2 dias)

1. CI con backend + frontend + build.
2. `.editorconfig` y `.gitattributes` (fixtures DXF sin conversion).
3. Scripts de setup/dev/check y demo (hecho).
4. Paginacion de actividad y restauracion del chat.
5. Error boundary y "copiar diagnostico".

**Criterio de aceptacion:** un clon limpio se levanta con un comando, `check` corre en CI y la UI conserva actividad e hilo de chat tras recargar.

### Bloque B - Robustez tecnica (1 semana)

1. Analisis asincrono con estado y polling (P0-2).
2. Backup/restore probado (P0-4).
3. Tipos TS generados y E2E Playwright (P1-3, P1-4).
4. PostgreSQL en CI y prueba de migraciones desde cero (P1-5).
5. Logs con request ID y readiness real (P1-7).

**Criterio de aceptacion:** un DXF de 20 MB no bloquea la UI, se puede cancelar/ver progreso, y una restauracion de backup reproduce el proyecto y sus reportes.

### Bloque C - Producto y seguridad (2-3 semanas)

1. Modelo de amenazas, token local y bloqueo de exposicion remota (P0-3).
2. Visor 2D de solo lectura con capas y handles (P2-6).
3. Retencion/limpieza y CRUD de proyectos/archivos (P1-8, P2-4).
4. Accesibilidad automatizada y navegacion por teclado (P1-10).
5. Benchmarks y limites de rendimiento documentados (P2-13).

**Criterio de aceptacion:** uso seguro en una red domestica, visor funcional para FX-01..FX-10 y auditoria visible por proyecto.

## 9. Quick wins implementados en esta iteracion

Para que el proyecto sea mas facil de retomar y mejorar:

- `.opencode/skills/arqai-project`, `arqai-dxf-geometry` y `arqai-frontend`.
- `AGENTS.md` y `CONTRIBUTING.md`.
- `docs/INDEX.md` (mapa de lectura por perfil y reglas de mantenimiento).
- `scripts/setup.ps1`, `scripts/check.ps1`, `scripts/dev.ps1` y `scripts/demo_seed.py`.
- `.editorconfig` y `.gitattributes` (incluye `*.dxf -text` para proteger fixtures).
- Este informe y `tests/README.md`.

Pendiente inmediato despues de esta iteracion: CI (P0-1), porque sin el, los demas avances dependen de disciplina manual. **Resuelto:** CI implementado con jobs de backend, frontend, E2E y PostgreSQL; ver `.github/workflows/ci.yml` y `docs/audit/2026-12-16-robustness-pass.md`.

## 10. Metricas para no retroceder

| Metrica | Objetivo |
| --- | --- |
| Suite backend | 100% en verde; 0 omitidas salvo la prueba opt-in de Ollama |
| Suite frontend | 100% en verde; sin `any` nuevos |
| Cobertura | Medir y no bajar del baseline (agregar `pytest-cov`/`vitest --coverage`) |
| Tiempo de analisis | < 3 s para FX-01..FX-10; < 30 s para 20 MB con progreso |
| Tamano de build | JS < 350 kB sin comprimir (hoy ~253 kB) |
| Arranque en limpio | < 10 minutos con `setup.ps1` |
| Restauracion | Proyecto + reportes recuperados al 100% desde backup |

## 11. Riesgos y supuestos

- **Supuesto:** un solo usuario local; si cambia, autenticacion y aislamiento pasan a P0 inmediato.
- **Supuesto:** Ollama disponible y modelo descargado; la app debe degradar sin el (hoy lo hace).
- **Riesgo:** fixtures sinteticos no representan planos reales; la regresion geometrica necesita planos anonimizados.
- **Riesgo:** SQLite no valida diferencias de dialecto con PostgreSQL; el traslado puede revelar defectos.
- **Riesgo:** la IA puede alucinar a pesar del prompt; la mitigacion actual es contexto acotado y trazabilidad, no una garantia.
- **Riesgo:** el proyecto no tiene licencia definida; antes de publicarlo hay que decidir el modelo legal.

## 12. Anexo: evidencia de verificacion

```text
Backend:  56 passed, 1 skipped (ARQAI_TEST_OLLAMA), 1 warning
Frontend: 10 passed (2 archivos)
Ruff:     All checks passed
Mypy:     Success: no issues found in 62 source files
Vite:     ~253 kB JS / ~78 kB gzip
E2E manual: FX-01 -> 20 m2, 18 m, capa MUROS implicita; reportes JSON/CSV/XLSX;
            chat qwen3.5:4b ~1.7-4.3 s citando area, perimetro y limites.
```

**Comandos reproducibles:**

```powershell
.\scripts\check.ps1
.\scripts\demo_seed.py
```

Este informe se revisa al cerrar cada fase; si un hallazgo deja de aplicar, se marca como resuelto con su evidencia (commit/PR) en lugar de borrarlo.
