# Guia de uso en Windows (paso a paso)

Esta guia esta pensada para usar **ARQ-AI** en **Windows 10 o Windows 11** sin necesidad de escribir comandos en la terminal.

> **Importante:** ARQ-AI es una herramienta de apoyo academico y tecnico. Calcula areas, perimetros e inventario de archivos DXF con codigo determinista, pero **no reemplaza la revision de tu docente, arquitecto o ingeniero**, no certifica normativa y **nunca modifica tus archivos DXF originales**.

---

## 1. Requisitos (solo se instalan una vez)

Antes de abrir ARQ-AI por primera vez, asegurate de tener instalados:

1. **Python 3.12 o superior**
   - Descargar desde <https://www.python.org/downloads/>
   - Al instalar, **marca la casilla "Add python.exe to PATH"** en la primera pantalla.
2. **Node.js LTS**
   - Descargar desde <https://nodejs.org/> (elige la version marcada como **LTS**).
   - Instala con las opciones por defecto (*Next -> Next -> Install*).
3. **Opcional — Ollama (solo si quieres usar el chat de IA local):**
   - Descargar desde <https://ollama.com/download>
   - Sin Ollama, todo el analisis DXF, el visor 2D y los reportes en Excel/CSV funcionan igual.

---

## 2. Como abrir ARQ-AI

1. Abre la carpeta del proyecto `ARQ_IA` en el Explorador de Windows.
2. Haz **doble clic** en **`Iniciar ARQ-AI.bat`**.
3. **La primera vez** tardara unos minutos mientras prepara el entorno local y compila la interfaz web.
   - Si Windows muestra un aviso de SmartScreen, pulsa **Mas informacion** -> **Ejecutar de todas formas**.
4. Cuando termine, se abrira automaticamente tu navegador en:
   `http://127.0.0.1:8000/app/`
5. **Deja abierta la ventana negra** mientras trabajas en ARQ-AI.
6. Para cerrar ARQ-AI cuando termines, simplemente cierra esa ventana negra (o presiona `Ctrl+C`).

> **Tip:** Puedes hacer clic derecho en `Iniciar ARQ-AI.bat` -> *Enviar a* -> *Escritorio (crear acceso directo)* para tenerlo a mano.

---

## 3. Tu primer analisis (en 1 minuto)

### Opcion A: Probar con el proyecto de ejemplo (FX-01)

1. En la pantalla inicial, haz clic en **`Crear proyecto de ejemplo (FX-01)`**.
2. ARQ-AI creara un proyecto de prueba con un plano rectangular cerrado de **5 × 4 m** (`20 m²` de area y `18 m` de perimetro), lo analizara y mostrara los resultados y la vista previa 2D.

### Opcion B: Analizar tu propio plano DXF

1. En AutoCAD (u otro programa CAD), guarda o exporta una **copia** del plano en formato **DXF ASCII** (por ejemplo, `AutoCAD 2010 DXF` o `2013 DXF`).
   - Verifica que las unidades del dibujo (`UNITS` / `$INSUNITS`) esten bien definidas (metros, milimetros, centimetros, etc.). ARQ-AI **nunca asume metros**.
2. En ARQ-AI, pulsa **`Nuevo proyecto`**, escribe un nombre (por ejemplo *"Taller III - Vivienda"*) y pulsa **`Crear proyecto`**.
3. En la seccion **Archivos y analisis**, **arrastra tu archivo `.dxf`** al recuadro de carga (o haz clic en el selector para elegirlo).
4. Espera unos segundos mientras termina el analisis. Veras el progreso por etapas y podras cancelarlo si fuera necesario.
5. Revisa:
   - **Resumen:** cantidad de polilineas detectadas, validas, abiertas, invalidas y advertencias.
   - **Vista previa geometrica (2D):** puedes activar o desactivar capas y ver los identificadores (*handles*).
   - **Como leer este resultado:** abre este desplegable para entender las advertencias y la diferencia entre *contorno cerrado* y *area util*.
   - **Reportes:** descarga el resumen en **XLSX (Excel)**, **CSV** o **JSON**.

---

## 4. Como subir una nueva version de un plano

Si corregiste tu plano en AutoCAD y quieres conservar el historial:

