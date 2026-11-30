# Caso maestro para el prototipo físico

La maqueta y su exposición son un requisito escolar del equipo. La ERS (`doc/proyecto.pdf`) no menciona maquetas: no fija materiales, medidas ni escala. Todo lo de este documento son decisiones del equipo para la clase y no forman parte del piloto industrial de dos semanas que pide la sección 6 de la ERS.

Objetivo: que la maqueta reproduzca exactamente el plano que entrega la aplicación, y que cualquier persona pueda comprobar las cuentas con lápiz, con la web y midiendo con regla.

## 1. Decisiones del caso

| Decisión | Valor | Motivo |
|---|---|---|
| Escala | 1:1. Se capturan en la web las medidas reales de la maqueta en mm | evita convertir kerf, refilado y umbrales; la web y la regla hablan de los mismos milímetros |
| Hojas | cartulina de 240 × 160 mm | caben a tamaño real en una carta (zona imprimible 267 × 181 mm), así la plantilla 1:1 sale en una sola hoja |
| Material "Blanco / Liso / 1 mm" | cartulina o cartón blanco sin veta | permite girar piezas (RN-02) |
| Material "Madera / Veta / 1 mm" | cartulina kraft o color madera con líneas paralelas al lado de 240 mm | representa una textura direccional: no se giran piezas |
| Espesor | se registra 1 mm para ambos | es una etiqueta de material; lo importante es que órdenes y hojas coincidan (RN-01) |
| Kerf | 2 mm, simulado | un cúter casi no quita material. Para representar la sierra se recorta una tira de 2 mm entre piezas: se cortan las dos líneas de la tira. No se usa kerf 0 para forzar coincidencias |
| Refilado | 5 mm por lado, separación "adicional" | las piezas empiezan a 5 + 2 = 7 mm del borde (lectura literal de RN-03) |
| Retazo mínimo | 60 × 40 mm (L_min × A_min) | con hojas de 240 × 160 un retazo de 74 × 74 sí califica y se puede reutilizar en la segunda corrida |
| Corte | guillotina | se hace con regla y cúter de borde a borde |
| Semilla | 7 | el plano se repitió idéntico con las semillas 1, 2, 3, 7 y 99 (prueba automática), así que no depende de una sola semilla |

Si en vez de 1:1 se quisiera representar una hoja industrial a escala 1:n, habría que dividir entre n TODAS las longitudes: hojas, piezas, kerf, refilado, L_min y A_min. Las áreas cambian por n². Ejemplo con 1:10: una hoja de 2440 × 1220 mm pasa a 244 × 122 mm, pero un kerf de 3 mm pasa a 0.3 mm, que no se puede recortar con cúter. Por eso el caso usa medidas propias de la maqueta y no una escala.

Un PNG de 300 DPI no es una plantilla 1:1 por tener 300 DPI: el plano normal ajusta el dibujo al recuadro de la hoja carta (para este caso la escala impresa es aproximadamente 1:1.3). La plantilla a tamaño real es el botón **1:1** (o `?plantilla=1`), que dibuja 1 mm de la hoja = 1 mm de papel e incluye una barra de control de 100 mm.

## 2. Datos de entrada

Archivos en `optimizacion_cortes/demo/caso_maestro/` (copia en `doc/evidencia/caso_maestro/entrada_*`):

- `parametros.json`: kerf 2, refilado 5, separación adicional, retazo 60 × 40, guillotina, apertura "ambas", aptitud normalizada, w1 1, w2 0.5, w3 0.3, w4 1, ventana 2, población 30, G_max 60, estancamiento 25, T_max 20 s, OX, semilla 7.
- `inventario.csv`: MQ-BL-240 (240 × 160, Blanco / Liso / 1, sin veta, 2 hojas, costo 10) y MQ-MA-240 (240 × 160, Madera / Veta / 1, con veta, 1 hoja, costo 15).
- `tipo_didactico.json`: tipo "Panel didáctico".
- `ordenes.csv`: OP-101, OP-102, OP-103.
- `ordenes_segunda_corrida.csv`: OP-104.

### Despiece didáctico de OP-101

Regla del tipo "Panel didáctico" (marcada como didáctica en su descripción; no es una fórmula de SprintWindow):

- holguras: `holgura_alto = 10`, `paneles = 2`
- componente Panel: ancho `W / paneles`, alto `H - holgura_alto`, cantidad `paneles`, veta paralela al ancho

