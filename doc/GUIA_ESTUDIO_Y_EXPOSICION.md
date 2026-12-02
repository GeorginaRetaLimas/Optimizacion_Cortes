# Guía de estudio y exposición

Para los cinco integrantes. Explica con palabras sencillas qué hace el programa, cómo se leen sus números, cómo funcionan los dos algoritmos y cómo presentar la muestra del cuaderno frente al profesor.

Documentos relacionados:

- [`MODELO_CUADERNO.md`](MODELO_CUADERNO.md): cómo dibujar la muestra y sus cuentas, paso a paso. Figura: [`figuras/modelo_cuaderno.png`](figuras/modelo_cuaderno.png).
- [`REPORTE_TECNICO.md`](REPORTE_TECNICO.md): versión técnica (arquitectura, fórmulas, corrección del 1 de diciembre, requisitos).
- [`MANUAL_USUARIO.md`](MANUAL_USUARIO.md): manual completo del programa.
- [`proyecto.pdf`](proyecto.pdf): la especificación (ERS v1.0).

Contenido:

1. El problema en una página
2. Pantallas y botones
3. Aprovechamiento, retazos y merma
4. Las cuentas de nuestra muestra
5. Cómo funciona el algoritmo genético
6. Cómo funciona el baseline por franjas
7. Qué comparar entre los dos y por qué pueden empatar
8. Qué demuestra nuestro ejemplo y qué no
9. Preguntas probables del profesor
10. Guion para cinco integrantes
11. Pasos exactos de la demostración

---

## 1. El problema en una página

SprintWindow fabrica persianas de PVC. Cada persiana se arma con piezas rectangulares que se cortan de hojas grandes de PVC. Si las piezas se acomodan mal, sobra mucho material que ya no sirve. Si se acomodan sólo pensando en el material, las órdenes urgentes pueden salir tarde.

**Entradas** (lo que se le da al programa):

- Inventario: hojas de PVC (y retazos de cortes anteriores) con medidas, color, textura, espesor, si tienen veta y cuántas hay.
- Cola de órdenes: qué persianas o piezas se necesitan, de qué material, cuántas y en qué orden (prioridad Normal o Urgente).
- Parámetros: kerf (lo que se come la sierra), refilado (borde que se tira), retazo mínimo, tipo de corte, pesos de la aptitud y límites del algoritmo.

**Restricciones** (reglas que nunca se rompen o que se castigan):

| Regla | En palabras sencillas |
|---|---|
| RN-01 Material | una pieza sólo sale de una hoja del mismo color, textura y espesor |
| RN-02 Veta | si la hoja tiene veta (como madera), la pieza no se gira; si es lisa, sí |
| RN-03 Kerf | entre piezas y respecto a la línea de refilado se deja la separación de la sierra |
| RN-04 Cola | atrasar órdenes de la cola se castiga; se tolera una ventana pequeña |
| RN-05 Tipo de corte | guillotina (cortes de borde a borde, sierra) o libre (router CNC) |
| RN-06 Retazos | un sobrante de al menos L_min × A_min es retazo recuperable, no merma |

**Salidas** (lo que entrega):

- Un plan: qué pieza va en qué hoja, en qué posición y si se gira.
- Métricas: hojas usadas, aprovechamiento, retazos, merma, órdenes cubiertas, adherencia a la cola.
- Un plano PNG por hoja para el operario (y una plantilla 1:1 para hojas pequeñas).
- Una comparación contra un acomodo de referencia (baseline por franjas).
- Al confirmar: inventario descontado y retazos dados de alta.

## 2. Pantallas y botones

Pestañas arriba: **Planeación**, **Inventario**, **Historial**, **Despiece**, **Parámetros**.

### Planeación (la principal)

