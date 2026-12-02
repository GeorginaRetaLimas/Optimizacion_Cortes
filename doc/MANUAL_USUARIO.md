# Manual de uso del sistema de optimización de cortes

Este manual está escrito para alguien que nunca ha visto el programa. Usa los nombres reales de las pestañas y botones. Todas las rutas se escriben desde la raíz del repositorio (la carpeta `Optimizacion_Cortes`, donde está este `doc/`).

Contenido:

1. Qué problema resuelve
2. Qué existe y qué falta
3. Glosario
4. Mapa de archivos
5. Instalación y arranque
6. Uso paso a paso
7. Cómo leer los números
8. Datos exactos para la demostración
9. Mensajes de error y cómo recuperarse
10. Base de demostración: preparar, reiniciar y respaldo
11. El algoritmo genético explicado sin fórmulas
12. Diferencias frente a la ERS
13. Qué se puede afirmar y qué sigue pendiente
14. Desarrollo (solo para quien modifica el código)

---

## 1. Qué problema resuelve

SprintWindow fabrica persianas de PVC. Cada persiana se arma con piezas rectangulares que se cortan de hojas de PVC de distintos tamaños. Si las piezas se acomodan mal, sobra mucho material que ya no sirve (merma). Si se acomodan solo pensando en el material, las órdenes urgentes pueden salir tarde.

El programa recibe dos listas, el inventario de hojas y la cola de órdenes, y decide qué pieza va en qué hoja, en qué posición y si se gira. Entrega un plano PNG por hoja para el operario. La especificación completa es la ERS v1.0 en [`doc/proyecto.pdf`](proyecto.pdf) (copia en texto: [`doc/proyecto.md`](proyecto.md)).

## 2. Qué existe y qué falta

Existe y funciona:

- Inventario de hojas y retazos, con captura manual e importación de `.csv` y `.xlsx`.
- Cola de órdenes con prioridad, reordenamiento con flechas o arrastrando, y despiece automático por fórmulas.
- Motor con algoritmo genético que respeta material, veta, kerf, refilado, tipo de corte y retazos mínimos.
- Simulación con métricas, cuentas verificables por hoja, comparación contra un acomodo de referencia, planos PNG, ZIP, plantilla 1:1 para la maqueta y confirmación que actualiza el inventario.
- Un caso maestro pequeño, congelado y verificado a mano, para construir la maqueta.

Falta (no se puede resolver solo con software):

- Las fórmulas reales de despiece de SprintWindow. Las que trae el programa son de referencia y la del caso maestro es didáctica.
- El dato histórico de merma del corte manual, necesario para medir el KPI de reducción del 12 al 18 %.
- El piloto de dos semanas en planta y la aprobación de supervisores y operarios.
- Construir y medir la maqueta física (tarea del equipo, ver [`PLAN_CINCO_INTEGRANTES.md`](PLAN_CINCO_INTEGRANTES.md)).

## 3. Glosario

| Término | Significado en el programa |
|---|---|
| Hoja | Lámina de PVC nueva. Se registra por lote: código, ancho, alto, espesor, color, textura, veta, cantidad y costo. |
| Retazo | Sobrante rectangular de un corte anterior que se guarda para reutilizarlo. El programa lo usa antes que una hoja nueva. |
| Lote | Grupo de hojas iguales con un mismo código, por ejemplo `MQ-BL-240` con cantidad 2. |
| Pieza | Rectángulo que hay que cortar, con ancho y alto en mm. |
| Orden | Pedido de un cliente: tipo de persiana, medidas, cantidad, material y prioridad. Se convierte en piezas. |
| Despiece | Regla que traduce una persiana (ancho W, alto H) a sus piezas. |
| Material | Combinación de color, textura y espesor. Una pieza solo se corta de una hoja del mismo material (RN-01). |
| Veta direccional | La textura tiene dirección (por ejemplo madera). En esas hojas las piezas no se giran (RN-02). La veta corre a lo largo del ancho de la hoja. |
| Kerf | Ancho que se come la sierra en cada corte. El programa deja esa separación entre piezas (RN-03). |
| Refilado | Banda que se recorta en todo el borde de la hoja porque suele venir dañado. |
| Separación de refilado | "Adicional": además del refilado se deja un kerf antes de la primera pieza (lectura literal de RN-03, valor por defecto). "Incluida": el kerf cae dentro de la banda de refilado. |
| Guillotina | Cada corte atraviesa la hoja de lado a lado (sierra seccionadora). |
| Anidamiento libre | Las piezas se acomodan sin esa restricción (router CNC). |
| Merma | Área de la hoja que no es pieza ni retazo recuperable: refilado, kerf y sobrantes chicos. |
| Corrida | Una ejecución del optimizador. Se llama C-0001, C-0002, etc. Puede estar simulada, confirmada u obsoleta. |
| Simulada | Plan calculado que todavía no cambia el inventario. |
| Confirmada | Plan aceptado: se descontó inventario, se dieron de alta retazos y se registraron piezas cortadas. |
| Obsoleta | Plan que ya no corresponde a los datos actuales porque algo cambió. No se puede confirmar. |
| Adherencia a la cola | Porcentaje de órdenes completadas que salen sin que las rebasen más órdenes posteriores que la ventana de tolerancia (KPI 3, exige más de 95 %). |
| Baseline | Acomodo de referencia por franjas, hecho con otro algoritmo, para comparar la merma con las mismas entradas. |