Con W = 220 mm y H = 80 mm: ancho = 220 / 2 = 110 mm; alto = 80 − 10 = 70 mm; cantidad = 2. OP-101 son 2 piezas de 110 × 70 mm. Las fórmulas reales de persianas quedan como tarea de Ingeniería (no hay datos en la ERS para derivarlas).

### Cola

OP-102 es urgente y entra al frente. Cola final: 1 OP-102, 2 OP-101, 3 OP-103.

| Orden | Material | Piezas | Área de piezas |
|---|---|---|---|
| OP-102 | Madera / Veta | 2 × 100 × 120 | 24 000 mm² |
| OP-101 | Blanco / Liso | 2 × 110 × 70 | 15 400 mm² |
| OP-103 | Blanco / Liso | 1 × 150 × 60 | 9 000 mm² |

## 3. Cálculo a mano de la corrida C-0001

### 3.1 Zona de colocación

Borde = refilado + kerf = 5 + 2 = 7 mm. En cada hoja de 240 × 160 las piezas van en x ∈ [7, 233] e y ∈ [7, 153], es decir 226 × 146 mm = 32 996 mm².

### 3.2 Cuántas hojas hacen falta (cota)

RN-01 obliga a cortar OP-102 de Madera y OP-101 y OP-103 de Blanco, así que se necesita al menos 1 hoja de cada material. Si cada material cabe en una sola hoja, 2 hojas (76 800 mm²) es el mínimo posible de material. Falta comprobar que caben:

- Madera: dos piezas de 100 × 120 lado a lado ocupan 100 + 2 + 100 = 202 mm de ancho (≤ 226) y 120 mm de alto (≤ 146). Caben sin girar, como exige la veta.
- Blanco: dos piezas de 110 × 70 lado a lado ocupan 110 + 2 + 110 = 222 mm (≤ 226). Encima, separada 2 mm, la pieza de 150 × 60: alto total 70 + 2 + 60 = 132 mm (≤ 146). Caben.

Con esto el consumo de material de C-0001 es óptimo para este inventario: no se puede usar menos de una hoja por material. No se afirma que la colocación de los retazos sea la mejor posible.

### 3.3 Plano congelado (coordenadas en mm desde la esquina inferior izquierda)

Secuencia de corte: H001 primero porque contiene la orden urgente OP-102.

| Hoja | Lote | Elemento | x | y | ancho | alto | Girada |
|---|---|---|---|---|---|---|---|
| H001 | MQ-MA-240 (veta) | #1 OP-102 Panel | 7 | 7 | 100 | 120 | no |
| H001 | MQ-MA-240 (veta) | #2 OP-102 Panel | 109 | 7 | 100 | 120 | no |
| H002 | MQ-BL-240 | #1 OP-101 Panel | 7 | 7 | 110 | 70 | no |
| H002 | MQ-BL-240 | #2 OP-101 Panel | 119 | 7 | 110 | 70 | no |
| H002 | MQ-BL-240 | #3 OP-103 Pieza | 7 | 79 | 150 | 60 | no |
| H002 | MQ-BL-240 | Retazo recuperable | 159 | 79 | 74 | 74 | |

Comprobación de separaciones:

- H001: #1 termina en x = 107 y #2 empieza en 109: 2 mm = kerf. #2 termina en 209 ≤ 233. Alto: 7 + 120 = 127 ≤ 153.
- H002, fila de abajo: #1 termina en 117, #2 empieza en 119 (2 mm); #2 termina en 229 ≤ 233. La fila termina en y = 77.
- H002, fila de arriba: empieza en y = 79 (2 mm sobre la fila de abajo). #3 termina en x = 157; el retazo empieza en 159 (2 mm). El retazo termina en x = 159 + 74 = 233 e y = 79 + 74 = 153: toca el límite de la zona de colocación sin pasarlo.
- Retazo 74 × 74: lado largo 74 ≥ 60 y lado corto 74 ≥ 40, califica (RN-06).
- Sobrantes que no califican: en H001, a la derecha x ∈ [211, 233] (22 mm de ancho < 40) y arriba y ∈ [129, 153] (24 mm < 40). En H002, encima de #3, y ∈ [141, 153] (12 mm) y a la derecha de la fila de abajo, x ∈ [231, 233]. Todo eso es merma.

### 3.4 Áreas

