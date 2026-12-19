# ADR-0019: Facilidad de uso en la interfaz (carga por arrastre, guía de IA, glosario y diagnóstico)

- **Estado:** Aceptado
- **Fecha:** 2026-12-19
- **Responsable:** Propietario del proyecto ARQ-AI
- **Referencias:** `docs/audit/2026-12-15-product-and-engineering-audit.md` (sección 6), `docs/development/FRONTEND.md`

## Contexto

La auditoría del 2026-12-15 identificó cuatro brechas de facilidad de uso que seguían abiertas después de cerrar los hallazgos P0/P1/P2: la carga de DXF solo aceptaba el selector de archivos, el aviso de Ollama no indicaba cómo instalar el servicio ni copiar comandos, el usuario no tenía una explicación de los códigos de advertencia junto al resultado y el diagnóstico técnico copiable solo aparecía ante un error de render. Ninguna de estas mejoras cambia reglas del dominio: la geometría sigue calculándose en el backend y la UI solo presenta resultados.

## Decisión

1. **Carga por arrastrar y soltar.** La tarjeta «Cargar plano DXF» acepta `drop` de un archivo `.dxf`, mantiene el selector como alternativa accesible y muestra un estado textual («Suelte el archivo .dxf para cargarlo») mientras se arrastra. Se valida la extensión en el cliente con el mismo mensaje que el selector; los rechazos del backend no cambian. La carga de nuevas versiones conserva su flujo actual.
2. **Guía de Ollama en el asistente.** Cuando Ollama no está disponible o falta el modelo, `ChatPanel` muestra los comandos exactos (`ollama serve` y/o `ollama pull <modelo>`), un botón para copiarlos al portapapeles, un enlace a la página de descarga de Ollama y el botón «Reintentar». El estado se sigue consultando desde `/api/v1/ai/status`.
3. **Glosario de advertencias en contexto.** `AnalysisView` incorpora la sección desplegable «Cómo leer este resultado» con las reglas generales (área geométrica frente a área útil, unidades desde `$INSUNITS`, tolerancia y alcance de observación) y un glosario de los códigos de advertencia presentes en el análisis, definido en `src/warningHelp.ts`. Los códigos desconocidos mantienen el mensaje y el handle sin inventar una explicación.
4. **Diagnóstico copiable en la cabecera.** La barra superior agrega «Copiar diagnóstico», que arma un texto con fecha, URL, navegador, vista activa, proyecto, archivo, tarea, resumen del análisis y estado de IA (sin contenido del DXF ni tokens). El botón confirma con el texto «Diagnóstico copiado» y, si el portapapeles falla, muestra un error accesible. `ErrorBoundary` conserva su propio diagnóstico para fallos de render.
5. **Sin dependencias nuevas.** Todos los controles usan elementos nativos, estilos existentes y la API del portapapeles. No se agregan endpoints ni cambios de esquema.

## Consecuencias

- **Positivas:** el flujo de carga es más rápido y tolera arrastre; el usuario puede resolver la instalación del asistente sin salir de la interfaz; las advertencias se explican junto al resultado; el soporte recibe un diagnóstico uniforme aun cuando la aplicación funciona.
- **Negativas y límites:** arrastrar y soltar depende del navegador y no reemplaza el selector; el glosario cubre los códigos emitiidos por el motor actual y debe actualizarse si se agregan nuevos; el diagnóstico se copia manualmente y no se envía a ningún servidor.
- **Pruebas:** tres pruebas Vitest nuevas (arrastrar y soltar con rechazo de extensión, guía de Ollama con copia de comandos, diagnóstico copiable), la prueba de análisis verifica el glosario, y el E2E comprueba el botón de diagnóstico y la apertura de la ayuda en contexto sin introducir violaciones axe.