| Elemento | Qué hace |
|---|---|
| Tarjeta **Demostración** → botón **Cargar muestra del cuaderno** | carga SÓLO el inventario, los pedidos y los parámetros de la muestra. **No optimiza, no confirma y no descuenta inventario.** Muestra "Muestra cargada. Pulsa Optimizar". Sólo funciona si el servidor se inició con `--demo` (base separada `demo_cuaderno.db`); en otra base aparece deshabilitado con la explicación |
| **1 Importar órdenes** | sube un .csv o .xlsx de órdenes; el servidor revisa todo el archivo antes de cargar |
| **+ Nueva orden** | formulario de una orden, con despiece en vivo |
| Flechas ▲▼ o arrastrar | cambia el orden de la cola; si está activa la casilla, corre una simulación rápida de 5 s |
| **2 Optimizar** | ejecuta el algoritmo genético y el baseline con los datos actuales y muestra la corrida |
| Métricas proyectadas | hojas, retazos reutilizados, aprovechamiento, merma, retazos, órdenes cubiertas, adherencia |
| **Cuentas verificables** → **Ver valores exactos** | áreas por hoja en mm² sin redondear; columna "Comprobación" dice "✔ cuadra" si piezas + retazos + merma = hoja |
| **Descargar reporte (.csv)** | las mismas cuentas en un archivo |
| Miniaturas de planos, **PNG**, **1:1** | abre o descarga el plano de cada hoja; 1:1 = plantilla a tamaño real |
| **Comparación con un acomodo de referencia (baseline)** | tabla AG contra baseline y diferencias |
| **3 Descargar planos (.zip)** | todos los planos juntos |
| **Confirmar orden de corte** | descuenta hojas, da de alta retazos y marca piezas cortadas. **En la exposición de la muestra NO se pulsa** salvo que el equipo lo decida |

### Inventario

Hojas y retazos: alta, edición, borrado e importación .csv/.xlsx con revisión fila por fila. Plantillas descargables.

### Historial

Lista de corridas (simulada, confirmada u obsoleta) con sus métricas; permite reabrir planos.

### Despiece (pide PIN, por defecto 1234)

Fórmulas que convierten una persiana (ancho W, alto H) en piezas. Las cargadas son de ejemplo. La muestra usa el tipo **Manual**, que no necesita fórmulas: la medida capturada es la de la pieza.

### Parámetros (pide PIN)

Kerf, refilado, separación del refilado, retazo mínimo, tipo de corte, apertura de hojas, pesos w1–w4, ventana, fórmula de aptitud, población, generaciones, estancamiento, tiempo, cruce, probabilidades y semilla. La muestra los fija sola al cargarse.

## 3. Aprovechamiento, retazos y merma

Toda el área de la hoja se reparte en tres partes, sin traslaparse:

```
Área de la hoja = Área de piezas + Área de retazos + Área de merma
```

| Concepto | Qué es | Fórmula |
|---|---|---|
| **Aprovechamiento** | lo que se convierte en piezas | 100 × piezas / hoja |
| **Retazos** | sobrantes rectangulares de al menos el mínimo (60 × 40 mm en la muestra), que vuelven al inventario | 100 × retazos / hoja |
| **Merma** | todo lo demás: banda de refilado, líneas de kerf y tiras demasiado pequeñas | 100 × merma / hoja |

Los tres porcentajes suman 100 %. La merma se calcula **por diferencia**, así que el kerf y el refilado ya están dentro: **no se suman otra vez**.

Importante: un retazo **no** es merma. Pero tampoco es aprovechamiento: es material que se guarda para otra orden.

## 4. Las cuentas de nuestra muestra

El desarrollo completo está en [`MODELO_CUADERNO.md`](MODELO_CUADERNO.md), sección 4. Resumen:

| | cm² | mm² | % de la hoja |
|---|---|---|---|
| Hoja 24 × 16 | 384 | 38 400 | 100 |
| Piezas 11×7 + 11×7 + 15×6 | 244 | 24 400 | 63.5416667 |
| Retazo R1 7.4 × 7.4 | 54.76 | 5 476 | 14.2604167 |
| Merma 384 − 244 − 54.76 | 85.24 | 8 524 | 22.1979167 |

Conversión: 1 cm = 10 mm, 1 cm² = 100 mm². De mm² a cm² se divide entre 100.

Estos valores son la referencia del **acomodo manual** del dibujo. No son una medición física ni el óptimo global. El programa puede encontrar otro acomodo; en ese caso se presentan sus resultados reales (ver sección 7 y `MODELO_CUADERNO.md` §6).

## 5. Cómo funciona el algoritmo genético

Idea general: en lugar de probar todas las formas de acomodar (son demasiadas), se mantiene una "población" de soluciones, se combinan las buenas y se les hacen cambios pequeños, generación tras generación.

**Cromosoma.** Una lista con todas las piezas en cierto orden; cada pieza lleva una marca "girar 90° sí/no". Ejemplo con la muestra: `[(P3, no), (P1, no), (P2, sí)]`. La lista no dice dónde va cada pieza.

**Decodificador.** Convierte la lista en un acomodo: toma las piezas en ese orden y pone cada una en el primer lugar donde cabe (en guillotina: el rectángulo libre que deja menos sobrante; luego parte el espacio con un corte de borde a borde). Si no cabe en ninguna hoja abierta, abre otra (primero retazos, después hojas nuevas). Con "ambas" prueba abrir la hoja grande y la chica y se queda con la mejor.