| Hoja | A_material | A_piezas | A_retazos | A_merma = A_mat − A_piezas − A_retazos |
|---|---|---|---|---|
| H001 | 240 × 160 = 38 400 | 2 × 100 × 120 = 24 000 | 0 | 14 400 |
| H002 | 240 × 160 = 38 400 | 2 × 110 × 70 + 150 × 60 = 24 400 | 74 × 74 = 5 476 | 8 524 |
| Total | 76 800 | 48 400 | 5 476 | 22 924 |

Porcentajes (denominador = A_material):

| | Aprovechamiento | Retazos | Merma | Suma |
|---|---|---|---|---|
| H001 | 24 000 / 38 400 = 62.5000 % | 0 % | 14 400 / 38 400 = 37.5000 % | 100 % |
| H002 | 24 400 / 38 400 = 63.5417 % | 5 476 / 38 400 = 14.2604 % | 8 524 / 38 400 = 22.1979 % | 100 % |
| Global | 48 400 / 76 800 = 63.0208 % | 5 476 / 76 800 = 7.1302 % | 22 924 / 76 800 = 29.8490 % | 100 % |

De dónde sale la merma de H002 (8 524 mm²), para mostrar que nada se cuenta dos veces:

- banda de refilado fuera de la línea a 5 mm: 38 400 − 230 × 150 = 3 900 mm²;
- tira de kerf entre la línea de refilado y la zona de colocación: 230 × 150 − 226 × 146 = 1 504 mm²;
- dentro de la zona de colocación, lo que no es pieza ni retazo (kerf entre piezas y sobrantes chicos): 32 996 − 24 400 − 5 476 = 3 120 mm².
- 3 900 + 1 504 + 3 120 = 8 524 mm².

Para H001: 3 900 + 1 504 + (32 996 − 24 000) = 14 400 mm².

### 3.5 Cobertura y adherencia

Las 3 órdenes quedan completas (5 de 5 piezas). Terminación: OP-102 en H001; OP-101 y OP-103 en H002 (empate que se resuelve por la cola). Orden de terminación: OP-102, OP-101, OP-103, igual al de la cola. Desplazamiento 0 en las tres: adherencia 3 / 3 = 100 %.

### 3.6 Segunda corrida C-0002 (reutilización del retazo)

Al confirmar C-0001 el inventario queda: MQ-BL-240 con 1 hoja, MQ-MA-240 con 0 y un retazo nuevo RZ-C-0001-001 de 74 × 74 mm (Blanco / Liso / 1, sin veta). Luego se carga OP-104: 1 pieza de 50 × 40 mm Blanco.

El retazo se abre antes que una hoja nueva (RF-03). Su zona de colocación es [7, 67] × [7, 67] = 60 × 60 mm. La pieza va en (7, 7) y termina en (57, 47).

- A_material = 74 × 74 = 5 476 mm²; A_piezas = 50 × 40 = 2 000 mm²; sin retazos (a la derecha quedan 67 − 59 = 8 mm y arriba 67 − 49 = 18 mm, ambos menores que 40).
- A_merma = 5 476 − 2 000 = 3 476 mm².
- Aprovechamiento 2 000 / 5 476 = 36.5230 %; merma 63.4770 %; hojas nuevas 0; retazos reutilizados 1.

## 4. Secuencia de cortes para la maqueta (guillotina)

Cada "corte" de la sierra se simula quitando una tira de 2 mm: se marca con lápiz y se cortan sus dos bordes con cúter y regla metálica. Antes de cortar, imprime la plantilla 1:1 de cada hoja, verifica la barra de 100 mm y transfiere las líneas a la cartulina (o pega la plantilla encima).

H001 (Madera, flecha de veta paralela al lado de 240 mm):

1. Refilado: quitar 5 mm en los cuatro lados y luego la tira de kerf de 2 mm (en total 7 mm por lado). Queda 226 × 146.
2. Corte horizontal: quitar la tira y ∈ [127, 129]. Lo de arriba (24 mm) es merma.
3. Corte vertical: quitar x ∈ [107, 109]. Separa #1 y #2.
4. Corte vertical: quitar x ∈ [209, 211]. Lo de la derecha (22 mm) es merma.

H002 (Blanco):

