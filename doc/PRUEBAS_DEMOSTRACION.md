# Pruebas que se pueden repetir frente al profesor

Desde el 1 de diciembre de 2026 la demostración principal usa la **muestra del cuaderno** (prueba k, al final). Las pruebas a) a j) usan el caso maestro y siguen siendo válidas.

Cada prueba tiene datos, comandos o pasos de interfaz y el resultado esperado. Los esperados no salen solo del mismo algoritmo que produce el plan: el caso maestro se calcula a mano y con un verificador que no usa el motor; las políticas de hoja se comparan con una enumeración exacta independiente; el baseline usa un algoritmo de acomodo distinto.

Preparación (una vez, con el entorno del backend activado, desde la raíz del repositorio):

```bash
python optimizacion_cortes/demo/preparar_demo.py
python optimizacion_cortes/backend/app.py --db optimizacion_cortes/backend/data/demo.db
```

Abrir http://localhost:5000. Para repetir desde cero: `Ctrl + C`, volver a correr `preparar_demo.py` y arrancar de nuevo.

Ejecución automática de b) a i) en bases temporales (no toca la demo ni la base real):

```bash
python optimizacion_cortes/demo/escenarios/ejecutar_escenarios.py        # todas
python optimizacion_cortes/demo/escenarios/ejecutar_escenarios.py c f    # solo algunas
```

Resultado registrado el 30 de noviembre de 2026: 32 de 32 comprobaciones correctas (salida completa en `doc/evidencia/mediciones/escenarios.txt`).

---

## a) Caso maestro: cálculo independiente = web = medición física

Datos: `optimizacion_cortes/demo/caso_maestro/` (CSV y JSON). Cálculo a mano: [`CASO_MAESTRO_PROTOTIPO.md`](CASO_MAESTRO_PROTOTIPO.md), sección 3.

Interfaz:

1. Pestaña Planeación: la cola muestra OP-102 (URGENTE), OP-101, OP-103.
2. Pulsar **2 Optimizar**.
3. Comparar con la tabla a mano: 2 hojas nuevas, aprovechamiento 63 %, merma 29.8 %, retazos 7.1 % (1), 3 / 3 órdenes, 5 / 5 piezas, adherencia 100 %.
4. En **Cuentas verificables** pulsar **Ver valores exactos**: H001 = 38400 / 24000 / 0 / 14400; H002 = 38400 / 24400 / 5476 / 8524; columna Comprobación "✔ cuadra".
5. Abrir H002: retazo 74 × 74 mm arriba a la derecha.

Comandos:

```bash
python optimizacion_cortes/demo/preparar_demo.py --verificar           # la web reproduce la corrida congelada
python optimizacion_cortes/demo/verificar_caso_maestro.py              # 54 comparaciones mano-web sin usar el motor
```

Esperado: "C-0001: IGUAL a la corrida congelada", "C-0002: IGUAL…" y "54 comparaciones mano-web correctas". La columna física dice PENDIENTE hasta que se llene `doc/evidencia/caso_maestro/mediciones_fisicas.csv`.

## b) Falta de stock, pieza que no cabe, material incorrecto y entrada inválida

Interfaz (sobre la demo, antes de optimizar):

1. **+ Nueva orden**, tipo Manual: OP-201, Rojo / Liso / 1, una pieza 50 × 50. Aparece el aviso amarillo de RN-01 al capturarla.
2. **+ Nueva orden**: OP-202, Blanco / Liso / 1, pieza 300 × 200 (más grande que la hoja de 240 × 160).
3. **+ Nueva orden**: OP-203, Blanco / Liso / espesor 2, pieza 50 × 50.
4. **2 Optimizar**.
5. **1 Importar órdenes** con `optimizacion_cortes/demo/escenarios/ordenes_invalidas.csv`.

Esperado:

- Recuadro amarillo "Plan parcial: 3 orden(es) quedan pendientes…".
- OP-201 "Sin inventario del material"; OP-202 0 / 1 piezas, "Inventario insuficiente o piezas que no caben"; OP-203 "Sin inventario del material" (no se usan hojas de 1 mm para una orden de 2 mm).
- La importación muestra la tabla de errores con fila 2 cantidad (1.5 no se redondea), fila 3 ancho_final ("abc"), fila 4 tipo_persiana (no registrado), fila 5 prioridad; la fila 6 era válida y tampoco se carga.
- Si la cola solo tiene órdenes sin material: recuadro rojo "Sin solución material", porcentajes N/A, sin botones de descargar ni confirmar.

## c) La veta impide el giro; una hoja sin veta permite el giro necesario

