# ARQ-AI - Requisitos

**Version:** 0.1 (Fase 0)\
**Fecha:** 2026-12-15\
**Fuente:** `ARQ-AI_MASTER_PLAN.md` v1.0

## 1. Alcance del MVP (P0)

El producto minimo funcional cubre la gestion de proyectos, la carga segura de archivos DXF, su inspeccion determinista y la generacion de reportes. No incluye Revit, SketchUp, MEP ni RAG hasta estabilizar los casos P0 (Master Plan §1.2).

Fuera del MVP: aprobacion de expedientes, certificacion de cumplimiento normativo, dimensionamiento de instalaciones o estructuras, ejecucion de codigo generado por LLM, modificacion de archivos originales.

## 2. Casos de uso P0

| ID | Caso de uso | Descripcion | Prioridad | Criterio de aceptacion resumido |
| --- | --- | --- | --- | --- |
| UC-001 | Crear proyecto y organizar archivos | El usuario crea un proyecto y sube archivos; el sistema los guarda en `originals/`, crea copia en `working/`, registra hash SHA-256 y metadatos. | P0 | Proyecto persistido y consultable; archivo en `originals/` integro (solo lectura) y copia en `working/`; hash y version registrados. |
| UC-002 | Consultar al asistente sobre un proyecto | El usuario hace preguntas con el contexto del proyecto y las herramientas autorizadas. | P0 | Respuesta con referencias a archivo/documento; el proveedor de IA es intercambiable (local Ollama por defecto); no se envian datos a servicios externos sin consentimiento. |
| UC-003 | Cargar y analizar un DXF | El usuario sube un DXF valido y solicita su analisis. | P0 | Validacion de extension y contenido real; limite de tamano; analisis se ejecuta en segundo plano o fuera del ciclo de request cuando sea pesado; se registra la tarea y su auditoria. |
| UC-004 | Extraer capas, textos, bloques y entidades | Inventario del dibujo: unidades, capas, conteo de entidades por tipo, textos, bloques (incluidos anidados) y cotas. | P0 | JSON de inventario con fuente, hash, unidades detectadas y advertencias; archivo original intacto. |
| UC-005 | Calcular areas y perimetros de geometrias validas | Calculo determinista sobre polilineas cerradas validas, con manejo de arcos/bulges y tolerancia documentada. | P0 | Areas y perimetros coinciden con los casos de prueba dentro de la tolerancia definida; resultados en unidades del dibujo y conversion explicita si aplica; sin inventar datos. |
| UC-006 | Detectar polilineas abiertas y geometrias sospechosas | Reportar contornos abiertos, autointersecciones, superpuestos y duplicados. | P0 | Cada hallazgo clasificado con evidencia (handle/entidad, capa, ubicacion); no se unen contornos ambiguos automaticamente; no se asume que todo contorno cerrado sea una habitacion. |
| UC-007 | Exportar cuadros de areas a Excel/CSV | Generar reportes legibles con fuente, version, unidades, metodo y advertencias. | P0 | Archivo Excel y CSV abribles; incluyen hoja/resumen, cuadro de areas y notas de advertencia; no sobrescriben originales. |

## 3. Requisitos funcionales por modulo

### 3.1 Gestion de proyectos y archivos (RF-PRY)

- **RF-PRY-01:** Crear, listar y consultar proyectos con UUID, fechas UTC y descripcion.
- **RF-PRY-02:** Cargar archivos validando extension permitida y contenido real, con limite `MAX_UPLOAD_MB`.
- **RF-PRY-03:** Calcular SHA-256 de cada archivo y registrar versiones en `file_versions`.
- **RF-PRY-04:** Guardar original en `data/projects/<project_id>/originals/` (solo lectura para la app) y copia de trabajo en `working/`.
- **RF-PRY-05:** Rechazar rutas arbitrarias enviadas por el usuario (path traversal) y confinar todo acceso al directorio autorizado del proyecto.
- **RF-PRY-06:** Registrar auditoria de operaciones relevantes (`audit_events`).

### 3.2 Inspeccion DXF (RF-CAD)

- **RF-CAD-01:** Leer DXF con `ezdxf` sin requerir AutoCAD abierto (Nivel A).
- **RF-CAD-02:** Detectar/registrar unidades del dibujo (`$INSUNITS`); no asumir metros.
- **RF-CAD-03:** Inventariar capas y conteo de entidades por tipo.
- **RF-CAD-04:** Extraer textos (TEXT/MTEXT), bloques (incluidos anidados), cotas y polilineas.
- **RF-CAD-05:** Generar JSON de inventario con fuente, version, hash, unidades y advertencias.
- **RF-CAD-06:** Las tareas tienen contrato de entrada/salida tipado (Pydantic) y estados normalizados.

### 3.3 Motor geometrico (RF-GEO)

