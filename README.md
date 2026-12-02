# Optimización de Cortes · SprintWindow

Aplicación web que planea el corte de láminas de PVC para la fabricación de persianas. Recibe el inventario de hojas y la cola de órdenes de producción, decide qué pieza va en qué hoja y en qué posición, y entrega un plano en PNG por cada hoja para que el operario corte.

El objetivo es desperdiciar menos material sin desordenar la cola de producción. El problema es de corte bidimensional con hojas de tamaños distintos (*2D cutting stock* con inventario heterogéneo) y se resuelve con un algoritmo genético.

Documentos relacionados:

- [`doc/proyecto.pdf`](doc/proyecto.pdf) / [`doc/proyecto.md`](doc/proyecto.md): especificación de requerimientos (ERS v1.0).
- [`optimizacion_cortes/doc/DECISIONES.md`](optimizacion_cortes/doc/DECISIONES.md): cómo se interpretaron los puntos que la ERS dejó abiertos (pendiente de validar con el cliente).

Para estudiar y presentar (1 de diciembre de 2026):

| Documento | Para qué sirve |
|---|---|
| [`doc/GUIA_ESTUDIO_Y_EXPOSICION.md`](doc/GUIA_ESTUDIO_Y_EXPOSICION.md) | **guía de estudio**: problema, pantallas, merma vs. retazos, algoritmos, comparación, preguntas probables y guion de cinco integrantes |
| [`doc/REPORTE_TECNICO.md`](doc/REPORTE_TECNICO.md) | **reporte técnico central**: arquitectura, algoritmos, aptitud vs. PDF, corrección de la comparación, muestra, requisitos y pendientes |
| [`doc/MODELO_CUADERNO.md`](doc/MODELO_CUADERNO.md) | cómo dibujar la muestra del cuaderno y desarrollo de sus cuentas ([figura](doc/figuras/modelo_cuaderno.png)) |
| [`doc/evidencia/correccion_comparacion/`](doc/evidencia/correccion_comparacion/) | medición antes/después de la comparación justa y salida de las pruebas |

Documentación de la revisión del 30 de noviembre de 2026:

| Documento | Para qué sirve |
|---|---|
| [`doc/MANUAL_USUARIO.md`](doc/MANUAL_USUARIO.md) | manual completo para alguien que nunca vio el programa |
| [`doc/MATRIZ_TRAZABILIDAD.md`](doc/MATRIZ_TRAZABILIDAD.md) | estado estricto de cada RN, RF, RNF y KPI con evidencia y brechas |
| [`doc/LINEA_BASE_Y_EVIDENCIAS.md`](doc/LINEA_BASE_Y_EVIDENCIAS.md) | comandos ejecutados, entorno, hallazgos antes y después |
| [`doc/FIDELIDAD_MOTOR_ERS.md`](doc/FIDELIDAD_MOTOR_ERS.md) | motor contra la ERS: aptitud término a término, veta, refilado, política de hojas |
| [`doc/CASO_MAESTRO_PROTOTIPO.md`](doc/CASO_MAESTRO_PROTOTIPO.md) | caso de la maqueta con cálculos a mano y tabla mano-web-medición |
| [`doc/PRUEBAS_DEMOSTRACION.md`](doc/PRUEBAS_DEMOSTRACION.md) | pruebas a) a j) repetibles frente al profesor |
| [`doc/GUION_DEMOSTRACION.md`](doc/GUION_DEMOSTRACION.md) | guion de la exposición |
| [`doc/PLAN_CINCO_INTEGRANTES.md`](doc/PLAN_CINCO_INTEGRANTES.md) | tareas, responsables, revisores y bloques de exposición |
| [`doc/CHECKLIST_CUMPLIMIENTO.md`](doc/CHECKLIST_CUMPLIMIENTO.md) | lista de cumplimiento de `PROMPT_AGENTE_MEJORAS_Y_DEMOSTRACION.txt` y `REVISION_ESTRICTA_ERS.txt` |
| [`doc/CORRECCION_RN06_RETAZOS.md`](doc/CORRECCION_RN06_RETAZOS.md) | corrección del 30 de noviembre: retazos que en guillotina se reportaban como merma; antes y después con capturas |
| [`doc/evidencia/`](doc/evidencia/) | corridas congeladas, planos, plantillas 1:1, capturas y mediciones |

---

## Contenido

