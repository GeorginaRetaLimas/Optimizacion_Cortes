# Modelo del cuaderno: cómo dibujar la muestra paso a paso

Instrucciones para principiantes. Dibujaremos en una hoja de cuaderno el acomodo **manual** de la muestra que el programa carga con el botón **Cargar muestra del cuaderno**. Figura de referencia a escala: [`figuras/modelo_cuaderno.png`](figuras/modelo_cuaderno.png).

> **Qué es y qué no es este dibujo.** Es la referencia de **ese** acomodo manual: P1, P2 y P3 en las posiciones de abajo y un retazo R1. **No** es una fotografía ni una medición física (todavía no se ha hecho ninguna), y **no** es el óptimo global de merma. Durante la exposición el programa optimiza por su cuenta. Si encuentra otro acomodo, se muestran sus resultados reales y se explica la diferencia (sección 6).

Nota: el equipo pidió seguir el estilo del dibujo de referencia de otro equipo. Ese dibujo no está en el repositorio. Se siguió el estilo que se describió: rectángulos de colores con identificador y medidas, regla visible y espacio para anotar mediciones.

## 1. Material

- Hoja de cuaderno colocada horizontal (apaisada).
- Regla graduada en milímetros, lápiz, goma, sacapuntas.
- Colores: **azul** para piezas, **verde** para el retazo y **gris** para el resto (merma).
- Pluma negra fina para los identificadores y las medidas.

## 2. Datos de la muestra

Todas las medidas del dibujo están en **centímetros**. En el programa se capturan en **milímetros** (1 cm = 10 mm).

| Elemento | Dibujo (cm) | Programa (mm) |
|---|---|---|
| Hoja (rectángulo exterior) | 24 × 16 | 240 × 160 |
| Refilado (banda que se tira en cada borde) | 0.5 | 5 |
| Separación de corte (kerf) | 0.2 | 2 |
| Comienzo de las piezas desde el borde | 0.5 + 0.2 = 0.7 | 7 |
| Retazo mínimo | 6 × 4 | 60 × 40 |

Coordenadas desde la esquina **inferior izquierda** de la hoja (x hacia la derecha, y hacia arriba):

| ID | Qué es | x (cm) | y (cm) | Ancho (cm) | Alto (cm) | Termina en x | Termina en y | Color |
|---|---|---|---|---|---|---|---|---|
| P1 | pieza de MUESTRA-01 | 0.7 | 0.7 | 11 | 7 | 11.7 | 7.7 | azul |
| P2 | pieza de MUESTRA-01 | 11.9 | 0.7 | 11 | 7 | 22.9 | 7.7 | azul |
| P3 | pieza de MUESTRA-02 | 0.7 | 7.9 | 15 | 6 | 15.7 | 13.9 | azul |
| R1 | retazo recuperable | 15.9 | 7.9 | 7.4 | 7.4 | 23.3 | 15.3 | verde |

Comprobaciones rápidas de las separaciones:

- Entre P1 y P2: 11.9 − 11.7 = 0.2 cm (un kerf).
- Entre la fila de abajo y P3/R1: 7.9 − 7.7 = 0.2 cm.
- Entre P3 y R1: 15.9 − 15.7 = 0.2 cm.
- R1 llega hasta 23.3 y 15.3; más 0.2 de separación da 23.5 y 15.5: justo la línea de refilado (24 − 0.5 y 16 − 0.5).

## 3. Pasos para dibujar

1. **Rectángulo exterior.** Marca la esquina inferior izquierda dejando unos 2 cm de margen del papel. Traza 24 cm hacia la derecha y 16 cm hacia arriba. Escribe "Hoja 24 × 16 cm (240 × 160 mm)".
2. **Línea de refilado.** Mide 0.5 cm hacia adentro desde cada borde y traza un rectángulo **punteado** de 23 × 15 cm. Rotúlalo "refilado 0.5 cm".
3. **Inicio de piezas.** Desde la esquina, marca un punto en (0.7, 0.7): 0.5 de refilado + 0.2 de separación.
4. **P1.** Desde (0.7, 0.7) traza 11 cm a la derecha y 7 cm hacia arriba. Escribe dentro "P1 · 11 × 7 · MUESTRA-01".
5. **P2.** Deja 0.2 cm a la derecha de P1. Empieza en (11.9, 0.7) y traza 11 × 7. Escribe "P2 · 11 × 7 · MUESTRA-01".
6. **P3.** Deja 0.2 cm arriba de P1. Empieza en (0.7, 7.9) y traza 15 × 6. Escribe "P3 · 15 × 6 · MUESTRA-02".
7. **R1.** Deja 0.2 cm a la derecha de P3. Empieza en (15.9, 7.9) y traza 7.4 × 7.4. Escribe "R1 · retazo · 7.4 × 7.4".
8. **Colorea.** P1, P2 y P3 en azul; R1 en verde; todo lo demás dentro de la hoja (bandas de refilado, separaciones y tiras sobrantes) en gris.
9. **Regla visible.** Dibuja una regla graduada de 0 a 24 cm bajo la hoja **y** coloca la regla física junto al cuaderno en cada fotografía, para que la escala se pueda comprobar en la imagen.
10. **Tabla de mediciones.** Copia la tabla de la sección 5 a un lado del dibujo. Se llena **después**, midiendo el dibujo con la regla.

Consejos: traza primero con lápiz suave; mide siempre desde la esquina inferior izquierda (no desde la pieza anterior) para no acumular errores; repasa con pluma al final.

