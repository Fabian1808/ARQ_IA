# ARQ-AI — Extension Ruby para SketchUp (Windows)

Extension oficial (`SketchupExtension`) con menu **Extensions -> ARQ-AI**, panel visual (`HtmlDialog`) y exportacion a JSON/CSV sin modificar el modelo original.

## Que incluye

- **Menu ARQ-AI** en `Extensions -> ARQ-AI`.
- **Panel de herramientas** (`dialog.html`, funciona sin internet).
- **Lectura de seleccion:** cantidad de entidades por tipo y dimensiones en las unidades configuradas del modelo.
- **Extraccion de grupos y componentes:** nombre, definicion, etiqueta (`tag`), dimensiones (en unidades del modelo y en metros desde pulgadas internas `0.0254 m/in`), origen y escala.
- **Lectura de dimensiones:** cotas lineales y radiales del contexto activo.
- **Exportacion JSON/CSV:** con fuente, version de SketchUp, fecha UTC, unidades y advertencias.
- **Colocacion controlada de copias (`ArrayTool`):** crea una matriz regular de un componente seleccionado, con limite de 200 copias, confirmacion previa y soporte completo de `Ctrl+Z` (Deshacer).

## Como generar el instalador `.rbz` (Windows / Linux)

Desde la raiz del repositorio:

```powershell
python scripts\package_sketchup.py
```

Esto crea `dist\arq_ai.rbz`.

## Como instalar en SketchUp (Windows)

1. Abre SketchUp (2017 o superior).
2. Ve a **Window -> Extension Manager**.
3. Haz clic en **Install Extension...** y selecciona `dist\arq_ai.rbz`.
4. Reinicia SketchUp si te lo pide y abre **Extensions -> ARQ-AI**.
5. Prueba siempre sobre una **copia** de tu archivo `.skp`.

## Reglas de seguridad

- No ejecuta Ruby generado por un LLM ni hace llamadas de red externas.
- Sin `eval`, `system` ni modificacion silenciosa del modelo.
- Lee siempre las unidades desde `model.options['UnitsOptions']`; nunca asume metros.

## Estado de verificacion

- Validado estaticamente (delimitadores balanceados, ausencia de `eval`/`system`/`Net::HTTP` y empaquetado `.rbz` valido) mediante `pytest`.
- **No probado dentro de SketchUp real** en el entorno Linux de desarrollo (no hay Ruby ni SketchUp instalados); probar en Windows sobre una copia de `.skp`.