1. [Flujo de trabajo](#flujo-de-trabajo)
2. [Pantallas](#pantallas)
3. [Cómo decide el corte](#cómo-decide-el-corte)
4. [Reglas de planta que respeta](#reglas-de-planta-que-respeta)
5. [Planos de corte (PNG)](#planos-de-corte-png)
6. [Qué pasa al confirmar un corte](#qué-pasa-al-confirmar-un-corte)
7. [Instalación y ejecución](#instalación-y-ejecución)
8. [Archivos de importación](#archivos-de-importación)
9. [API REST](#api-rest)
10. [Pruebas](#pruebas)
11. [Estructura del proyecto](#estructura-del-proyecto)
12. [Trazabilidad de requerimientos](#trazabilidad-de-requerimientos)
13. [Limitaciones conocidas](#limitaciones-conocidas)
14. [Problemas comunes](#problemas-comunes)

---

## Flujo de trabajo

1. Se registra el inventario: lotes de hojas de PVC y retazos de cortes anteriores. Se capturan a mano o se importan desde Excel/CSV.
2. Se arma la cola de órdenes. Cada orden indica tipo de persiana, medidas, cantidad, material y prioridad. El sistema calcula las piezas rectangulares que lleva cada persiana (despiece).
3. Se pulsa **Optimizar**. El motor separa las órdenes por material, corre el algoritmo genético y muestra métricas proyectadas: hojas que se van a usar, aprovechamiento, merma y órdenes que quedarían sin cubrir. Si no se puede colocar ninguna pieza, lo dice ("Sin solución material") y muestra los porcentajes como N/A.
4. Se revisan los planos. Si la cola cambia, la simulación se recalcula y se compara con la anterior.
5. Se descargan los planos (uno por uno o en un .zip) y se confirma el corte. Al confirmar, el inventario se actualiza solo.

La ruta corta pide tres clics dentro de la aplicación: **Importar órdenes**, **Optimizar** y **Descargar planos** (más la selección del archivo en el diálogo del sistema; ver `doc/PRUEBAS_DEMOSTRACION.md`, prueba j).

---

## Pantallas

### Planeación

Es la pantalla principal y tiene dos columnas.

Arriba a la izquierda está la tarjeta **Demostración** con el botón **Cargar muestra del cuaderno**. Sólo funciona si el servidor se inició con `python app.py --demo` (base separada `data/demo_cuaderno.db`): carga inventario, pedidos y parámetros de la muestra, muestra "Muestra cargada. Pulsa Optimizar" y **no** optimiza, confirma ni descuenta inventario. Repetirla no duplica registros. Con cualquier otra base aparece deshabilitado.

La columna izquierda es la cola de producción. Cada orden muestra su posición, número, cliente, tipo de persiana, material y cuántas piezas le faltan. Desde aquí se puede:

- importar órdenes desde .csv o .xlsx (el servidor valida el archivo completo y solo lo carga si no tiene errores);
- agregar una orden con un formulario que muestra el despiece en vivo y avisa si no hay hojas de ese material;
- editar o borrar órdenes;
- cambiar el orden con las flechas ▲▼ o arrastrando la orden.

Al reordenar, el sistema corre una simulación rápida de 5 segundos y muestra cuánto cambiaron las métricas ("+0.3 pts vs. antes"). La casilla de recálculo automático lo desactiva.

La columna derecha muestra la última corrida:

- métricas: hojas nuevas consumidas, retazos reutilizados, aprovechamiento global, merma neta, área que queda en retazos, órdenes cubiertas, piezas colocadas, órdenes pendientes por falta de material, adherencia a la cola (sobre la secuencia final de hojas) y costo estimado de la merma;
- cuentas verificables por hoja (áreas en mm² sin redondear y reporte CSV) y una comparación con un acomodo de referencia (baseline) que usa el mismo criterio de retazos y sólo se calcula si ambos colocan las mismas piezas;
- miniaturas de los planos en el orden en que deben cortarse; al hacer clic se ve el plano completo;
- una tabla por material con piezas, hojas, si se permitió rotar, generaciones, motivo de parada y una gráfica de cómo mejoró la solución;
- una tabla por orden con piezas colocadas contra requeridas y cuántas posiciones se atrasó;
- los botones **Descargar planos (.zip)** y **Confirmar orden de corte**.

### Inventario

Tiene dos vistas: hojas y retazos. Cada lote registra código, ancho, alto, espesor, color, textura, si la veta es direccional, cantidad y costo unitario (opcional). La carga masiva acepta .csv y .xlsx, revisa fila por fila y muestra una tabla con cada error (fila, campo y problema). Si un código ya existe, la carga lo actualiza. Hay plantillas descargables en los dos formatos.

Los retazos se pueden registrar a mano. Los que salen de un corte confirmado se agregan solos.

### Historial

Lista las corridas con fecha, estado (simulada, confirmada u obsoleta), hojas, aprovechamiento, merma y órdenes cubiertas. Desde aquí se pueden abrir y descargar los planos de cualquier corrida anterior.

### Despiece

Define cómo se convierte una persiana en piezas. Cada tipo tiene:

- holguras de ensamble con nombre (por ejemplo `holgura_lateral = 35`);
- componentes con fórmulas para ancho, alto y cantidad, y la dimensión que debe ir paralela a la veta.

Las fórmulas pueden usar `W` (ancho final), `H` (alto final), las holguras y las funciones `ceil`, `floor`, `round`, `min` y `max`. Un ejemplo es la lama vertical: ancho `ancho_lama`, alto `H - holgura_alto`, cantidad `ceil(W / (ancho_lama - traslape))`. Abajo hay una prueba con W y H de ejemplo que muestra el resultado al momento.

Las fórmulas se evalúan con un intérprete propio que solo acepta aritmética, así que no se puede ejecutar código desde ellas. Esta pantalla pide el PIN de administrador.

### Parámetros

Configura el proceso y el motor sin tocar código (pide el PIN de administrador):

| Grupo | Parámetros |
|---|---|
| Proceso de corte | kerf, margen de refilado, separación respecto al refilado (adicional o incluida), tamaño mínimo de retazo (lado largo y lado corto), tipo de corte (guillotina o anidamiento libre), apertura de hojas nuevas (ambas, mayor o menor área) |
| Función de aptitud | pesos w1 a w4, ventana de tolerancia de la cola, peso de las órdenes urgentes, fórmula (normalizada o literal de la ERS), penalizar piezas sin colocar |
| Algoritmo genético | población, generaciones máximas, generaciones sin mejora, tiempo límite, operador de cruce (OX o PMX), probabilidades de cruce y de mutación, semilla |

Al guardar se validan los rangos; un valor inválido rechaza todo el guardado. Con separación "incluida" el refilado tiene que ser mayor o igual que el kerf.

---

## Cómo decide el corte

### 1. Separación por material

Una pieza solo puede salir de una hoja con el mismo color, textura y espesor. Por eso el motor divide el trabajo en un subproblema por cada combinación (por ejemplo, "Blanco / Liso / 3 mm") y resuelve cada uno por separado. Para comparar, ignora mayúsculas y espacios. La veta se evalúa por hoja: si un material tiene hojas con y sin veta, las piezas solo se giran en las lisas.

### 2. Representación de una solución

Una solución (cromosoma) es una lista con todas las piezas en cierto orden. Cada pieza lleva una marca que dice si se gira 90°. Por sí sola la lista no dice dónde va cada pieza; eso lo calcula el decodificador.

### 3. Decodificador

Recorre la lista y coloca cada pieza en la primera hoja abierta donde quepa. Si no cabe en ninguna, abre otra hoja: primero el retazo más pequeño que la aloje y, si no hay, una hoja nueva. Con la opción por defecto ("ambas") cada solución se prueba abriendo primero la hoja más grande y también la más pequeña que sirva, y se conserva la mejor; en casos pequeños comparados contra una enumeración exacta, esto alcanzó el mínimo de material en 10 de 10 (ver `doc/FIDELIDAD_MOTOR_ERS.md`). Tiene dos modos de colocación:

- **Guillotina** (sierra seccionadora): divide el espacio libre en rectángulos que no se traslapan y cada corte va de borde a borde. Elige el rectángulo libre que deja menos sobrante y corta por el lado que deja el retazo más grande. En el plan final, los sobrantes se clasifican con una función común al AG y al baseline (`cortes/retazos.py`), que sólo mira la geometría: junta huecos repartidos en un retazo si se pueden sacar con cortes de borde a borde y nunca mueve piezas (ver `doc/REPORTE_TECNICO.md` §5).
- **Anidamiento libre** (router CNC): MaxRects con la regla *bottom-left*, que coloca cada pieza lo más abajo y a la izquierda posible.

El kerf se respeta "inflando" cada pieza: una pieza de 500 × 300 con kerf de 3 mm ocupa 503 × 303 dentro de un área útil que también crece 3 mm. Así, entre dos piezas siempre quedan al menos 3 mm. Con separación de refilado "adicional" (por defecto) la primera pieza empieza a refilado + kerf del borde.

### 4. Función de aptitud

Califica cada solución; entre menor el valor, mejor:

```
F = w1 · Σ merma_j / área_j                    (merma en cada hoja)
  + w2 · Σ P_i · ΔT_i / Σ P_i                  (atraso de órdenes en la cola)
  − w3 · Σ área_retazos / Σ área_hojas         (premio por dejar retazos grandes)
  + w4 · (Σ área_hojas / Σ área_piezas − 1)    (material consumido)
  + 1000 · fracción de piezas sin colocar
```

- La merma es lo que sobra de una hoja después de quitar piezas y retazos recuperables. Un retazo no cuenta como merma.
- ΔT_i es cuántas posiciones se atrasa la orden i respecto a su lugar en la cola, descontando una ventana de tolerancia. P_i vale 1 para una orden normal y 3 (configurable) para una urgente.
- w4 no viene en la ERS. Se agregó porque, sin él, el motor repartía las piezas en más hojas para ganar el premio de retazos. La explicación está en `optimizacion_cortes/doc/DECISIONES.md`.
- Esta fórmula normalizada es una desviación de la ERS. En Parámetros se puede elegir la fórmula literal de la sección 4.2 (A_retazo en m²). Poner w4 = 0 no basta para recuperarla; el contraste término por término está en `doc/FIDELIDAD_MOTOR_ERS.md`.

### 5. Algoritmo genético

- La población inicial tiene soluciones armadas con reglas sencillas (por prioridad de cola, por área, por lado más largo) y el resto al azar.
- Selección por torneo de 3, con elitismo: el 5 % mejor pasa intacto a la siguiente generación, así que la mejor solución nunca empeora.
- Cruce OX u PMX, que mezclan dos listas sin repetir ni perder piezas. La marca de rotación viaja con su pieza.
- Mutación: intercambiar dos piezas, invertir un tramo de la lista o girar una pieza (esto último solo si la textura lo permite).
- Se detiene al llegar a G_max generaciones, al pasar X generaciones sin mejorar o al agotar el tiempo límite. El tiempo (25 s por defecto) se reparte entre los materiales según cuántas piezas tiene cada uno.

### 6. Secuencia de corte y validación

Con todos los materiales resueltos, las hojas se ordenan según la orden más prioritaria que contiene cada una. Esa es la secuencia que se imprime en los planos (H001, H002…). La adherencia a la cola se calcula sobre esa secuencia final, solo con las órdenes completadas (las parciales y sin material se reportan en cobertura).

Antes de guardar la corrida, cada hoja pasa por una validación geométrica: ninguna pieza ni retazo se encima, la separación es al menos el kerf, piezas y retazos quedan dentro del área útil, los retazos cumplen el mínimo, no hay piezas giradas sobre veta, cada pieza aparece una sola vez y, en modo guillotina, el patrón se puede cortar de borde a borde. Si algo falla, la corrida se rechaza.

---

## Reglas de planta que respeta

| Regla | Qué hace el sistema |
|---|---|
| RN-01 Material | Solo asigna una pieza a una hoja del mismo color, textura y espesor |
| RN-02 Veta | Con veta direccional no gira piezas; la dimensión marcada como "veta" va paralela al ancho de la hoja |
| RN-03 Kerf | Deja la separación configurada entre piezas y, por defecto, también entre la línea de refilado y la primera pieza |
| RN-04 Cola | Penaliza atrasar órdenes; permite agruparlas dentro de la ventana de tolerancia |
| RN-05 Tipo de corte | Guillotina o anidamiento libre, según el parámetro |
| RN-06 Retazos | Marca como retazo recuperable todo sobrante que mida al menos L_min × A_min (300 × 150 mm por defecto); en guillotina también junta huecos repartidos, siempre que se puedan sacar con cortes de borde a borde. El AG y el baseline usan la misma clasificación |

---

## Planos de corte (PNG)

Cada hoja usada genera una imagen de 3300 × 2550 píxeles a 300 DPI, que es una hoja carta horizontal impresa a tamaño completo. El plano incluye:

- encabezado con corrida, número de hoja y su lugar en la secuencia, lote, medidas, color, textura, espesor, tipo de corte, kerf y refilado;
- un recuadro de veta: flecha roja si la veta es direccional, o "Sin veta, rotación permitida";
- la hoja a escala con cotas en mm y la línea de refilado punteada;
- cada pieza en el color de su orden (con trama si hay más de 12 órdenes) y una etiqueta con número, orden, tipo y componente, medidas y la marca ⟳90° si se giró. Si la pieza es angosta, el texto se pone vertical; si es tan chica que la etiqueta completa no se lee, solo lleva su número y una nota roja remite a la tabla;
- retazos recuperables con rayado verde y sus medidas, y la merma con rayado gris;
- una tabla lateral con todas las piezas de la hoja (las iguales se agrupan; el texto se parte en renglones y nunca se recorta);
- al pie, % de aprovechamiento, % de merma, % de retazos, total de piezas, las áreas en m² y la escala aproximada del dibujo.

Los planos se descargan uno por uno o todos juntos en `planos_C-0001.zip`. El dibujo se ajusta a la hoja carta, así que no es una plantilla a tamaño real. Para hojas que caben en una carta (como las de la maqueta) existe la plantilla 1:1 (botón **1:1**), con una barra de control de 100 mm.

---

## Qué pasa al confirmar un corte

1. Se descuenta del inventario cada hoja y cada retazo usado.
2. Cada retazo recuperable se da de alta como lote nuevo (`RZ-C-0001-001`, …) con el mismo material y veta, y un costo proporcional a su área. En la siguiente optimización ya está disponible.
3. Se registran las piezas cortadas. Una orden completa sale de la cola. Si faltó material, la orden se queda con las piezas que le faltan.
4. La corrida pasa a "confirmada" y no se puede confirmar dos veces.

Todo ocurre en una transacción. Cualquier cambio en el inventario, la cola, las piezas o los parámetros deja obsoletas las simulaciones sin confirmar; además, al guardar una corrida y al confirmarla se compara una huella SHA-256 de las entradas, así que un cambio hecho mientras se calcula (o directo en la base) también se detecta. Una corrida sin hojas no se puede confirmar ni exportar.

---

## Instalación y ejecución

Requisitos: Python 3.10 o superior. Node.js 18 o superior solo hace falta si se modifica la interfaz. Todos los comandos se escriben desde la raíz del repositorio. El detalle, con mensajes de error y recuperación, está en [`doc/MANUAL_USUARIO.md`](doc/MANUAL_USUARIO.md).

La interfaz compilada vive en `optimizacion_cortes/frontend/dist`. Debe estar en el repositorio para que nadie más necesite Node.js; si falta, compílala una vez (ver "Modificar la interfaz").

### Linux / macOS

```bash
cd optimizacion_cortes/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py                       # usa la base real data/cortes.db
```

### Windows (PowerShell)

Windows PowerShell 5 no acepta `&&`; cada comando va en su propia línea.

```powershell
cd optimizacion_cortes\backend
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Si PowerShell no deja activar el entorno, ejecuta antes `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

Con el servidor corriendo, abre **http://localhost:5000**. Para detenerlo, `Ctrl + C`. Opciones: `--db RUTA`, `--port N`, `--host 0.0.0.0` (para abrirlo desde otra computadora de la red; por defecto solo responde en este equipo).

### Variables de entorno

| Variable | Uso | Valor por defecto |
|---|---|---|
| `PORT` | Puerto del servidor | `5000` |
| `SPRINTWINDOW_DB` | Archivo de la base de datos SQLite | `optimizacion_cortes/backend/data/cortes.db` |
| `SPRINTWINDOW_ADMIN_PIN` | PIN de Parámetros y Despiece | `1234` |

### Muestra del cuaderno (demostración frente al profesor)

```bash
cd optimizacion_cortes/backend
python app.py --demo        # base separada data/demo_cuaderno.db; no abre cortes.db
```

En la página: **Cargar muestra del cuaderno** → "Muestra cargada. Pulsa Optimizar" → pulsar **Optimizar** a mano. Pasos completos en [`doc/GUIA_ESTUDIO_Y_EXPOSICION.md`](doc/GUIA_ESTUDIO_Y_EXPOSICION.md) §11.

### Base de demostración del caso maestro (no toca la base real)

```bash
python optimizacion_cortes/demo/preparar_demo.py          # crea o reinicia data/demo.db con el caso maestro
python optimizacion_cortes/backend/app.py --db optimizacion_cortes/backend/data/demo.db
```

`preparar_demo.py` se niega a trabajar sobre `cortes.db` y solo acepta archivos `demo*.db`. Opciones `--hasta corrida1|confirmada|corrida2`, `--verificar` y `--congelar` (ver el manual).

`optimizacion_cortes/backend/seed.py` carga datos de tamaño industrial pero **borra** la base indicada; ahora exige `python seed.py RUTA.db --confirmar-borrado`. No lo uses sobre `cortes.db`.

### Modificar la interfaz

El código está en `optimizacion_cortes/frontend/src` (React). Después de cambiarlo hay que recompilar o el navegador seguirá mostrando la versión anterior:

```bash
cd optimizacion_cortes/frontend
npm install
npm run build      # o "npm run dev" para recompilar al guardar
```

El resultado queda en `frontend/dist`, que se sube al repositorio.

---

## Archivos de importación

Las dos importaciones aceptan .csv (separado por coma, punto y coma o tabulador) y .xlsx. En los encabezados da igual si hay mayúsculas o acentos. Las plantillas se descargan desde la aplicación.

**Inventario** (`/api/plantillas/lotes.xlsx`):

| Columna | Obligatoria | Ejemplo |
|---|---|---|
| codigo | sí | PVC-BL-2440 |
| ancho, alto, espesor | sí | 2440, 1220, 3 (mm) |
| color, textura | sí | Blanco, Liso |
| veta_direccional | no (por defecto "no") | sí / no |
| cantidad | sí | 20 |
| costo_unitario | no | 850 |

**Órdenes** (`/api/plantillas/ordenes.xlsx`):

| Columna | Obligatoria | Ejemplo |
|---|---|---|
| numero | sí | OP-1001 |
| cliente | no | Hotel Victoria |
| tipo_persiana | sí | Vertical, Enrollable, Panel japonés o Manual |
| ancho_final, alto_final | sí | 1500, 1800 (mm) |
| cantidad | sí | 2 |
| color, textura, espesor | sí | Blanco, Liso, 3 |
| prioridad | no | Normal / Urgente |

Con el tipo `Manual`, `ancho_final × alto_final` es la medida de la pieza y `cantidad` es el número de piezas.

---

## API REST

El backend expone una API JSON en `/api`. La interfaz solo usa estas rutas, así que se puede conectar otro cliente.

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/estado` | Hojas, retazos y órdenes pendientes; nombre de la base y si es la de demostración (`demo_cuaderno`) |
| POST | `/api/demo/muestra-cuaderno` | Carga la muestra del cuaderno (sin optimizar). Sólo en bases `demo_cuaderno*.db`; en otra, 403 sin cambios |
| GET / POST | `/api/lotes` | Listar (`?retazos=0/1`) o crear lotes |
| PUT / DELETE | `/api/lotes/<id>` | Editar o borrar un lote |
| POST | `/api/lotes/importar` | Carga masiva (`archivo`, `confirmar=0/1`) |
| GET | `/api/plantillas/<lotes\|ordenes>.<csv\|xlsx>` | Plantillas |
| GET | `/api/ordenes` | Cola (`?estado=pendiente\|cortada\|todas`) |
| POST | `/api/ordenes` | Crear orden |
| PUT / DELETE | `/api/ordenes/<id>` | Editar o borrar orden |
| POST | `/api/ordenes/reordenar` | Nuevo orden de la cola (`{"ids": [...]}`) |
| POST | `/api/ordenes/importar` | Carga masiva de órdenes |
| GET | `/api/tipos` | Tipos de persiana y sus reglas |
| PUT / DELETE | `/api/tipos/<nombre>` | Guardar o borrar un tipo (requiere PIN) |
| POST | `/api/despiece` | Calcular el despiece de una medida |
| GET / PUT | `/api/parametros` | Leer o guardar parámetros (PUT requiere PIN) |
| POST | `/api/corridas` | Optimizar (`{"tiempo_max": s}` opcional) |
| GET | `/api/corridas`, `/api/corridas/<id>` | Historial y detalle |
| GET | `/api/corridas/<id>/hojas/<H001>.png` | Plano (`?miniatura=1`, `?descargar=1`, `?plantilla=1` para la plantilla 1:1) |
| GET | `/api/corridas/<id>/planos.zip` | Todos los planos (409 si la corrida no tiene hojas) |
| GET | `/api/corridas/<id>/reporte.csv` | Áreas por hoja y globales sin redondear |
| POST | `/api/corridas/<id>/confirmar` | Confirmar la orden de corte (409 si el plan es obsoleto o ya se confirmó; 422 si no tiene hojas) |

Las rutas protegidas esperan el encabezado `X-Admin-Pin`.

---

## Pruebas

`pytest` viene en `requirements.txt` (no hay un `requirements-dev.txt`). Con el entorno activado:

```bash
cd optimizacion_cortes/backend
python -m pytest                 # 129 pruebas, incluidas las de rendimiento (~1 min)
python -m pytest -m "not slow"   # sin las de rendimiento
```

Qué revisan:

- geometría en 24 combinaciones (6 instancias × con y sin rotación × guillotina y libre): cada pieza aparece una sola vez, sin solapes, con separación ≥ kerf, dentro del área útil y cortable en guillotina cuando aplica;
- que el validador detecte solapes, patrones que no son guillotina, retazos fuera del área o bajo el mínimo y rotaciones sobre veta;
- material (RN-01), veta por hoja (RN-02), separación de refilado en los dos modos (RN-03), retazos mínimos y huecos partidos en guillotina (RN-06) y uso de retazos antes que hojas nuevas (RF-03), incluida su reutilización en una segunda corrida;
- que los cruces OX y PMX no repitan ni pierdan piezas, y que la mejor solución nunca empeore;
- adherencia calculada sobre la secuencia global, con órdenes parciales, sin material y empates;
- planes vacíos (N/A, sin confirmar ni exportar), cambios durante el cálculo, planes obsoletos y doble confirmación;
- entradas inválidas (fracciones, NaN, infinito, booleanos, semilla) en formularios, API, CSV, XLSX y fórmulas, sin cambios parciales;
- identidad de áreas por hoja y global, reporte CSV y baseline;
- comparación justa: un mismo acomodo da las mismas áreas con el AG o el baseline, caso conocido de 119 691 mm², comparaciones parciales con las mismas piezas (`test_retazos_comunes.py`);
- muestra del cuaderno: carga sin corridas ni optimizador, sin duplicados, sólo en la base de demostración y sin tocar otras bases (`test_muestra_cuaderno.py`);
- rendimiento: 200 piezas y 50 hojas en 30 s o menos con 1 y con 4 materiales;
- el caso maestro: igual a la corrida congelada con varias semillas y aprobado por el verificador independiente;
- la API completa: altas, importación con errores, despiece y seguridad de fórmulas, orden de la cola, PIN, planos PNG (≥ 1920 × 1080 y DPI), plantilla 1:1, ZIP y confirmación.

Escenarios de demostración y mediciones: `optimizacion_cortes/demo/escenarios/ejecutar_escenarios.py`, `optimizacion_cortes/demo/verificar_caso_maestro.py`, `optimizacion_cortes/backend/scripts/medir_rendimiento.py`, `scripts/comparar_politicas.py`, `scripts/medir_retazos_rn06.py` y `scripts/medir_comparacion_justa.py` (ver [`doc/PRUEBAS_DEMOSTRACION.md`](doc/PRUEBAS_DEMOSTRACION.md)).

---

## Estructura del proyecto

```
doc/                          ERS, documentación de la revisión y evidencias (ver tabla al inicio)
optimizacion_cortes/
  backend/
    app.py              API REST (Flask); también sirve la interfaz
    seed.py             datos de ejemplo industriales (BORRA la base; pide --confirmar-borrado)
    requirements.txt    dependencias para ejecutar y probar (incluye pytest)
    cortes/
      packing.py        geometría, kerf y refilado, decodificadores guillotina y bottom-left
      ga.py             algoritmo genético
      optimizer.py      separación por material, métricas, adherencia global y secuencia de corte
      baseline.py       acomodo de referencia por franjas (independiente del decodificador)
      retazos.py        clasificación de retazos común al AG y al baseline (RN-06)
      muestra.py        muestra del cuaderno (sólo base demo_cuaderno*.db)
      validate.py       validación geométrica
      validacion.py     validación estricta de números de entrada
      render.py         planos PNG, plantilla 1:1 y ZIP
      despiece.py       reglas de despiece y evaluador de fórmulas
      importer.py       lectura y validación de .csv/.xlsx
      db.py             esquema SQLite, migraciones, revisión y huella de entradas
    scripts/            rendimiento, comparación de políticas, referencia exacta y comparación justa
    tests/              pruebas (pytest)
  frontend/
    src/                interfaz en React
    public/             index.html y estilos
    dist/               interfaz compilada (la sirve el backend)
    build.mjs           script de compilación (esbuild)
  demo/
    caso_maestro/       datos del caso de la maqueta
    escenarios/         escenarios b) a i)
    preparar_demo.py    crea o reinicia la base de demostración
    verificar_caso_maestro.py   verificación independiente
  doc/DECISIONES.md     decisiones de diseño
```

Dependencias de ejecución: Flask, Pillow y openpyxl (más Matplotlib y pytest en `requirements.txt`). Si Matplotlib está instalado se usa su fuente DejaVu; si no, se busca DejaVu en el sistema, luego Segoe UI o Arial en Windows y, al final, la fuente interna de Pillow.

---

## Trazabilidad de requerimientos

La matriz completa, con estado estricto, evidencia, brechas y criterios de aceptación de cada RN, RF, RNF y KPI, está en [`doc/MATRIZ_TRAZABILIDAD.md`](doc/MATRIZ_TRAZABILIDAD.md). Resumen: las reglas RN-01 a RN-06 y la mayoría de los RF tienen pruebas automáticas; RF-06 (fórmulas reales), RN-04/KPI 3 (calibración de w2) y RF-12 (aprobación de operarios) son parciales; los KPI 1, 2 y 4 y el piloto de dos semanas no se pueden demostrar en este repositorio.

---

## Limitaciones conocidas

- Las fórmulas de despiece que vienen cargadas son de ejemplo. Ingeniería de SprintWindow tiene que capturar las reales en la pantalla Despiece.
- El algoritmo genético no garantiza el óptimo global.
- La aptitud por defecto no es la fórmula literal de la ERS (hay un modo literal); pesos y forma los debe validar Ingeniería.
- Con varios materiales y w2 = 0.5 la adherencia puede quedar por debajo del 95 % del KPI 3; se calibra con w2.
- La reducción de merma del 12 al 18 % (KPI 1), la aprobación de operarios y el piloto de dos semanas no se han medido. La comparación con el baseline y la demostración escolar no los sustituyen.
- El PIN de administrador es un control básico. No hay usuarios ni roles.
- SQLite y una sola optimización a la vez: está pensado para una planta con pocos usuarios simultáneos.
- El motor trabaja con piezas rectangulares; no acomoda formas irregulares.
- Las fechas del historial se guardan en UTC.

---

## Problemas comunes

| Síntoma | Solución |
|---|---|
| La página dice "Frontend no compilado" | Falta `optimizacion_cortes/frontend/dist`. Compílalo con `npm run build` o copia la carpeta `dist` ya compilada |
| `ModuleNotFoundError: No module named 'flask'` | No se instalaron las dependencias o el entorno virtual no está activo (`source .venv/bin/activate`) |
| `pip` no se reconoce (Windows) | Usa `python -m pip install -r requirements.txt` |
| `&&` no es un separador válido (PowerShell) | Escribe cada comando en su propia línea |
| `pip` se corta por tiempo de espera | `pip install --timeout 120 --retries 10 -r requirements.txt` |
| "Ya hay una optimización en curso" | Espera a que termine la anterior (máximo el tiempo límite configurado) |
| "La corrida está obsoleta" o "el plan es obsoleto" al confirmar | Cambió algo después de simular; vuelve a pulsar Optimizar |
| "Los datos de entrada … cambiaron mientras se calculaba" | Alguien editó inventario, cola o parámetros durante el cálculo; vuelve a pulsar Optimizar |
| Botón **Cargar muestra del cuaderno** deshabilitado | El servidor no usa la base de demostración; arranca con `python app.py --demo` |
| "Sin solución material" y porcentajes N/A | No se colocó ninguna pieza: no hay hojas de ese material o no caben |
| Una orden queda "pendiente por falta de stock" | No hay hojas de ese color, textura y espesor, o no alcanzan. Revisa el inventario |