## 4. Desarrollo de las cuentas

### 4.1 Conversión de unidades

- 1 cm = 10 mm, así que 1 cm² = 10 mm × 10 mm = **100 mm²**.
- De mm² a cm² se divide entre 100. Ejemplo: 38 400 mm² ÷ 100 = 384 cm².

### 4.2 Áreas

| Concepto | Cuenta en cm | cm² | mm² |
|---|---|---|---|
| Hoja | 24 × 16 | **384** | 38 400 |
| P1 | 11 × 7 | 77 | 7 700 |
| P2 | 11 × 7 | 77 | 7 700 |
| P3 | 15 × 6 | 90 | 9 000 |
| Piezas | 77 + 77 + 90 | **244** | 24 400 |
| Retazo R1 | 7.4 × 7.4 | **54.76** | 5 476 |
| Merma | 384 − 244 − 54.76 | **85.24** | 8 524 |

### 4.3 Porcentajes (todos sobre el área de la hoja)

- Aprovechamiento = 244 / 384 × 100 = **63.5416667 %**
- Retazos = 54.76 / 384 × 100 = **14.2604167 %**
- Merma = 85.24 / 384 × 100 = **22.1979167 %**
- Comprobación: 63.5416667 + 14.2604167 + 22.1979167 = 100.0000001 ≈ 100 % (la diferencia es sólo por redondear a 7 decimales).

### 4.4 No sumar dos veces el kerf ni el refilado

La merma se obtiene **por diferencia**: hoja − piezas − retazo. Esa diferencia **ya incluye** la banda de refilado, las líneas de kerf y las tiras sobrantes. No hay que sumarles otra vez el kerf o el refilado.

Para entender de dónde salen los 85.24 cm² (esto es sólo un desglose; no se suma aparte):

| Parte de la merma | Cuenta | cm² |
|---|---|---|
| Banda de refilado | 384 − 23 × 15 = 384 − 345 | 39 |
| Separación de 0.2 entre la línea de refilado y la zona de piezas | 23 × 15 − 22.6 × 14.6 = 345 − 329.96 | 15.04 |
| Kerf entre piezas y tiras que no llegan a 6 × 4 | 329.96 − 244 − 54.76 | 31.20 |
| **Total** | 39 + 15.04 + 31.20 | **85.24** |

La zona de piezas mide 22.6 × 14.6 cm porque va de 0.7 a 23.3 en x y de 0.7 a 15.3 en y.

Ejemplos de tiras que son merma y no retazo: arriba de P3 queda una tira de 15.5 − 0.2 − 13.9 = 1.4 cm de alto (menor que 4 cm); a la derecha de P2 queda una tira de 23.5 − 0.2 − 22.9 = 0.4 cm de ancho.

## 5. Tabla para anotar mediciones reales

Se llena midiendo el dibujo (o la maqueta) con la regla. Hasta que alguien la llene, **no hay mediciones físicas**.

| Elemento | Medida esperada (cm) | Medida real (cm) | Diferencia | Midió | Revisó |
|---|---|---|---|---|---|
| Hoja, ancho | 24 | | | | |
| Hoja, alto | 16 | | | | |
| P1 ancho × alto | 11 × 7 | | | | |
| P2 ancho × alto | 11 × 7 | | | | |
| P3 ancho × alto | 15 × 6 | | | | |
| R1 ancho × alto | 7.4 × 7.4 | | | | |
| Separación P1–P2 | 0.2 | | | | |
| Inicio de P1 desde el borde (x, y) | 0.7, 0.7 | | | | |

Tolerancia sugerida para el dibujo a mano: ± 0.1 cm (1 mm). Si una medida se sale, anotar la causa (trazo grueso, regla mal apoyada, etc.).

## 6. Si el programa encuentra otro acomodo

El programa recibe exactamente estos datos (botón **Cargar muestra del cuaderno**) y después el equipo pulsa **Optimizar**. Puede pasar que:

- **Encuentre el mismo acomodo** (o uno equivalente con las mismas áreas): las cuentas de la pantalla **Cuentas verificables → Ver valores exactos** deben dar 38 400, 24 400, 5 476 y 8 524 mm².
- **Encuentre otro acomodo**: se muestran sus resultados reales. Para explicar la diferencia, comparen:
  - el área de piezas: siempre 24 400 mm² si coloca las tres piezas (no depende del acomodo);
  - el área de la hoja: 38 400 mm² (sólo hay una hoja en el inventario);
  - el retazo: depende de cómo queden los huecos. Si el sobrante queda partido en tiras menores que 60 × 40 mm, hay menos retazo y más merma; si queda un rectángulo más grande, hay más retazo y menos merma;
  - las piezas giradas (⟳90°): la hoja no tiene veta, así que el programa puede girarlas.
- **No coloque alguna pieza**: lo verían como "Plan parcial" con la orden pendiente; se explica con las medidas de la zona de colocación (226 × 146 mm).

Con una sola hoja, el aprovechamiento (piezas ÷ hoja) es el mismo para cualquier acomodo que coloque las tres piezas: 63.5416667 %. Lo que puede cambiar es cómo se reparte el resto entre retazo y merma.

En ningún caso se debe decir que el dibujo es "el óptimo", ni que el programa "falló" por dar otro acomodo: el objetivo de la aptitud combina varias cosas (merma, cola, retazos y material) y la heurística no garantiza el óptimo global.