Interfaz: **+ Nueva orden**, Manual, una pieza de 200 × 100 con "Veta paralela a: Alto".

- OP-301 en Madera / Veta / 1: la pieza tendría que ir con sus 200 mm en vertical, pero la zona de colocación mide 146 mm de alto. Esperado: pendiente, no se gira.
- OP-302 en Blanco / Liso / 1: esperado colocada con la marca ⟳90° en el plano y en la tabla.

## d) Kerf y refilado, sin solapes, límites y retazo mínimo

- En la plantilla 1:1 de H002 medir las tiras entre piezas: 2 mm; y del borde a la primera pieza: 7 mm.
- En la pestaña Parámetros cambiar "Retazo aprovechable: lado largo mínimo" a 80 y volver a optimizar. Esperado: ya no aparece el retazo de 74 × 74; cualquier retazo nuevo mide al menos 80 × 40; las cuentas siguen cuadrando.
- Pruebas automáticas: `test_layouts_are_geometrically_valid` (24 variantes), `test_trim_separation_modes`, `test_validator_checks_offcut_bounds_and_minimums`.

## e) Cambiar la cola: nuevo plan y métricas coherentes

Interfaz: arrastrar OP-103 al primer lugar (o usar ▲). Con la casilla de recálculo marcada se corre una simulación de 5 s; también se puede pulsar **2 Optimizar**.

Esperado: la corrida anterior queda obsoleta; ahora H001 es la hoja Blanca; las áreas globales no cambian (mismas piezas, mismas hojas: 76 800 / 48 400); la adherencia se recalcula sobre la nueva secuencia y la tabla por orden muestra en qué hoja termina cada una.

## f) Cambio durante el cálculo, plan obsoleto y doble confirmación

- Durante el cálculo: lo cubre el escenario automático `f` y `test_changes_during_optimization_are_rejected` (cinco variantes: lote, orden, parámetro, cola y pieza modificada directo en SQLite). Esperado: 409 "Los datos de entrada … cambiaron mientras se calculaba"; no se guarda la corrida. Para hacerlo a mano se puede poner T_max en 25 s, pulsar **Optimizar** en una pestaña del navegador y editar un lote en otra antes de que termine.
- Plan obsoleto: optimizar, luego editar cualquier lote en Inventario y volver a Planeación. Esperado: la corrida aparece "obsoleta" y no hay botón de confirmar; por API, confirmar devuelve 409.
- Doble confirmación: confirmar una corrida y repetir la petición (por ejemplo con `curl -X POST http://localhost:5000/api/corridas/1/confirmar` dos veces). Esperado: la segunda devuelve 409 y el inventario no vuelve a descontarse.

## g) Confirmar, pendientes parciales, alta de retazos y reutilización

Interfaz sobre la demo:

1. **2 Optimizar** y **Confirmar orden de corte** (C-0001). Mensaje: "2 hoja(s) descontadas y 1 retazo(s) dados de alta".
2. Inventario: MQ-BL-240 queda en 1, MQ-MA-240 en 0. En **Retazos** aparece RZ-C-0001-001 de 74 × 74.
3. **1 Importar órdenes** con `optimizacion_cortes/demo/caso_maestro/ordenes_segunda_corrida.csv` (OP-104).
4. **2 Optimizar**: C-0002 usa RZ-C-0001-001 (insignia "retazo"), 0 hojas nuevas, 1 retazo reutilizado, aprovechamiento 36.5 %.

Parcial: el escenario automático `g` carga OP-206 (4 piezas de 200 × 130 con 2 hojas Blancas); se cortan 2 y la orden sigue en la cola con 2 pendientes.

## h) OX, PMX, elitismo, paradas y tiempo

- Escenario automático `h`: OX y PMX producen hijos sin repetir ni perder piezas; con G_max = 3 la parada es "G_max alcanzado", con estancamiento = 2 es "Estancamiento"; la curva de aptitud nunca sube (elitismo).
- En la interfaz: pestaña Parámetros, cambiar "Operador de cruce" a PMX y optimizar; la tabla por material muestra generaciones y motivo de parada.
- Tiempo (RNF-01), 200 piezas y 50 hojas con 1, 2 y 4 materiales y extremo a extremo por la API:

```bash
cd optimizacion_cortes/backend
python scripts/medir_rendimiento.py --rapido
```

Resultado en el equipo de prueba (Intel Core i5-13420H, 12 hilos, Linux, Python 3.12.3) en [`LINEA_BASE_Y_EVIDENCIAS.md`](LINEA_BASE_Y_EVIDENCIAS.md). Alcance: el requisito aplica al motor; la generación del ZIP de planos es aparte y tarda más con muchas hojas.