**Aptitud.** Un número que califica el acomodo; **menor es mejor**. Por defecto (modo "normalizada"):

```
F = w1·(merma de cada hoja / área de la hoja, sumado)
  + w2·(atraso ponderado de las órdenes en la cola, normalizado)
  − w3·(área de retazos / área de hojas)              ← premio
  + w4·(área de hojas / área de piezas − 1)           ← castigo por usar material
  + 1000·(fracción de piezas sin colocar)
```

La ERS (sección 4.2) sólo trae los tres primeros términos sin normalizar. Las diferencias se explican en el reporte técnico (§4). La muestra usa w1 = 1, w2 = 0.5, w3 = 0.3, w4 = 1 y ventana 2.

**Selección por torneo (k = 3).** Se escogen 3 soluciones al azar y gana la de menor aptitud. Así las buenas tienen más probabilidad de ser "padres", pero las demás no desaparecen de golpe.

**Elitismo (5 %).** El mejor 5 % pasa intacto a la siguiente generación (en la muestra, con población 30, son 2). Por eso la mejor solución nunca empeora.

**Cruce (OX o PMX).** Mezcla dos listas padre sin repetir ni perder piezas. OX copia un tramo del padre A y completa con el orden en que aparecen las demás piezas en el padre B. La marca de giro viaja con su pieza. Probabilidad de cruce: 0.9.

**Mutaciones** (probabilidad 0.3; se aplica una al azar): intercambiar dos piezas, invertir un tramo de la lista, o cambiar la marca de giro de una pieza (sólo si hay hojas sin veta).

**Criterios de parada** (el primero que ocurra): G_max generaciones (60 en la muestra), X generaciones seguidas sin mejorar (25), o el tiempo límite (10 s).

**Semilla (7).** Fija los números "al azar" para que la corrida se pueda repetir. Con tiempo límite, una computadora muy lenta podría detenerse antes y dar otro resultado.

**Qué no garantiza.** El algoritmo genético es una heurística: da soluciones válidas y buenas, pero no garantiza el óptimo global.

## 6. Cómo funciona el baseline por franjas

Es un acomodo de referencia, hecho con **otro** algoritmo, para comparar. Imita una práctica manual sencilla:

1. Recorre las órdenes en el orden de la cola y sus piezas en el orden capturado.
2. Pone la pieza con su veta a lo largo del ancho; sólo la gira si no cabe así y la hoja no tiene veta.
3. Llena **franjas** horizontales de izquierda a derecha. La altura de la franja es la de su primera pieza. Si la pieza no cabe en la franja, abre otra franja encima; si no cabe en la hoja, abre otra hoja.
4. Usa primero el retazo más pequeño que sirva y después las hojas en el orden en que se registraron.

No optimiza nada. **No es** el histórico real de corte manual de SprintWindow (ese dato no existe en el repositorio).

## 7. Qué comparar entre los dos y por qué pueden empatar

Para que la comparación sea justa (corrección del 1 de diciembre de 2026):

- **Mismas entradas** (piezas, hojas, parámetros) y **mismas reglas** (material, veta, kerf, refilado, guillotina).
- **Misma clasificación de sobrantes.** Los dos métodos acomodan las piezas por separado, pero después sus sobrantes se clasifican en retazo o merma con **la misma función** (mismos mínimos, kerf, refilado y verificación de corte de borde a borde). Un mismo acomodo da las mismas áreas con cualquiera de los dos.
- **Mismas piezas.** La diferencia sólo se calcula si los dos colocan **exactamente las mismas piezas** (no basta con el mismo número). Si no, aparece "No comparable" con el motivo.

Qué mirar en la tabla:

| Columna | Pregunta |
|---|---|
| Hojas y A material | ¿cuánto material abrió cada uno? |
| Aprovechamiento | ¿qué parte de ese material se volvió piezas? |
| Retazos | ¿cuánto se guarda para otra orden? |
| Merma | ¿cuánto se pierde de verdad? |
| Piezas sin colocar | ¿colocaron lo mismo? |

Fórmulas de la comparación:

- Diferencia en puntos porcentuales = merma_base − merma_AG.
- Reducción relativa = 100 × (merma_base − merma_AG) / merma_base.
- Ejemplo: de 10 % a 8.5 % hay 1.5 puntos de diferencia y 15 % de reducción relativa.