## 4. Mapa de archivos

```
Optimizacion_Cortes/
  README.md                        presentación y enlaces
  doc/
    proyecto.pdf, proyecto.md      ERS v1.0 (fuente contractual)
    MANUAL_USUARIO.md              este manual
    MATRIZ_TRAZABILIDAD.md         estado de cada RN, RF, RNF y KPI
    LINEA_BASE_Y_EVIDENCIAS.md     comandos ejecutados, entorno y resultados
    FIDELIDAD_MOTOR_ERS.md         motor contra la ERS: aptitud, veta, refilado, hojas
    CASO_MAESTRO_PROTOTIPO.md      caso de la maqueta con cálculos a mano
    PRUEBAS_DEMOSTRACION.md        pruebas a) a j) para repetir frente al profesor
    GUION_DEMOSTRACION.md          guion minuto a minuto de la exposición
    PLAN_CINCO_INTEGRANTES.md      tareas, responsables y bloques de exposición
    CHECKLIST_CUMPLIMIENTO.md      lista de lo pedido en los dos archivos de revisión
    evidencia/                     corridas congeladas, planos, capturas y mediciones
  optimizacion_cortes/
    backend/                       servidor Python (Flask) y motor
      app.py                       API y servidor de la interfaz
      cortes/                      motor: packing, ga, optimizer, baseline, validate, render...
      scripts/                     mediciones: rendimiento, políticas de hoja, referencia exacta
      tests/                       pruebas automáticas (pytest)
      data/cortes.db               base REAL (no se sube al repositorio)
      data/demo.db                 base de DEMOSTRACIÓN (se crea con el script de demo)
    frontend/                      interfaz React; dist/ es la versión compilada que se sirve
    demo/
      caso_maestro/                datos del caso maestro (CSV, JSON)
      escenarios/                  escenarios b) a i) y archivo de entrada inválida
      preparar_demo.py             crea o reinicia SOLO la base de demostración
      verificar_caso_maestro.py    verificación independiente (no usa el motor)
    doc/DECISIONES.md              cómo se interpretaron los puntos abiertos de la ERS
```

## 5. Instalación y arranque

### Requisitos

- Python 3.10 o superior (comprobado con Python 3.12.3).
- Node.js 18 o superior solo si se modifica la interfaz React (comprobado con Node 22.19).
- Conexión a internet la primera vez, para instalar dependencias.

La interfaz compilada está en `optimizacion_cortes/frontend/dist`. Si esa carpeta no existe en tu copia, sigue el apartado 14 para compilarla una vez.

### Linux o macOS

Desde la raíz del repositorio:

```bash
cd optimizacion_cortes/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

### Windows (PowerShell)

PowerShell 5 no acepta `&&`; escribe cada comando en su propia línea:

```powershell
cd optimizacion_cortes\backend
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Si PowerShell no deja activar el entorno: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` y vuelve a intentar. En `cmd.exe` se activa con `.venv\Scripts\activate.bat`.

### Abrir y detener

Al arrancar, la terminal muestra qué base usa y la dirección. Abre **http://localhost:5000** en el navegador. Para detener el servidor, `Ctrl + C` en esa terminal.

Opciones de `app.py`:

| Opción | Uso | Valor por defecto |
|---|---|---|
| `--db RUTA` | archivo SQLite a usar | `SPRINTWINDOW_DB` o `backend/data/cortes.db` |
| `--port N` | puerto | `PORT` o 5000 |
| `--host H` | `0.0.0.0` para abrirlo desde otra computadora de la red | `127.0.0.1` (solo este equipo) |
| `--demo` | usa la base de demostración separada `backend/data/demo_cuaderno.db` y habilita el botón **Cargar muestra del cuaderno** (apartado 10). No abre `cortes.db` | apagado |

El PIN de administrador (pestañas Despiece y Parámetros) es `1234` salvo que se defina la variable `SPRINTWINDOW_ADMIN_PIN`.

### Uso normal frente a desarrollo

Para usar el programa solo hace falta Python y lo anterior. Node.js, `npm` y `pytest` son para quien modifica o prueba el código (apartado 14).

## 6. Uso paso a paso

El flujo corto de la ERS (RNF-03) son tres botones numerados en la pestaña Planeación: **1 Importar órdenes**, **2 Optimizar**, **3 Descargar planos (.zip)**. Antes hay una preparación que se hace una sola vez: registrar el inventario y, si se usan, las reglas de despiece y los parámetros.

Arriba de la cola está la tarjeta **Demostración** con el botón **Cargar muestra del cuaderno**. Sólo se habilita cuando el servidor se inició con `--demo`; carga inventario, pedidos y parámetros de la muestra y **no** optimiza (ver apartados 8.1 y 10.1). En el uso normal se ignora.

### 6.1 Inventario (pestaña Inventario)

Para qué: el motor solo puede cortar de lo que está registrado. Sin hojas del material de una orden, esa orden queda pendiente.

- Subpestaña **Hojas**, botón **+ Nuevo lote**: llena código, ancho, alto, espesor, color, textura, cantidad, costo (opcional) y la casilla de veta direccional. Pulsa **Guardar**.
- Carga masiva: en **Carga masiva (.csv / .xlsx)** pulsa **Seleccionar archivo…**. El servidor revisa todo el archivo. Si hay errores, aparece una tabla con fila, campo y problema y no se carga nada. Si no hay errores, aparece **Cargar al sistema**. Si un código ya existe, se actualiza.
- Subpestaña **Retazos**, botón **+ Registrar retazo**: para dar de alta un sobrante medido a mano (RF-03). Los retazos de cortes confirmados aparecen solos con código `RZ-C-xxxx-nnn`.
- Las cantidades deben ser enteras. 2.5 hojas es un error; el programa no redondea.

### 6.2 Órdenes y despiece (pestaña Planeación, columna izquierda)

Para qué: la cola dice qué hay que cortar y en qué orden se entrega.

- **1 Importar órdenes**: elige un `.csv` o `.xlsx`. Si el archivo no tiene errores se carga en ese mismo clic; si tiene, se muestra la tabla de errores y no se carga nada. **Plantilla .xlsx** y **Plantilla .csv** descargan archivos de ejemplo con las columnas correctas.
- **+ Nueva orden**: formulario con número, cliente, prioridad, tipo de persiana, color, textura y espesor. Con un tipo registrado (Vertical, Enrollable, Panel japonés o el didáctico de la demo) se capturan ancho y alto finales y la cantidad de persianas; abajo aparece el despiece calculado. Con **Manual (piezas con medida)** se escriben las piezas una por una con **+ Agregar pieza**, incluido "Veta paralela a" (ancho o alto de la pieza). Si no hay hojas de ese material aparece un aviso amarillo. Se guarda con **Agregar a la cola**.
- Las órdenes urgentes entran detrás de las urgentes que ya estaban.
- Reordenar: flechas ▲ ▼ o arrastrar desde ⠿. Con la casilla **Recalcular el impacto automáticamente al reordenar (5 s)** marcada, el programa hace una simulación rápida y muestra la diferencia ("+0.3 pts vs. antes").
- ✎ edita y ✕ borra. Si la orden ya tiene piezas cortadas, solo se pueden cambiar cliente y prioridad. Si cambias solo datos administrativos, las piezas guardadas no se recalculan aunque las reglas de despiece hayan cambiado.

### 6.3 Reglas de despiece (pestaña Despiece, pide PIN)

Para qué: convertir medidas finales en piezas sin tocar código (RF-06). Cada tipo tiene holguras con nombre y componentes con fórmulas de ancho, alto y cantidad. Variables: `W`, `H`, las holguras y `ceil floor round min max`. La sección **Prueba** muestra el resultado con un W y H de ejemplo. Botones: **+ Tipo**, **+ Holgura**, **+ Componente**, **Guardar tipo**, **Eliminar tipo**. Las fórmulas precargadas son de referencia, no de SprintWindow.

### 6.4 Parámetros (pestaña Parámetros, pide PIN)

Para qué: ajustar el proceso y el motor (RF-09). Se guardan con **Guardar parámetros**; al guardar, las simulaciones previas quedan obsoletas.

| Parámetro | Qué hace |
|---|---|
| Kerf (mm) | separación entre piezas |
| Margen de refilado por lado (mm) | banda que se descarta en el borde |
| Separación respecto al refilado | "Adicional" (por defecto) o "Incluida"; ver glosario |
| Retazo aprovechable: lado largo y lado corto mínimos (mm) | L_min y A_min de RN-06 |
| Tipo de corte | Guillotina (sierra) o Anidamiento libre (CNC) |
| Apertura de hojas nuevas | "Probar ambas y quedarse con la mejor" (por defecto), "Hoja más grande primero" o "Hoja más pequeña que sirva". Los retazos siempre se usan primero |
| w1 a w4, ventana de tolerancia, peso urgente | pesos de la aptitud; w2 es "prioridad de cola frente al ahorro" |
| Fórmula de aptitud | "Normalizada + w4" (por defecto) o "Literal de la ERS" |
| Penalizar piezas sin colocar | Sí (por defecto) o No |
| Población, G_max, generaciones sin mejora, T_max, cruce OX/PMX, probabilidades, semilla | control del algoritmo genético. La semilla es un entero de 0 a 4294967295 o vacío |

### 6.5 Optimizar (botón 2)

Para qué: calcular el plan. El motor separa por material, corre el algoritmo genético para cada material y arma la secuencia de corte. Tarda como máximo el tiempo límite (25 s por defecto). Mientras calcula, la interfaz sigue respondiendo; si alguien cambia el inventario, la cola o los parámetros durante el cálculo, el plan se descarta con el mensaje "Los datos de entrada … cambiaron mientras se calculaba" y hay que volver a pulsar **Optimizar**.

### 6.6 Interpretar el resultado

La corrida aparece a la derecha:

- Estado del plan. Un recuadro rojo "Sin solución material" indica que no se colocó ninguna pieza: los porcentajes salen como N/A y no hay botones de descarga ni de confirmación. Un recuadro amarillo "Plan parcial" indica que algunas órdenes quedan pendientes.
- **Métricas proyectadas**: hojas nuevas, retazos reutilizados, aprovechamiento, merma, retazos, órdenes cubiertas con cobertura, piezas colocadas, pendientes, adherencia (con el número de órdenes que forman el denominador y la ventana), adherencia estricta y costo de merma.
- **Planos de corte**: miniaturas en orden de corte H001, H002… Clic para ver el plano completo. **PNG** descarga una hoja; **1:1** (solo hojas que caben en carta) descarga la plantilla a tamaño real.
- **Cuentas verificables**: tabla por hoja con todas las áreas; **Ver valores exactos** muestra los mm² sin redondear y **Descargar reporte (.csv)** baja la misma tabla.
- **Comparación con un acomodo de referencia (baseline)**: merma del baseline contra la del algoritmo, diferencia en puntos, reducción relativa, diferencia de aprovechamiento y material que el AG deja de usar. Los dos planes clasifican sus sobrantes con el **mismo criterio** (corrección del 1 de diciembre de 2026, ver [`REPORTE_TECNICO.md`](REPORTE_TECNICO.md) §5) y sólo se comparan si colocan **exactamente las mismas piezas**; si no, aparece "No comparable" con el motivo. Pueden empatar.
- **Detalle por material y por orden**: generaciones, motivo de parada, convergencia, rotación (por hoja si el material mezcla hojas con y sin veta), en qué hoja termina cada orden y cuántas posiciones se atrasó.

### 6.7 Planos (botón 3)

**3 Descargar planos (.zip)** baja un PNG por hoja (3300 × 2550 px a 300 DPI, carta horizontal). Cada plano trae encabezado con corrida, hoja, lote, medidas, color, textura, espesor, kerf y refilado; recuadro de veta con flecha; la hoja dibujada con cotas y línea de refilado; cada pieza con número, orden, tipo, medidas y ⟳90° si está girada; retazos con rayado verde y merma con rayado gris; tabla lateral completa; y al pie los porcentajes, las áreas en m² y la escala aproximada del dibujo. Si una pieza es demasiado pequeña para su etiqueta completa, lleva solo su número y una nota roja remite a la tabla.

El plano normal NO es una plantilla a tamaño real: el dibujo se ajusta al papel. Para la maqueta se usa el botón **1:1**. Imprime al 100 % ("tamaño real", sin "ajustar a página") y comprueba con una regla que la barra de control mida 100 mm.

### 6.8 Confirmar

**Confirmar orden de corte** pide confirmación y, en una sola transacción:

1. descuenta del inventario cada hoja y retazo usado;
2. da de alta cada retazo recuperable como lote nuevo `RZ-C-0001-001`, etc., con el mismo material y veta;
3. registra las piezas cortadas; una orden completa sale de la cola y una parcial se queda con las piezas que faltan;
4. marca la corrida como confirmada.

Se rechaza si la corrida no tiene hojas, si ya se confirmó, o si cambió cualquier dato desde la simulación (el programa compara una huella SHA-256 de las entradas).

### 6.9 Historial

Lista de corridas con fecha (UTC), estado, hojas, aprovechamiento, merma y órdenes cubiertas, con aviso "sin solución" o "parcial". **Ver planos** abre una corrida antigua; **← Volver al historial** regresa.

## 7. Cómo leer los números

Todas las áreas usan como denominador el área bruta de las hojas y retazos usados (ancho × alto completos):

```
A_material = A_piezas + A_retazos + A_merma
aprovechamiento = 100 · A_piezas / A_material
retazos         = 100 · A_retazos / A_material
merma           = 100 · A_merma / A_material
```

Las tres partes suman 100 %. La merma se calcula por diferencia, así que el kerf y el refilado no se cuentan dos veces y los rectángulos no se suman si se traslapan (el validador impide traslapes).

Área bruta frente a área útil: el **área de colocación** que aparece en las cuentas es la zona interior donde pueden ir piezas: (ancho − 2·borde) × (alto − 2·borde), con borde = refilado + kerf en modo "adicional". La diferencia entre el área bruta y la de colocación es parte de la merma.

Merma frente a sobrante recuperable: un sobrante que mide al menos L_min × A_min es retazo; vuelve al inventario y no es merma. Uno más chico sí es merma. Una merma baja con muchos retazos no siempre es bueno: si se abre una hoja enorme para una pieza pequeña, casi todo queda como retazo. Por eso conviene mirar también el área de material consumida.

Adherencia a la cola: se calcula sobre la secuencia final de hojas. Una orden termina en la última hoja que contiene una de sus piezas. Las órdenes completadas se ordenan por terminación (si dos terminan en la misma hoja, va primero la que estaba antes en la cola). Una orden está a tiempo si su posición final no supera su posición en la cola más la ventana de tolerancia. Las órdenes parciales o sin material no entran al denominador y se reportan en cobertura. Sin órdenes completadas, la adherencia es N/A.

Comparación con el baseline:

```
diferencia en puntos  = merma_base − merma_AG
reducción relativa    = 100 · (merma_base − merma_AG) / merma_base
```

Ejemplo: de 10 % a 8.5 % hay 1.5 puntos de diferencia y 15 % de reducción relativa. Si la merma del baseline es 0, la reducción relativa es N/A. El baseline es didáctico; el KPI de la ERS se mide contra el histórico real de corte manual.

Desde el 1 de diciembre de 2026 los retazos del AG y del baseline se clasifican con la misma función (`backend/cortes/retazos.py`): un mismo acomodo da las mismas áreas con cualquiera de los dos métodos. Antes el baseline usaba su propia regla y dejaba como merma huecos cortables, lo que exageraba la ventaja del AG. Mira merma, retazos y material juntos: un plan que abre más hojas puede tener poca merma y muchos retazos.

Redondeo: la pantalla redondea a 1 o 2 decimales; el reporte CSV y **Ver valores exactos** muestran los valores completos.

## 8. Datos exactos para la demostración

### 8.1 Muestra del cuaderno (demostración principal desde el 1 de diciembre de 2026)

Se carga con el botón **Cargar muestra del cuaderno** (pestaña Planeación, tarjeta Demostración) con el servidor iniciado con `python app.py --demo`. Carga sólo esto, todo en milímetros; **no optimiza, no confirma y no descuenta inventario**:

| Grupo | Datos |
|---|---|
| Inventario | MUESTRA-CUADERNO: 1 hoja 240 × 160 mm, Blanco / Liso / 1 mm, sin veta |
| Pedidos (en este orden) | MUESTRA-01: 2 piezas 110 × 70; MUESTRA-02: 1 pieza 150 × 60. Tipo Manual, prioridad Normal, veta canónica "ancho" |
| Parámetros | kerf 2; refilado 5, separación adicional; retazo mínimo 60 × 40; guillotina; selección de hoja "ambas"; aptitud normalizada; w1 = 1, w2 = 0.5, w3 = 0.3, w4 = 1; ventana 2; semilla 7; población 30; generaciones 60; estancamiento 25; tiempo 10 s (el resto, en su valor por defecto) |

Referencia a mano del acomodo del dibujo (no es medición ni óptimo): hoja 38 400 mm², piezas 24 400, retazo 5 476, merma 8 524; 63.5416667 %, 14.2604167 % y 22.1979167 %. Desarrollo en [`MODELO_CUADERNO.md`](MODELO_CUADERNO.md). Después se pulsa **Optimizar** a mano y se leen los resultados reales; si el programa encuentra otro acomodo, se explican las diferencias.

### 8.2 Caso maestro de la maqueta (anterior)

El caso maestro está explicado y calculado a mano en [`CASO_MAESTRO_PROTOTIPO.md`](CASO_MAESTRO_PROTOTIPO.md). Resumen:

Parámetros (`optimizacion_cortes/demo/caso_maestro/parametros.json`): kerf 2 mm, refilado 5 mm con separación adicional (las piezas empiezan a 7 mm del borde), retazo mínimo 60 × 40 mm, guillotina, semilla 7.

Inventario (`inventario.csv`):

| Código | Medidas | Material | Veta | Cantidad |
|---|---|---|---|---|
| MQ-BL-240 | 240 × 160 mm | Blanco / Liso / 1 mm | no | 2 |
| MQ-MA-240 | 240 × 160 mm | Madera / Veta / 1 mm | sí | 1 |

Órdenes (`ordenes.csv`), en el orden en que quedan en la cola:

| Pos. | Orden | Prioridad | Tipo | Piezas |
|---|---|---|---|---|
| 1 | OP-102 | Urgente | Manual | 2 × 100 × 120 mm, Madera |
| 2 | OP-101 | Normal | Panel didáctico 220 × 80 | 2 × 110 × 70 mm, Blanco (despiece: W/2 × (H − 10)) |
| 3 | OP-103 | Normal | Manual | 1 × 150 × 60 mm, Blanco |

Resultado esperado de C-0001 (calculado a mano y por la web): 2 hojas (H001 = MQ-MA-240, H002 = MQ-BL-240); A_material 76 800 mm², A_piezas 48 400, A_retazos 5 476 (un retazo de 74 × 74 mm), A_merma 22 924; aprovechamiento 63.02 %, retazos 7.13 %, merma 29.85 %; 3 de 3 órdenes; adherencia 100 %.

Segunda corrida C-0002, después de confirmar C-0001 y cargar `ordenes_segunda_corrida.csv` (OP-104, 1 × 50 × 40 mm Blanco): usa el retazo RZ-C-0001-001 de 74 × 74 mm, no abre hojas nuevas; aprovechamiento 36.52 %, merma 63.48 %.

Capturas verificadas de la pantalla: [`evidencia/capturas/planeacion_C-0001.png`](evidencia/capturas/planeacion_C-0001.png) y [`evidencia/capturas/planeacion_sin_solucion.png`](evidencia/capturas/planeacion_sin_solucion.png). Los planos y plantillas de la corrida congelada están en [`evidencia/caso_maestro/`](evidencia/caso_maestro/).

## 9. Mensajes de error y cómo recuperarse

| Mensaje o síntoma | Causa | Qué hacer |
|---|---|---|
| "Frontend no compilado" | falta `frontend/dist` | compilar una vez (apartado 14) o copiar `dist` de un compañero |
| `ModuleNotFoundError: No module named 'flask'` | dependencias no instaladas o entorno sin activar | activar `.venv` e instalar `requirements.txt` |
| `pip` no se reconoce (Windows) | | `python -m pip install -r requirements.txt` |
| `&&` no es un separador válido | PowerShell 5 | un comando por línea |
| "Ya hay una optimización en curso" | alguien pulsó Optimizar antes | esperar (máximo T_max) |
| "Los datos de entrada … cambiaron mientras se calculaba" | se editó algo durante el cálculo | pulsar **Optimizar** otra vez |
| "La corrida está obsoleta…" o "…el plan es obsoleto" al confirmar | cambió inventario, cola o parámetros después de simular | pulsar **Optimizar** y confirmar la nueva corrida |
| "La corrida no coloca ninguna pieza: no hay nada que confirmar" | plan vacío | registrar hojas del material o revisar medidas |
| Recuadro rojo "Sin solución material" | no hay hojas de ese color, textura y espesor, o las piezas no caben | revisar Inventario y medidas |
| "Plan parcial" | inventario insuficiente | se puede confirmar; las piezas faltantes siguen en la cola |
| Tabla de errores al importar | filas con datos inválidos | corregir esas filas; no se cargó nada |
| "debe ser un número entero (recibido 1.5); no se redondea" | cantidad con decimales | escribir un entero |
| "el valor debe ser finito (no se aceptan NaN ni infinito)" | celda con `nan`, `inf` o error de Excel | corregir la celda |
| "Se requiere el PIN de administrador" | PIN vacío o incorrecto | escribir el PIN (por defecto 1234) |
| "La hoja … no cabe a escala 1:1 en una hoja carta" | plantilla pedida para una hoja grande | usar el plano normal |
| "La muestra sólo se carga en la base de demostración separada…" o el botón **Cargar muestra del cuaderno** deshabilitado | el servidor usa otra base (por ejemplo `cortes.db`); no se escribió nada | `Ctrl + C` y arrancar con `python app.py --demo` |
| La barra de control de la plantilla no mide 100 mm | la impresora escaló | imprimir al 100 % / "tamaño real" |

## 10. Base de demostración: preparar, reiniciar y respaldo

### 10.1 Muestra del cuaderno

```bash
cd optimizacion_cortes/backend
python app.py --demo          # base separada data/demo_cuaderno.db (se crea sola)
```

En la página: **Cargar muestra del cuaderno** → "Muestra cargada. Pulsa Optimizar". Para repetir un ensayo, pulsa otra vez el botón: deja la base de demostración como al inicio (sin corridas, hoja con cantidad 1, mismas dos órdenes) y no duplica registros. La carga sólo funciona en archivos llamados `demo_cuaderno*.db`; en `cortes.db`, `demo.db` o cualquier otra base responde con error y no escribe nada.

### 10.2 Caso maestro y base real

La base real es `optimizacion_cortes/backend/data/cortes.db`. **No ejecutes `seed.py` sobre ella**: borra lotes, órdenes y corridas. Ahora `seed.py` se niega a correr sin `--confirmar-borrado` y pide escribir BORRAR si apunta a esa base.

La demostración usa otra base, `data/demo.db`, que se crea y reinicia con un script que se niega a tocar `cortes.db` y solo acepta archivos llamados `demo*.db`. Con el entorno activado y desde la raíz del repositorio:

```bash
python optimizacion_cortes/demo/preparar_demo.py                     # base lista para empezar (sin corridas)
python optimizacion_cortes/backend/app.py --db optimizacion_cortes/backend/data/demo.db
```

Para repetir la presentación, detén el servidor (`Ctrl + C`), vuelve a ejecutar `preparar_demo.py` y arranca otra vez. Así no se duplican pedidos ni se toca la base real. Otras etapas:

```bash
python optimizacion_cortes/demo/preparar_demo.py --hasta corrida1     # ya optimizada C-0001
python optimizacion_cortes/demo/preparar_demo.py --hasta confirmada   # C-0001 confirmada y OP-104 cargada
python optimizacion_cortes/demo/preparar_demo.py --hasta corrida2     # C-0002 calculada con el retazo
python optimizacion_cortes/demo/preparar_demo.py --verificar          # compara con la corrida congelada
python optimizacion_cortes/demo/verificar_caso_maestro.py             # cálculo independiente (sin el motor)
python optimizacion_cortes/demo/escenarios/ejecutar_escenarios.py     # escenarios b) a i)
```

En Windows cambia `/` por `\` en las rutas.

Salida de respaldo: si la computadora o el navegador fallan durante la exposición, abre los archivos de [`doc/evidencia/caso_maestro/`](evidencia/caso_maestro/) (planos PNG, plantillas 1:1, JSON y reporte CSV de C-0001 y C-0002) y las capturas de [`doc/evidencia/capturas/`](evidencia/capturas/). Lleva también una copia impresa de los planos y de la tabla de cálculo a mano.

## 11. El algoritmo genético explicado sin fórmulas

1. Una "solución" es una lista con todas las piezas en cierto orden y, para cada una, si se intenta girar.
2. Un decodificador recorre la lista y coloca cada pieza en la primera hoja abierta donde quepa. Si no cabe, abre otra: primero el retazo más pequeño que sirva; después una hoja nueva. En modo "ambas" el decodificador prueba dos reglas (hoja más grande y hoja más pequeña que sirva) y se queda con la mejor.
3. A cada solución se le pone una calificación (aptitud): castiga la merma, el atraso de las órdenes y las piezas sin colocar, y premia dejar retazos grandes. Menor es mejor.
4. Se arma una población de 60 soluciones: algunas con reglas sencillas (por cola, por área, por lado largo) y el resto al azar.
5. En cada generación se escogen padres por torneo de 3 (gana el mejor de tres al azar), el 5 % mejor pasa intacto (elitismo), los hijos se forman con cruce OX o PMX (mezclan dos listas sin repetir ni perder piezas) y algunos mutan (intercambio, inversión de un tramo o giro de una pieza si la hoja no tiene veta).
6. Se detiene al llegar a G_max generaciones, al pasar X generaciones sin mejorar o al agotar el tiempo.
7. Antes de guardar, cada hoja pasa por un validador geométrico independiente del decodificador. Si algo falla, la corrida se rechaza.

Un algoritmo genético no garantiza el óptimo global. En los casos pequeños de la comparación de políticas se contrastó con una enumeración exacta (ver [`FIDELIDAD_MOTOR_ERS.md`](FIDELIDAD_MOTOR_ERS.md)); en casos grandes solo se puede afirmar que el resultado es válido y cuánto mejora frente al baseline.

## 12. Diferencias frente a la ERS

El detalle está en [`FIDELIDAD_MOTOR_ERS.md`](FIDELIDAD_MOTOR_ERS.md) y [`../optimizacion_cortes/doc/DECISIONES.md`](../optimizacion_cortes/doc/DECISIONES.md). Las que debe conocer quien expone:

- La aptitud por defecto no es la fórmula literal: normaliza el término de cola y el de retazos, agrega w4 (consumo de material) y una penalización por piezas sin colocar. La fórmula literal está disponible como "Literal de la ERS", con A_retazo en m² porque la ERS no fija la unidad. Ambas son desviaciones o interpretaciones pendientes de validar con Ingeniería.
- RF-07 dice agrupar por (color, textura); el programa agrupa también por espesor porque RN-01 lo exige.
- RN-03: por defecto se deja un kerf además del refilado. La otra lectura ("incluida") sigue disponible.
- La veta se evalúa por hoja.
- La adherencia se mide sobre la secuencia global y excluye órdenes no completadas; la ERS no define el cálculo exacto.
- La ERS recomienda DEAP/PyGAD y Shapely/rectpack; el motor está programado en Python sin ellas (RNF-05 lo plantea como recomendación).

## 13. Qué se puede afirmar y qué sigue pendiente

Con evidencia en este repositorio:

- El caso maestro da los mismos números a mano, en la web y en el verificador independiente (54 comparaciones), y el plan es idéntico con varias semillas.
- Los planos cumplen la resolución de RNF-02 y contienen los elementos de RF-12 (con la etiqueta abreviada documentada para piezas diminutas).
- Con 200 piezas y 50 hojas el motor termina en menos de 30 s en el equipo de prueba, con 1, 2 y 4 materiales (ver [`LINEA_BASE_Y_EVIDENCIAS.md`](LINEA_BASE_Y_EVIDENCIAS.md)).
- La integridad: planes vacíos, cambios durante el cálculo, planes obsoletos, doble confirmación y entradas inválidas se rechazan, con pruebas automáticas.
- La comparación AG contra baseline usa el mismo criterio de retazos y exige las mismas piezas; un mismo acomodo da las mismas áreas con los dos métodos (pruebas de regresión en `tests/test_retazos_comunes.py`).
- Cargar la muestra del cuaderno no crea corridas, no llama al optimizador y no modifica otras bases (`tests/test_muestra_cuaderno.py`).

Pendiente de validación y no demostrado aquí:

- Reducción de merma del 12 al 18 % frente al histórico real (KPI 1).
- Cero errores de especificación en operación (KPI 2).
- Adherencia mayor a 95 % en la producción real (KPI 3); en datos sintéticos con 4 materiales y w2 = 0.5 el resultado fue 90 %.
- Aprobación de supervisores y operarios (KPI 4).
- Piloto de dos semanas en paralelo con el método actual.
- Fórmulas industriales de despiece.
- El resultado del programa con la muestra del cuaderno: se obtiene en vivo al pulsar **Optimizar**; no se ejecutó durante la preparación.
- Dibujo del modelo del cuaderno, fotografías con regla y sus mediciones.
- Construcción y medición de la maqueta. La tabla de mediciones está vacía hasta que el equipo la llene; nada en este repositorio afirma que ya se construyó.

## 14. Desarrollo (solo para quien modifica el código)

Pruebas (con el entorno activado):

```bash
cd optimizacion_cortes/backend
python -m pytest              # todas, incluidas las de rendimiento (~1 min)
python -m pytest -m "not slow"  # sin las de rendimiento
```

`pytest` ya viene en `requirements.txt`; no existe un `requirements-dev.txt`.

Interfaz: el código está en `optimizacion_cortes/frontend/src`. Después de cambiar cualquier archivo de React hay que recompilar, o el navegador seguirá mostrando la versión anterior:

```bash
cd optimizacion_cortes/frontend
npm install
npm run build        # genera frontend/dist; "npm run dev" recompila al guardar
```

`frontend/dist` debe subirse al repositorio para que el resto del equipo no necesite Node.js.

Mediciones:

```bash
cd optimizacion_cortes/backend
python scripts/medir_rendimiento.py       # RNF-01 y calidad por política y aptitud (~6 min)
python scripts/comparar_politicas.py      # políticas de hoja contra la referencia exacta
```