1. Refilado igual que en H001.
2. Corte horizontal: quitar y ∈ [77, 79]. Separa la fila de abajo (#1, #2) de la de arriba (#3 y retazo).
3. Fila de abajo: quitar x ∈ [117, 119] (separa #1 y #2) y x ∈ [229, 231] (lo demás, 2 mm, es merma).
4. Fila de arriba: quitar x ∈ [157, 159] (separa #3 del retazo).
5. Sobre #3: quitar y ∈ [139, 141]; lo de arriba (12 mm) es merma. El retazo de 74 × 74 se guarda con su etiqueta RZ-C-0001-001.

C-0002 sobre el retazo RZ-C-0001-001: refilado de 7 mm en la izquierda y abajo, cortes en x ∈ [57, 59] e y ∈ [47, 49].

Cada pieza lleva escrito a lápiz: corrida, hoja, número y orden (por ejemplo "C-0001 H002 #3 OP-103"). Cada hoja lleva su código de lote y, la de madera, la flecha de veta.

## 5. Tabla de contraste mano, web y medición física

La tabla completa se genera con `python optimizacion_cortes/demo/verificar_caso_maestro.py`, que no usa el motor: lee la corrida congelada (`doc/evidencia/caso_maestro/C-0001.json` y `C-0002.json`), recalcula todo y lo compara con los valores a mano de la sección 3. La columna física se llena desde `doc/evidencia/caso_maestro/mediciones_fisicas.csv`; mientras esté vacía dice PENDIENTE.

Salida del verificador el 30 de noviembre de 2026 (las mediciones físicas aún no existen):

| Elemento | Esperado a mano | Calculado por web | Medido físicamente | Diferencia (mano−web) | Tolerancia | Resultado |
|---|---|---|---|---|---|---|
| C-0001 H001 ancho | 240 mm | 240 mm | PENDIENTE | 0 | ±0 mm / físico ±1 mm | OK · físico PENDIENTE |
| C-0001 H001 alto | 160 mm | 160 mm | PENDIENTE | 0 | ±0 mm / físico ±1 mm | OK · físico PENDIENTE |
| C-0001 H001 #1 OP-102 ancho | 100 mm | 100 mm | PENDIENTE | 0 | ±0 mm / físico ±1 mm | OK · físico PENDIENTE |
| C-0001 H001 #1 OP-102 alto | 120 mm | 120 mm | PENDIENTE | 0 | ±0 mm / físico ±1 mm | OK · físico PENDIENTE |
| C-0001 H001 #2 OP-102 ancho | 100 mm | 100 mm | PENDIENTE | 0 | ±0 mm / físico ±1 mm | OK · físico PENDIENTE |
| C-0001 H001 #2 OP-102 alto | 120 mm | 120 mm | PENDIENTE | 0 | ±0 mm / físico ±1 mm | OK · físico PENDIENTE |
| C-0001 H001 A_material | 38400 mm² | 38400 mm² | no aplica | 0 | ±1e-06 mm² | OK |
| C-0001 H001 A_piezas | 24000 mm² | 24000 mm² | no aplica | 0 | ±1e-06 mm² | OK |
| C-0001 H001 A_retazos | 0 mm² | 0 mm² | no aplica | 0 | ±1e-06 mm² | OK |
| C-0001 H001 A_merma | 14400 mm² | 14400 mm² | no aplica | 0 | ±1e-06 mm² | OK |
| C-0001 H001 aprovechamiento | 62.5 % | 62.5 % | no aplica | 0 | ±1e-09 % | OK |
| C-0001 H001 merma | 37.5 % | 37.5 % | no aplica | 0 | ±1e-09 % | OK |
| C-0001 H002 ancho | 240 mm | 240 mm | PENDIENTE | 0 | ±0 mm / físico ±1 mm | OK · físico PENDIENTE |
| C-0001 H002 alto | 160 mm | 160 mm | PENDIENTE | 0 | ±0 mm / físico ±1 mm | OK · físico PENDIENTE |
| C-0001 H002 #1 OP-101 ancho | 110 mm | 110 mm | PENDIENTE | 0 | ±0 mm / físico ±1 mm | OK · físico PENDIENTE |
| C-0001 H002 #1 OP-101 alto | 70 mm | 70 mm | PENDIENTE | 0 | ±0 mm / físico ±1 mm | OK · físico PENDIENTE |
| C-0001 H002 #2 OP-101 ancho | 110 mm | 110 mm | PENDIENTE | 0 | ±0 mm / físico ±1 mm | OK · físico PENDIENTE |
| C-0001 H002 #2 OP-101 alto | 70 mm | 70 mm | PENDIENTE | 0 | ±0 mm / físico ±1 mm | OK · físico PENDIENTE |
| C-0001 H002 #3 OP-103 ancho | 150 mm | 150 mm | PENDIENTE | 0 | ±0 mm / físico ±1 mm | OK · físico PENDIENTE |
| C-0001 H002 #3 OP-103 alto | 60 mm | 60 mm | PENDIENTE | 0 | ±0 mm / físico ±1 mm | OK · físico PENDIENTE |
| C-0001 H002 retazo ancho | 74 mm | 74 mm | PENDIENTE | 0 | ±0 mm / físico ±1 mm | OK · físico PENDIENTE |
| C-0001 H002 retazo alto | 74 mm | 74 mm | PENDIENTE | 0 | ±0 mm / físico ±1 mm | OK · físico PENDIENTE |
| C-0001 H002 A_material | 38400 mm² | 38400 mm² | no aplica | 0 | ±1e-06 mm² | OK |
| C-0001 H002 A_piezas | 24400 mm² | 24400 mm² | no aplica | 0 | ±1e-06 mm² | OK |
| C-0001 H002 A_retazos | 5476 mm² | 5476 mm² | no aplica | 0 | ±1e-06 mm² | OK |
| C-0001 H002 A_merma | 8524 mm² | 8524 mm² | no aplica | 0 | ±1e-06 mm² | OK |
| C-0001 H002 aprovechamiento | 63.5417 % | 63.5417 % | no aplica | 0 | ±1e-09 % | OK |
| C-0001 H002 merma | 22.1979 % | 22.1979 % | no aplica | 0 | ±1e-09 % | OK |
| C-0001 GLOBAL A_material | 76800 mm² | 76800 mm² | no aplica | 0 | ±1e-06 mm² | OK |
| C-0001 GLOBAL A_piezas | 48400 mm² | 48400 mm² | no aplica | 0 | ±1e-06 mm² | OK |
| C-0001 GLOBAL A_retazos | 5476 mm² | 5476 mm² | no aplica | 0 | ±1e-06 mm² | OK |
| C-0001 GLOBAL A_merma | 22924 mm² | 22924 mm² | no aplica | 0 | ±1e-06 mm² | OK |
| C-0001 GLOBAL aprovechamiento | 63.0208 % | 63.0208 % | no aplica | 0 | ±1e-09 % | OK |
| C-0001 GLOBAL retazos | 7.13021 % | 7.13021 % | no aplica | 8.88178e-16 | ±1e-09 % | OK |
| C-0001 GLOBAL merma | 29.849 % | 29.849 % | no aplica | 0 | ±1e-09 % | OK |
| C-0001 GLOBAL adherencia | 100 % | 100 % | no aplica | 0 | ±1e-09 % | OK |
| C-0002 H001 ancho | 74 mm | 74 mm | PENDIENTE | 0 | ±0 mm / físico ±1 mm | OK · físico PENDIENTE |
| C-0002 H001 alto | 74 mm | 74 mm | PENDIENTE | 0 | ±0 mm / físico ±1 mm | OK · físico PENDIENTE |
| C-0002 H001 #1 OP-104 ancho | 50 mm | 50 mm | PENDIENTE | 0 | ±0 mm / físico ±1 mm | OK · físico PENDIENTE |
| C-0002 H001 #1 OP-104 alto | 40 mm | 40 mm | PENDIENTE | 0 | ±0 mm / físico ±1 mm | OK · físico PENDIENTE |
| C-0002 H001 A_material | 5476 mm² | 5476 mm² | no aplica | 0 | ±1e-06 mm² | OK |
| C-0002 H001 A_piezas | 2000 mm² | 2000 mm² | no aplica | 0 | ±1e-06 mm² | OK |
| C-0002 H001 A_retazos | 0 mm² | 0 mm² | no aplica | 0 | ±1e-06 mm² | OK |
| C-0002 H001 A_merma | 3476 mm² | 3476 mm² | no aplica | 0 | ±1e-06 mm² | OK |
| C-0002 H001 aprovechamiento | 36.523 % | 36.523 % | no aplica | 7.10543e-15 | ±1e-09 % | OK |
| C-0002 H001 merma | 63.477 % | 63.477 % | no aplica | 0 | ±1e-09 % | OK |
| C-0002 GLOBAL A_material | 5476 mm² | 5476 mm² | no aplica | 0 | ±1e-06 mm² | OK |
| C-0002 GLOBAL A_piezas | 2000 mm² | 2000 mm² | no aplica | 0 | ±1e-06 mm² | OK |
| C-0002 GLOBAL A_retazos | 0 mm² | 0 mm² | no aplica | 0 | ±1e-06 mm² | OK |
| C-0002 GLOBAL A_merma | 3476 mm² | 3476 mm² | no aplica | 0 | ±1e-06 mm² | OK |
| C-0002 GLOBAL aprovechamiento | 36.523 % | 36.523 % | no aplica | 7.10543e-15 | ±1e-09 % | OK |
| C-0002 GLOBAL retazos | 0 % | 0 % | no aplica | 0 | ±1e-09 % | OK |
| C-0002 GLOBAL merma | 63.477 % | 63.477 % | no aplica | 0 | ±1e-09 % | OK |
| C-0002 GLOBAL adherencia | 100 % | 100 % | no aplica | 0 | ±1e-09 % | OK |

Verificación independiente: 54 comparaciones mano-web correctas; geometría (kerf 2 mm, borde 7 mm, retazos >= 60x40) correcta.
Mediciones físicas pendientes: 20 (llenar doc/evidencia/caso_maestro/mediciones_fisicas.csv).

## 6. Tolerancias

Se definen por separado porque tienen causas distintas:

| Tipo | Tolerancia | Justificación |
|---|---|---|
| Numérica, mano contra web, áreas | ±0.000001 mm² | la web calcula en punto flotante de doble precisión; con medidas enteras en mm el resultado debe ser exacto salvo error de redondeo binario |
| Numérica, mano contra web, porcentajes | ±0.000000001 puntos | mismo motivo |
| Medidas de piezas y retazos en la web | exactas (±0) | son datos de entrada o sumas de enteros |
| Redondeo de presentación | ±0.05 puntos porcentuales en pantalla y plano (1 decimal); ±0.005 con 2 decimales en las cuentas | solo afecta lo que se muestra; los valores completos están en el reporte CSV |
| Física, longitudes | ±1 mm por medida | regla milimetrada (lectura ±0.5 mm) más la desviación típica de un corte con cúter guiado por regla (±0.5 mm) |
| Física, tira de kerf | se acepta entre 1.5 y 2.5 mm | se dibuja con lápiz de 0.5 mm; lo importante es que las piezas conserven su medida |

Las áreas físicas no se miden directamente: se calculan con las longitudes medidas. Con ±1 mm en cada lado, el área de una pieza de 110 × 70 puede variar unos ±181 mm² (110 + 70 + 1), así que se juzga por longitudes y no por área.

## 7. Registro físico (pendiente)

Nada en el repositorio indica que la maqueta ya se haya construido. Cuando se construya:

1. Llenar `doc/evidencia/caso_maestro/mediciones_fisicas.csv` (columna `medido_mm`, quién midió, quién revisó y nombre de la foto).
2. Guardar las fotos en `doc/evidencia/caso_maestro/fotos/` con estos nombres:
   - `01_hojas_marcadas_antes_de_cortar.jpg`
   - `02_plantilla_1a1_barra_100mm.jpg` (regla junto a la barra de control)
   - `03_H001_cortada.jpg`, `04_H002_cortada.jpg`
   - `05_retazo_RZ-C-0001-001.jpg`
   - `06_C-0002_pieza_en_retazo.jpg`
   - `07_medicion_pieza_ejemplo.jpg`
3. Ejecutar otra vez el verificador; cada medida debe salir "físico OK". Si alguna sale "FUERA", anotar la causa en `observaciones` y repetir esa pieza.

Materiales estimados (los costos se cotizan, no se inventan):

| Material | Cantidad | Medida | Costo |
|---|---|---|---|
| Cartulina o cartón blanco | 2 hojas + 1 de repuesto | al menos 240 × 160 mm | por cotizar |
| Cartulina kraft o color madera | 1 hoja + 1 de repuesto | al menos 240 × 160 mm | por cotizar |
| Hojas carta para imprimir plantillas | 4 | carta | por cotizar |
| Cúter, regla metálica de 30 cm, base de corte, lápiz 0.5, marcador fino | 1 juego | | por cotizar |

Criterio de aceptación de la maqueta: todas las medidas dentro de ±1 mm, piezas etiquetadas con su ID, ninguna pieza de madera girada respecto a la flecha de veta, el retazo de 74 × 74 guardado y usado en C-0002, y fotos con los nombres anteriores.

## 8. Si el profesor pide una persiana ensamblada

Queda registrado como tarea adicional por validar, fuera de la demostración de corte. Propuesta mínima: unir con cinta las dos piezas de OP-101 (Panel didáctico 220 × 80, dos paneles de 110 × 70) para mostrar cómo el despiece reconstruye la medida final. Esto no valida ninguna fórmula industrial: el traslape, los herrajes y las holguras reales los define Ingeniería de SprintWindow.