**Por qué pueden empatar.** En casos pequeños hay pocas formas razonables de acomodar. Con la muestra hay una sola hoja: si los dos colocan las tres piezas, las colocan en esa hoja y el aprovechamiento es el mismo (63.54 %). Sólo puede cambiar cómo se reparte el resto entre retazo y merma. Un empate no es un error: el AG no se fuerza a ganar.

**Por qué pueden dar resultados distintos.** En casos grandes el AG suele usar menos hojas. Ojo: la merma sola puede engañar. En la medición industrial ([`evidencia/correccion_comparacion/medicion.md`](evidencia/correccion_comparacion/medicion.md)) el baseline abrió 13 hojas y el AG 7; las mermas quedaron casi iguales (5.47 % y 5.45 %), porque al baseline le sobraron muchos retazos grandes. La ventaja del AG está en el material que no abrió, no en la merma. Por eso hay que mirar las columnas juntas.

**Qué cambió con la corrección.** Antes, el baseline usaba otra regla para sus retazos (sólo el hueco encima de cada pieza y a la derecha de cada franja, por separado) y dejaba como merma huecos cortables que el AG sí recuperaba. Eso exageraba la ventaja del AG: en el caso maestro mostraba 1.35 puntos de ventaja y ahora empatan; en el caso industrial mostraba 46 % de reducción relativa y ahora 0.34 %.

## 8. Qué demuestra nuestro ejemplo y qué no

Demuestra:

- que los datos de la muestra entran al programa tal como se dibujaron (mm = cm × 10);
- que el programa respeta kerf, refilado, retazo mínimo y corte de borde a borde en un caso que se puede revisar a mano;
- que las cuentas de la pantalla cuadran (piezas + retazos + merma = hoja) y se pueden comparar con el cálculo a mano;
- cómo se comparan dos métodos con el mismo criterio, aunque empaten.

No demuestra:

- la reducción de merma de 12 a 18 % frente al histórico (KPI 1): falta el histórico real y el **piloto industrial de dos semanas**; la demostración escolar no lo sustituye;
- que el algoritmo encuentre el óptimo global;
- que las fórmulas de despiece sean las reales de SprintWindow;
- la aprobación de operarios (KPI 4) ni la adherencia > 95 % en planta (KPI 3);
- mediciones físicas: hasta que el equipo mida y anote, no existen.

## 9. Preguntas probables del profesor

1. **¿Qué es la merma?** Lo que sobra y no sirve: refilado, kerf y tiras menores que el retazo mínimo. Se calcula como hoja − piezas − retazos.
2. **¿Por qué el retazo no cuenta como merma?** Porque mide al menos 60 × 40 mm (en la muestra) y vuelve al inventario para otra orden (RN-06).
3. **¿Por qué 63.54 % y no más?** Las tres piezas suman 244 cm² y la hoja mide 384 cm²; con una sola hoja ningún acomodo cambia esa proporción.
4. **¿Sumaron el kerf aparte?** No. La merma se obtiene por diferencia y ya los incluye; sumarlos sería contarlos dos veces.
5. **¿El algoritmo encuentra el óptimo?** No lo garantiza. Es una heurística; en casos pequeños se contrastó con una enumeración exacta.
6. **¿Por qué el programa no dio exactamente su dibujo?** (si pasa) El dibujo es un acomodo manual de referencia; el programa minimiza una aptitud que combina merma, cola, retazos y material. Se comparan áreas y se explica dónde quedó el sobrante.
7. **¿Por qué empatan el AG y el baseline?** El caso es pequeño y los dos se miden con la misma regla de retazos. No forzamos que gane el AG.
8. **¿Qué corrigieron?** El baseline clasificaba sus retazos con otra regla y dejaba como merma huecos cortables; la ventaja del AG se exageraba. Ahora ambos usan la misma función y hay pruebas de regresión.
9. **¿Qué es selección por torneo?** Elegir 3 soluciones al azar y quedarse con la mejor como padre.
10. **¿Para qué sirve el elitismo?** Para que la mejor solución nunca se pierda.
11. **¿Qué hace el cruce OX?** Mezcla dos listas de piezas sin repetir ni perder ninguna.
12. **¿Cuándo se detiene?** A las 60 generaciones, tras 25 sin mejorar o a los 10 s.
13. **¿Su aptitud es la del PDF?** No exactamente: normaliza términos y agrega w4 y una penalización por piezas sin colocar. Existe un modo "ers" con la fórmula literal.
14. **¿Cumplen la reducción de 12 a 18 %?** No se puede afirmar. Se mide contra el histórico real en un piloto de dos semanas que no se ha hecho.
15. **¿Cargar la muestra borra datos reales?** No. Sólo funciona en la base separada `demo_cuaderno.db`; en cualquier otra se niega y no escribe nada. Hay pruebas automáticas de eso.
16. **¿Por qué no se gira una pieza con veta?** RN-02. En la muestra la hoja es lisa, así que sí se puede girar.