1. Selecciona el archivo existente dentro del proyecto.
2. En la seccion de versiones, usa **`Nueva version DXF`**.
3. ARQ-AI guarda la version anterior sin sobrescribirla y te indica si el contenido (`SHA-256`) cambio respecto a la revision previa.

---

## 5. Usar el asistente local (Ollama, opcional)

Si instalaste Ollama y quieres hacer preguntas sobre el resumen de tu plano:

1. Abre una terminal de Windows (menu Inicio -> escribe `PowerShell`).
2. Ejecuta:
   ```powershell
   ollama serve
   ollama pull qwen3.5:4b
   ```
3. En ARQ-AI, entra a la pestana **Asistente** y pulsa volver a verificar el estado.
   - Si Ollama no esta listo, la misma pestana te muestra los comandos exactos con boton para copiarlos.
   - Por privacidad, el asistente **solo recibe un resumen numerico**, nunca tu archivo DXF completo.

---

## 6. Como respaldar tus proyectos

Antes de una entrega importante:

1. Haz **doble clic** en **`Respaldar ARQ-AI.bat`**.
2. Se creara un archivo `.zip` verificable dentro de la carpeta `backups\`.
3. Puedes copiar ese `.zip` a un USB o a tu nube personal.

> Para restaurar un respaldo en caso de emergencia, cierra ARQ-AI primero y pide ayuda o revisa [`docs/development/BACKUP.md`](../development/BACKUP.md).

---

## 7. Integraciones con AutoCAD, Revit y SketchUp (opcional)

Si en tu curso usas AutoCAD, Revit o SketchUp, el repositorio ya incluye una primera version de cada integracion (siempre de solo lectura sobre tus modelos):

- **AutoCAD (AutoLISP):** carga `integrations\autocad\autolisp\arqai_tools.lsp` con `APPLOAD` para usar `ARQ-INFO`, `ARQ-LAYERS`, `ARQ-AREAS`, `ARQ-ROOMS`, `ARQ-OPEN`, `ARQ-DUP`, `ARQ-EXPORT` y `ARQ-REPORT`. Guia: [`integrations/autocad/autolisp/README.md`](../../integrations/autocad/autolisp/README.md).
- **Revit (C#):** compila `integrations\revit\addin\` con `dotnet build` y copialo en `%APPDATA%\Autodesk\Revit\Addins\<AÑO>\` para exportar habitaciones, puertas, ventanas y parametros vacios a JSON/CSV. Guia: [`integrations/revit/addin/README.md`](../../integrations/revit/addin/README.md).
- **SketchUp (Ruby):** genera el instalador con `python scripts\package_sketchup.py` (crea `dist\arq_ai.rbz`) e instalalo desde *Window -> Extension Manager*. Guia: [`integrations/sketchup/extension/README.md`](../../integrations/sketchup/extension/README.md).

> Prueba siempre estas integraciones primero sobre una **copia** de tu archivo `.dwg`, `.rvt` o `.skp`.

---

## 8. Solucion de problemas frecuentes

| Problema | Que hacer |
| --- | --- |
| "No se encontro Python 3.12 o superior" | Instala Python desde `python.org` marcando **Add python.exe to PATH**, cierra la ventana y vuelve a abrir `Iniciar ARQ-AI.bat`. |
| "No se encontro npm" | Instala Node.js **LTS** desde `nodejs.org`, cierra la ventana y vuelve a abrir `Iniciar ARQ-AI.bat`. |
| El navegador dice que no se puede conectar | Revisa que la ventana negra de `Iniciar ARQ-AI.bat` siga abierta. Si ya se cerro, vuelvela a abrir. |
| ARQ-AI avisa que el plano esta en `unitless` (sin unidades) | En AutoCAD ejecuta `UNITS`, selecciona las unidades correctas (p. ej. *Meters*), guarda el DXF y vuelvelo a subir. |
| Un contorno cerrado sale como "abierto" o con autointerseccion | En AutoCAD revisa con `PEDIT` / `OVERKILL` que la polilinea este realmente cerrada y no se cruce consigo misma. |
| Quieres pedir ayuda tecnica | En la esquina superior derecha de ARQ-AI pulsa **`Copiar diagnostico`** y pega ese texto. No incluye tu plano ni datos privados. |
| La interfaz dice que no hay IA disponible | Es normal si no tienes Ollama iniciado. El analisis DXF y las descargas de Excel/CSV siguen funcionando con normalidad. |