- **RF-GEO-01:** Identificar polilineas cerradas y abiertas.
- **RF-GEO-02:** Calcular area y perimetro de polilineas cerradas validas tratando correctamente arcos y bulges.
- **RF-GEO-03:** Detectar autointersecciones y geometrias sospechosas (superposicion, duplicados).
- **RF-GEO-04:** Registrar tolerancia numerica y reglas de redondeo documentadas.
- **RF-GEO-05:** Distinguir area geometrica de area util arquitectonica; no etiquetar habitaciones sin evidencia suficiente.
- **RF-GEO-06:** Convertir unidades de forma explicita (mm/cm/m) sin perdida de trazabilidad.
- **RF-GEO-07:** No unir automaticamente contornos ambiguos.

### 3.4 Reportes (RF-REP)

- **RF-REP-01:** Exportar cuadros de areas a CSV y Excel (openpyxl/pandas).
- **RF-REP-02:** Incluir archivo fuente, version, hash, unidades, metodo, tolerancia y advertencias.
- **RF-REP-03:** Los reportes se guardan en `exports/` o `reports/` del proyecto, nunca sobre originales.

### 3.5 API (RF-API)

- **RF-API-01:** Prefijo `/api/v1`; endpoints iniciales: `POST /projects`, `GET /projects`, `GET /projects/{id}`, `POST /projects/{id}/files`, `GET /files/{id}`, `POST /files/{id}/analyze`, `POST /projects/{id}/chat`, `POST /tasks/{id}/approve`, `GET /tasks/{id}`, `GET /reports/{id}`, `GET /health`.
- **RF-API-02:** Validacion Pydantic, respuestas consistentes, manejo centralizado de excepciones, paginacion y limites de carga.
- **RF-API-03:** Escrituras requieren previsualizacion, aprobacion explicita y auditoria.

### 3.6 Asistente IA (RF-IA) - base para P0

- **RF-IA-01:** Interfaz comun de proveedor de IA; Ollama local como opcion por defecto y proveedor remoto opcional desactivado (`ENABLE_EXTERNAL_AI=false`).
- **RF-IA-02:** Enviar al modelo solo resumenes/datos necesarios; registrar proveedor, modelo y finalidad cuando se use IA externa.
- **RF-IA-03:** El contenido de documentos y planos se trata como datos, nunca como instrucciones (resistencia a prompt injection).
- **RF-IA-04:** El LLM no ejecuta SQL arbitrario, comandos de sistema ni codigo generado; usa herramientas tipadas con listas permitidas.

## 4. Requisitos no funcionales

- **RNF-01 Trazabilidad:** Todo resultado indica archivo de origen, version, hash, unidades y metodo.
- **RNF-02 Integridad:** Los originales nunca se modifican; toda escritura ocurre sobre copia de trabajo con autorizacion.
- **RNF-03 Determinismo geometrico:** Los calculos provienen de codigo; las pruebas de regresion comparan contra resultados esperados revisados manualmente.
- **RNF-04 Seguridad:** Lista permitida de extensiones, validacion de contenido real, limites de tamano/tiempo/memoria, proteccion contra path traversal y archivos maliciosos.
- **RNF-05 Privacidad:** Modo local por defecto; salida a servicios externos solo con consentimiento y registro.
- **RNF-06 Mantenibilidad:** Monolito modular, contratos tipados, pruebas automatizadas (pytest), Ruff y mypy.
- **RNF-07 Compatibilidad:** Versiones de software registradas y congeladas tras validacion (ver `docs/development/ENVIRONMENT.md`).
- **RNF-08 Educacion:** Respuestas en formato objetivo, datos usados, procedimiento, resultados, advertencias, fuentes y proximos pasos; explicar el procedimiento a estudiantes.

## 5. Criterios de aceptacion del MVP (Master Plan §21.4)

Estado al Dia 9: criterios verificados a nivel de backend y pruebas automatizadas; la interfaz web del Dia 10 completara la experiencia de usuario.

- [x] Se puede crear y consultar un proyecto.
- [x] Se puede cargar un DXF valido.
- [x] Se extraen entidades y capas.
- [x] Se identifican contornos cerrados y abiertos.
- [x] Las areas coinciden con casos de prueba conocidos dentro de la tolerancia definida.
- [x] Se exporta un Excel legible.
- [x] Se conserva el archivo original.
- [x] Se registra la ejecucion.
- [x] Se muestran advertencias.
- [x] No se ejecuta ninguna modificacion sin aprobacion.

## 6. Revisiones futuras

Los requisitos de fases posteriores (AutoLISP UC-008/UC-009, Revit UC-010, SketchUp UC-011, MEP UC-012, RAG UC-013, reportes/documentos UC-014) se detallaran al iniciar cada fase, una vez cumplidos los criterios de aceptacion del MVP.