## i) PNG y ZIP

- Escenario automático `i`: cada PNG mide 3300 × 2550 px a 300 DPI; el ZIP trae un PNG por hoja.
- Revisión visual de los elementos de RF-12, con los planos de `doc/evidencia/caso_maestro/` y un plano denso:

| Elemento de RF-12 | Dónde verlo |
|---|---|
| Encabezado: corrida, hoja, W × H, color, textura | franja azul superior |
| Flecha de veta | recuadro rojo "VETA DIRECCIONAL" (H001) o azul "SIN VETA" |
| Hoja a escala con piezas y kerf | dibujo central con cotas; la escala aproximada está al pie |
| Etiqueta: orden, tipo, medidas, rotación | dentro de cada pieza; ⟳90° si se giró |
| Color o trama por orden | colores distintos; trama si hay más de 12 órdenes |
| Retazo rayado verde, merma rayado gris | sí, con leyenda al pie |
| Pie: % aprovechamiento, % merma, total de piezas | franja gris inferior, más áreas en m² |

- Casos difíciles: `test_png_labels_and_table_never_drop_data` (etiquetas de 30 caracteres, 21 piezas, lamas de 89 mm, pieza girada). La tabla lateral agrupa piezas iguales y parte el texto en renglones; nunca lo corta. Si una pieza es tan pequeña que su etiqueta completa no cabe ni a 16 px, lleva solo su número y una nota roja remite a la tabla: es una alternativa a la etiqueta literal de RF-12 que debe aprobar el usuario (KPI 4).
- Impresión: imprimir H002 en carta al 100 % y la plantilla 1:1; medir la barra de control (100 mm ± 1). Anotar en `doc/evidencia/caso_maestro/mediciones_fisicas.csv` si la impresión se ve legible. Pendiente de hacer por el equipo.

## j) Usabilidad: tres pasos principales (RNF-03)

RNF-03 pide como máximo 3 clics para cargar una orden, lanzar la optimización y descargar los planos. La preparación inicial (registrar inventario, PIN y parámetros) no se cuenta porque se hace una vez.

Protocolo con una persona que no conozca el programa:

1. Dejar la demo en la etapa base y el archivo `ordenes_segunda_corrida.csv` en el Escritorio.
2. Pedir: "carga esta orden, optimiza y descarga los planos", sin dar más instrucciones.
3. Contar cada interacción y medir el tiempo:

| Paso | Interacciones esperadas | Real (llenar) | Tiempo (llenar) |
|---|---|---|---|
| Cargar la orden | 1 clic en **1 Importar órdenes** + elegir el archivo en el diálogo del sistema (1 doble clic o clic + Abrir) | | |
| Optimizar | 1 clic en **2 Optimizar** | | |
| Descargar planos | 1 clic en **3 Descargar planos (.zip)** (el navegador puede pedir dónde guardar) | | |

Conclusión honesta: dentro de la aplicación son 3 clics; el diálogo de archivos del sistema operativo agrega 1 o 2 interacciones que no controla la aplicación. Que los botones estén numerados no prueba usabilidad: hace falta este registro con al menos una persona externa. Pendiente de realizar.

## k) Muestra del cuaderno: cargar sin optimizar y comparar con el mismo criterio

Preparación: `cd optimizacion_cortes/backend` y `python app.py --demo`.

| Paso | Acción | Esperado |
|---|---|---|
| 1 | Planeación → **Cargar muestra del cuaderno** | "Muestra cargada. Pulsa Optimizar"; cola MUESTRA-01 (2 piezas) y MUESTRA-02 (1); "Aún no hay una simulación"; Historial vacío |
| 2 | Inventario | MUESTRA-CUADERNO 240 × 160 × 1 mm, Blanco / Liso, sin veta, cantidad 1 |
| 3 | Pulsar otra vez **Cargar muestra del cuaderno** | mismos registros, sin duplicados |
| 4 | Arrancar sin `--demo` (base real) | el botón aparece deshabilitado con la explicación; la API responde 403 y no escribe |
| 5 | **Optimizar** (a mano, en la exposición) | resultados reales; comparar con la referencia a mano de `MODELO_CUADERNO.md` |
| 6 | Comparación con el baseline | ambos planes con el mismo criterio de retazos; "comparable" sólo si colocan las mismas piezas |

Automático (bases temporales): `python -m pytest tests/test_muestra_cuaderno.py tests/test_retazos_comunes.py -v` → 24 pruebas.