## 10. Guion para cinco integrantes

Duración sugerida: 20 minutos. Cada integrante debe poder contestar las preguntas de la sección 9, no sólo las de su bloque.

| Bloque | Integrante | Min. | Qué se hace | Ideas clave |
|---|---|---|---|---|
| 1. Problema y requisitos | 1 | 3 | lámina o pizarrón con entradas, restricciones y salidas (sección 1) | qué es SprintWindow; RN-01 a RN-06; qué se demuestra hoy y qué no (piloto, KPI) |
| 2. Dibujo y cálculos | 2 | 4 | mostrar el dibujo del cuaderno con la regla; desarrollar las cuentas (sección 4 y `MODELO_CUADERNO.md`) | 384 = 244 + 54.76 + 85.24; conversión cm/mm; no sumar dos veces kerf ni refilado; es un acomodo manual, no el óptimo ni una medición |
| 3. Algoritmos | 3 | 4 | explicar el AG (sección 5) y el baseline (sección 6) | cromosoma, aptitud, torneo, elitismo, cruces, mutaciones, parada; baseline por franjas como referencia didáctica |
| 4. Demostración de la página | 4 | 5 | pasos de la sección 11: **Cargar muestra del cuaderno**, revisar datos, **Optimizar** a mano, cuentas exactas, plano | leer los números reales que salgan; compararlos con el dibujo |
| 5. Comparación, conclusiones y limitaciones | 5 | 4 | tabla AG vs. baseline en pantalla; sección 7 y 8 | criterio común de retazos; pueden empatar; qué no demuestra; piloto de dos semanas pendiente |

## 11. Pasos exactos de la demostración

Preparación (antes de entrar, sin optimizar):

1. Terminal en la raíz del repositorio:

   ```bash
   cd optimizacion_cortes/backend
   source .venv/bin/activate            # Windows: .venv\Scripts\Activate.ps1
   python app.py --demo
   ```

   Debe decir `MODO DEMOSTRACIÓN: base separada; la base real cortes.db no se usa.`
2. Abrir **http://localhost:5000** en el navegador, pestaña **Planeación**. La tarjeta **Demostración** debe decir "Base de demostración: demo_cuaderno.db".

Frente al profesor:

1. Pulsar **Cargar muestra del cuaderno**. Debe aparecer **"Muestra cargada. Pulsa Optimizar"**.
2. Mostrar que todavía no hay corrida ("Aún no hay una simulación"), la cola con **MUESTRA-01** (2 piezas) y **MUESTRA-02** (1 pieza), y en **Inventario** la hoja **MUESTRA-CUADERNO** 240 × 160 × 1 mm, cantidad 1.
3. (Opcional) Pestaña **Parámetros**: kerf 2, refilado 5, separación adicional, retazo mínimo 60 × 40, guillotina, ambas, normalizada, w1 = 1, w2 = 0.5, w3 = 0.3, w4 = 1, ventana 2, semilla 7, población 30, generaciones 60, estancamiento 25, tiempo 10 s.
4. Volver a **Planeación** y pulsar **Optimizar** (acción manual del integrante 4).
5. Leer las métricas reales. Abrir **Cuentas verificables → Ver valores exactos** y comparar con el dibujo (38 400 / 24 400 / 5 476 / 8 524 mm² si el acomodo coincide).
6. Abrir el plano de la hoja; si se desea, el botón **1:1** para la plantilla a tamaño real.
7. Bajar a **Comparación con un acomodo de referencia (baseline)** y explicar (sección 7).
8. No pulsar **Confirmar orden de corte** salvo que el equipo lo haya decidido.

Para repetir desde cero (ensayos): pulsar otra vez **Cargar muestra del cuaderno**. Deja la base de demostración como al inicio (sin corridas, inventario completo); no duplica registros.

Si algo falla: si la tarjeta dice que no es la base de demostración, detener con `Ctrl + C` y arrancar con `python app.py --demo`. Si el navegador muestra "Frontend no compilado", falta `optimizacion_cortes/frontend/dist`.
