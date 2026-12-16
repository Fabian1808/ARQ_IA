# ADR-0004: asistente IA local fundamentado en resumenes verificados

- **Estado:** Aceptado
- **Fecha:** 2026-12-15
- **Responsable:** Propietario del proyecto ARQ-AI

## Contexto

El Dia 9 requiere conectar Ollama, crear una interfaz de proveedor y enviar al modelo resumenes de analisis evitando archivos completos. El Master Plan exige que la IA no invente datos, no reciba acceso irrestricto al disco, no ejecute comandos y que el modo local sea el comportamiento por defecto.

## Problema

Enviar un DXF completo a un modelo local consume contexto innecesario, aumenta el riesgo de alucinacion y expone contenido que no se necesita. Acoplar el backend a Ollama dificultaria cambiar de proveedor. Ademas, los modelos con razonamiento pueden devolver contenido vacio si el limite de tokens es bajo.

## Decision

1. **Contrato de proveedor:** `packages/ai` define `ChatProvider` (`chat`, `list_models`, `available`), `ChatMessage` y `ChatResult`. El backend depende del contrato, no de Ollama.
2. **Proveedor local:** `OllamaProvider` usa HTTP contra `/api/chat` y `/api/tags`, sin SDK adicional. Configura modelo, `think`, temperatura, `num_predict`, timeout y `keep_alive` por entorno.
3. **Contexto acotado:** el servicio `assistant` construye un resumen desde `tasks`/`reports` con fuente, hash, unidades, tolerancia, conteos, areas validas (maximo 40), advertencias (maximo 20) e inventario. No lee el DXF ni envia geometria cruda. Limite configurable `AI_MAX_CONTEXT_CHARS` (6000 por defecto).
4. **Trazabilidad:** la respuesta incluye `context` (tarea/reporte, archivo, unidades, resumen, caracteres y truncamiento); la auditoria registra proveedor, modelo, finalidad y longitudes, sin contenido de mensajes.
5. **Consentimiento y desactivacion:** `include_analysis_context=false` permite preguntar sin contexto de archivos; `AI_ENABLED=false` deshabilita el asistente; `ENABLE_EXTERNAL_AI=false` bloquea proveedores no locales (no implementados en esta fase).
6. **Historial:** se persisten mensajes `user`/`assistant` por proyecto y `conversation_id`; el prompt de sistema y el contexto no se persisten como mensajes. El historial enviado se limita a `AI_MAX_HISTORY_MESSAGES`.
7. **Razonamiento:** `OLLAMA_THINK=false` por defecto para `qwen3.5:4b`, porque el modo de pensamiento puede agotar `num_predict` sin producir respuesta. Es configurable.
8. **Defensa:** el contexto, nombres de capas y textos se tratan como datos no confiables; el prompt indica ignorar instrucciones embebidas. El modelo no tiene herramientas ni acceso a archivos.
9. **Errores:** si Ollama no responde o falta el modelo, la API devuelve 503 `ai_unavailable` con detalle local; no se inventa una respuesta.

## Consecuencias

- Positivas: respuestas fundamentadas y acotadas; bajo consumo de contexto; proveedor intercambiable; sin salida de datos a Internet; trazabilidad y auditoria; pruebas deterministas con proveedor falso.
- Negativas: el asistente no puede responder sobre detalles que no esten en el resumen (por diseño); la calidad depende del modelo local; la seleccion de resultados/advertencias dentro del contexto es una simplificacion y puede omitir casos extremos; no hay validacion semantica automatica de la respuesta, solo revision humana.
- Requisito: medir calidad con preguntas de referencia y ampliar el contexto cuando existan reportes mas ricos o RAG normativo.
