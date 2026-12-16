# ADR-0003: Convenciones del motor geometrico determinista

- **Estado:** Aceptado
- **Fecha:** 2026-12-15
- **Responsable:** Propietario del proyecto ARQ-AI

## Contexto

Los Dias 6-8 requieren inventariar DXF, calcular areas/perimetros y detectar geometrias sospechosas. El Master Plan exige tratar arcos y bulges correctamente, registrar tolerancias, no unir contornos ambiguos y distinguir area geometrica de area util.

## Problema

Las polilineas DXF con arcos (bulge) admiten varias aproximaciones. Una implementacion incorrecta produce areas falsas o falsos positivos de autointerseccion, y una deteccion de duplicados sensible al vertice inicial genera ruido.

## Decision

1. **Bulge:** se interpreta como `tan(theta/4)`, con `theta` positivo en sentido antihorario. El centro, radio y barrido se calculan de forma exacta a partir de la cuerda y el bulge.
2. **Area:** shoelace del poligono de cuerdas mas, por cada arco, el area con signo del segmento circular `0.5 * R^2 * (theta - sin(theta))`. El area reportada es el valor absoluto; el signo se conserva en `area_signed` para trazabilidad de orientacion.
3. **Perimetro:** suma de longitudes de segmentos rectos y arcos (`R * |theta|`).
4. **Cierre:** solo la propiedad `closed` del DXF determina si una polilinea es cerrada. No se infiere cierre porque los extremos coincidan.
5. **Validez:** se rechaza el calculo de area para contornos con menos de 3 vertices, segmentos degenerados, area nula o autointersecciones. El resultado queda como `invalid` y el area/perimetro como `null`; se conserva la longitud del recorrido como dato auxiliar.
6. **Autointersecciones y superposiciones:** los arcos se linealizan con paso angular maximo de 5 grados para estos analisis. La limitacion se documenta y no se presenta como exacta.
7. **Duplicados:** se normaliza la geometria (rotaciones y sentido de recorrido, con inversion de bulges) a 6 decimales. Solo se reportan como advertencia; nunca se elimina ni se fusiona nada.
8. **Unidades:** se leen de `$INSUNITS`; si es 0 o desconocido no se convierten resultados y se emite advertencia. Nunca se asume metros.
9. **Alcance:** el area calculada es geometrica; no es area util ni identifica habitaciones. No se asocian nombres sin evidencia.

## Consecuencias

- Positivas: resultados reproducibles y contrastables con fixtures; no se inventan cotas ni se alteran archivos; las limitaciones son explicitas.
- Negativas: la deteccion de intersecciones con arcos es aproximada por linealizacion; el analisis de superposicion no realiza una interseccion poligonal exacta. Se documenta y puede refinarse en una fase posterior sin cambiar el contrato de salida.
- Requisito: ampliar la bateria de regresion con dibujos reales anonimizados cuando esten disponibles.
