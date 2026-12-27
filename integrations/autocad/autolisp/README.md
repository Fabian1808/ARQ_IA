# ARQ-AI — Rutinas AutoLISP (Windows / AutoCAD)

Conjunto de comandos de **solo lectura** (no destructivos) para revisar planos directamente dentro de AutoCAD sin modificar el archivo DWG original.

## Compatibilidad

- **AutoCAD 2018 o superior** en Windows.
- **AutoCAD LT 2024 o superior** en Windows (versiones con soporte AutoLISP).

## Como cargar en AutoCAD (Windows)

1. Abre una **copia** de tu plano `.dwg` en AutoCAD.
2. Escribe el comando `APPLOAD` y presiona `Enter`.
3. Busca y selecciona:
   `integrations\autocad\autolisp\arqai_tools.lsp`
4. Haz clic en **Load / Cargar** (y acepta el aviso de seguridad si confias en el archivo).
5. *(Opcional)* Para que se cargue siempre al abrir AutoCAD, arrastralo al cuadro **Startup Suite / Contenido**.

## Comandos incluidos

| Comando | Que hace |
| --- | --- |
| `ARQ-INFO` | Resumen del archivo, version AutoCAD, `$INSUNITS`, total de entidades y capas usadas |
| `ARQ-LAYERS` | Inventario de capas (estado activa/apagada/congelada/bloqueada, color, tipo de linea y conteo) |
| `ARQ-AREAS` | Cuadro de areas y perimetros de polilineas cerradas (`LWPOLYLINE`), respetando `$INSUNITS` y arcos (*bulges*) |
| `ARQ-ROOMS` | Identificacion **asistida**: sugiere textos (`TEXT`/`MTEXT`) cuyo punto cae dentro de cada contorno cerrado |
| `ARQ-OPEN` | Lista polilineas abiertas (`LWPOLYLINE`) con handle, capa y longitud |
| `ARQ-DUP` | Detecta posibles duplicados (`LINE` / `LWPOLYLINE`) con tolerancia `0.0001`, sin borrar nada |
| `ARQ-EXPORT` | Exporta capas y polilineas a **JSON** o **CSV** eligiendo la ruta con dialogo de Windows |
| `ARQ-REPORT` | Genera un archivo **TXT** de observaciones y advertencias |

## Reglas de seguridad

- **Nunca borra, modifica ni guarda el DWG original.**
- **Nunca asume metros:** lee `$INSUNITS` y avisa si esta en `unitless`.
- **Contorno cerrado ≠ ambiente ni área útil:** todas las salidas incluyen esa advertencia.

## Estado de verificacion

- Validado estaticamente (parentesis balanceados, cadenas, los 8 comandos presentes y ausencia de comandos destructivos) mediante `pytest`.
- **No probado dentro de AutoCAD real** en el entorno Linux de desarrollo; probar primero sobre una copia de un `.dwg` de practica en Windows.
