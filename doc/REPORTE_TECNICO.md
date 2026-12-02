# Reporte técnico · Optimización de cortes SprintWindow

Versión: 1 de diciembre de 2026. Reporte central del proyecto. No existía uno; los detalles siguen en los documentos enlazados.

Convención de este reporte:

- **[Esperado]**: valor calculado a mano o por un procedimiento independiente, antes de ejecutar el programa.
- **[Medido]**: resultado de una ejecución real, con comando y fecha.
- **[Pendiente]**: aún no existe; no se debe presentar como hecho.

No se incluyen fotografías, ejecuciones, mediciones físicas ni aprobaciones que no se hayan hecho. En particular: **la muestra del cuaderno no se ha optimizado** como parte de la preparación (se optimizará en vivo), **no hay mediciones físicas** del dibujo y **no hay aprobación del profesor ni de SprintWindow**.

Documentos relacionados:

| Documento | Contenido |
|---|---|
| [`proyecto.pdf`](proyecto.pdf) / [`proyecto.md`](proyecto.md) | ERS v1.0 (fuente de RN, RF, RNF, algoritmo y KPI) |
| [`GUIA_ESTUDIO_Y_EXPOSICION.md`](GUIA_ESTUDIO_Y_EXPOSICION.md) | explicación sencilla y guion de cinco integrantes |
| [`MODELO_CUADERNO.md`](MODELO_CUADERNO.md) | dibujo de la muestra y desarrollo de sus cuentas |
| [`MATRIZ_TRAZABILIDAD.md`](MATRIZ_TRAZABILIDAD.md) | estado estricto de cada requisito |
| [`FIDELIDAD_MOTOR_ERS.md`](FIDELIDAD_MOTOR_ERS.md) | motor contra la ERS término a término |
| [`CORRECCION_RN06_RETAZOS.md`](CORRECCION_RN06_RETAZOS.md) | corrección del 30 de noviembre (retazos del AG en guillotina) |
| [`MANUAL_USUARIO.md`](MANUAL_USUARIO.md) | uso del programa |
| [`GUION_DEMOSTRACION.md`](GUION_DEMOSTRACION.md), [`PLAN_CINCO_INTEGRANTES.md`](PLAN_CINCO_INTEGRANTES.md) | exposición y tareas |
| [`CASO_MAESTRO_PROTOTIPO.md`](CASO_MAESTRO_PROTOTIPO.md) | caso maestro de la maqueta (anterior a la muestra del cuaderno) |
| [`../optimizacion_cortes/doc/DECISIONES.md`](../optimizacion_cortes/doc/DECISIONES.md) | interpretación del desarrollador de los puntos abiertos |
| [`evidencia/correccion_comparacion/`](evidencia/correccion_comparacion/) | mediciones y salida de pruebas de esta revisión |

---

## 1. Arquitectura y ubicación de los componentes

Aplicación web: backend en Python (Flask, SQLite) que también sirve la interfaz React ya compilada.

| Capa | Archivo | Responsabilidad |
|---|---|---|
| API y servidor | `optimizacion_cortes/backend/app.py` | rutas `/api`, transacciones, huella de entradas, confirmación, opción `--demo` |
| Persistencia | `backend/cortes/db.py` | esquema SQLite, parámetros por defecto, revisión y huella SHA-256 |
| Orquestación | `backend/cortes/optimizer.py` | particiona por material, corre AG y baseline, reclasifica retazos, métricas, adherencia, comparación |
| Acomodo AG | `backend/cortes/ga.py` | algoritmo genético (población, torneo, elitismo, OX/PMX, mutaciones, parada) |
| Decodificadores | `backend/cortes/packing.py` | geometría, kerf y refilado; guillotina recursiva y MaxRects bottom-left |
| Acomodo baseline | `backend/cortes/baseline.py` | acomodo por franjas, escrito aparte del decodificador del AG |
| **Clasificación común de retazos** | `backend/cortes/retazos.py` (nuevo) | RN-06 a partir de la geometría final; la usan el AG y el baseline |
| Validación | `backend/cortes/validate.py` | solapes, kerf, área útil, mínimos de retazo, veta, guillotina, conteo de piezas |
| **Muestra del cuaderno** | `backend/cortes/muestra.py` (nuevo) | datos de la muestra y carga en la base de demostración separada |
| Planos | `backend/cortes/render.py` | PNG 300 DPI, plantilla 1:1 y ZIP |
| Despiece e importación | `backend/cortes/despiece.py`, `importer.py`, `validacion.py` | fórmulas seguras, .csv/.xlsx, validación de números |
| Interfaz | `optimizacion_cortes/frontend/src/*.jsx` → `frontend/dist/` | pantallas; `Planeacion.jsx` tiene el botón **Cargar muestra del cuaderno** |
| Pruebas | `backend/tests/` | pytest (incluye `test_retazos_comunes.py` y `test_muestra_cuaderno.py`, nuevos) |
| Mediciones | `backend/scripts/` | `medir_comparacion_justa.py` (nuevo), rendimiento, políticas, referencia exacta |

Flujo de una corrida (`POST /api/corridas`):

1. Se toma una foto de parámetros, lotes y órdenes, con revisión y huella.
2. `optimizer.optimize` separa por material (color, textura, espesor).
3. Por material: el AG busca un acomodo; el plan final se **reclasifica** con `retazos.classify_offcuts`; se valida.
4. Con las mismas piezas y hojas se corre el baseline por franjas; sus hojas se clasifican con **la misma** función y se validan.
5. Se arma la secuencia global de hojas, las métricas y la comparación.
6. Antes de guardar se verifica que las entradas no cambiaron.

## 2. Algoritmo genético (descripción fiel al código)

Archivo `backend/cortes/ga.py`.

| Elemento | Implementación |
|---|---|
| Cromosoma | tupla de genes `(índice de pieza, girar)`; permutación de todas las piezas del material |
| Decodificador | guillotina: *Best Area Fit* y corte que deja el sobrante mayor; libre: MaxRects bottom-left. Abre primero retazos (del menor al mayor) y luego hojas según la política (`mayor_area`, `menor_area` o `ambas`, que decodifica con las dos y conserva la de menor aptitud) |
| Población inicial | 5 órdenes heurísticos (cola, área, lado mayor, alto, ancho), con y sin girar al lado largo; el resto al azar |
| Selección | torneo determinístico k = 3 |
| Elitismo | ⌈5 % de la población⌉ pasa intacto |
| Cruce | OX o PMX (parámetro), probabilidad 0.9; la marca de giro viaja con su pieza |
| Mutación | probabilidad 0.3; una de: intercambio, inversión de tramo o cambio de giro (sólo si hay hojas sin veta) |
| Parada | G_max, X generaciones sin mejora o T_max; además un plazo global de la corrida repartido entre materiales |
| Retazos durante la búsqueda | lectura directa de los rectángulos libres del árbol de cortes (rápida). El plan **final** se reclasifica con la función común (sección 5) |

No garantiza el óptimo global. En 10 casos pequeños con la política "ambas" alcanzó el mínimo de material de una enumeración exacta independiente ([`FIDELIDAD_MOTOR_ERS.md`](FIDELIDAD_MOTOR_ERS.md) §2) [Medido el 30 de noviembre].

## 3. Baseline por franjas

Archivo `backend/cortes/baseline.py`. Recorre las piezas en el orden de la cola; las coloca de izquierda a derecha en franjas horizontales cuya altura es la de su primera pieza; gira sólo si no cabe y la hoja no tiene veta; usa primero el retazo más pequeño que sirva y luego las hojas en orden de registro. Todo patrón por franjas es guillotina.

Es **didáctico**: no es el histórico de corte manual de SprintWindow, que no existe en el repositorio. Se identifica así en la interfaz ("Baseline didáctico por franjas … No es el histórico real de corte manual").

Independencia: el baseline no usa los decodificadores del AG. Sólo comparte lo posterior al acomodo: la clasificación de sobrantes (`retazos.classify_offcuts`) y la validación (`validate.check_layout`).

## 4. Función de aptitud y diferencias con la ecuación del PDF

ERS, sección 4.2:

```
min F(x) = w1 · Σ_j (A_merma,j / A_hoja,j) + w2 · Σ_i P_i · ΔT_i − w3 · Σ_k A_retazo,k
```

Implementación por defecto (modo `normalizada`):

```
F = w1 · Σ_j (A_merma,j / A_hoja,j)
  + w2 · Σ_i P_i · ΔT_i / Σ_i P_i
  − w3 · Σ_k A_retazo,k / Σ_j A_hoja,j
  + w4 · (Σ_j A_hoja,j / Σ A_piezas − 1)
  + 1000 · (área sin colocar / área requerida)        [si penalizar_faltantes]
```

| Diferencia | Motivo | Estado |
|---|---|---|
| Término de cola dividido entre Σ P_i | que no crezca con el número de órdenes | desviación por validar (V) |
| Retazos como fracción del área de hojas | en mm² el término valdría millones y anularía a los demás | desviación por validar (V) |
| Término w4 agregado | sin él, el AG abría más hojas para ganar el premio de retazos | agregado, por validar (V) |
| Penalización por piezas sin colocar | la fórmula literal no distingue colocar o no colocar si falta inventario | agregado, por validar (V) |
| ΔT_i dentro del AG se mide por material y se escala | el AG resuelve un material a la vez | aproximación; la métrica reportada usa la secuencia global |

Existe el modo `ers` con la fórmula literal (retazos en m², sin w4). Poner w4 = 0 no basta para recuperarla. Detalle: [`FIDELIDAD_MOTOR_ERS.md`](FIDELIDAD_MOTOR_ERS.md) §3. La muestra usa el modo `normalizada` con w1 = 1, w2 = 0.5, w3 = 0.3, w4 = 1.

## 5. Defecto de clasificación de retazos y su corrección (1 de diciembre de 2026)

### 5.1 Defecto

El plan del AG y el baseline clasificaban sus sobrantes con reglas distintas:

- AG: lectura del árbol de cortes más una consolidación de huecos repartidos (corrección del 30 de noviembre).
- Baseline: regla propia por franjas: el hueco encima de cada pieza dentro de su franja, el resto a la derecha de cada franja y la banda superior, **cada uno por separado**.

Un mismo hueco cortable podía ser retazo en un plan y merma en el otro, lo que **exageraba la reducción de merma** mostrada en la comparación.

Caso conocido: hoja 1000 × 800 mm; piezas 200 × 500, 200 × 200 y 200 × 200; kerf 3 mm; refilado 10 mm con separación adicional; retazo mínimo 300 × 150 mm. El baseline coloca las piezas en (13, 13), (216, 13) y (419, 13). Encima de las dos piezas de 200 × 200 queda un hueco de **403 × 297 = 119 691 mm²**, cortable de borde a borde. La regla anterior lo partía en dos huecos de 200 × 297 (ninguno llega a 300 mm de lado largo) y lo dejaba como merma.

### 5.2 Corrección

Nuevo módulo `backend/cortes/retazos.py` con una única función `classify_offcuts(hoja, parámetros)`:

- Sólo lee la hoja y la posición y medida de cada pieza colocada. No sabe qué método produjo el acomodo y **no mueve piezas**.
- Usa los mismos parámetros para los dos planes: kerf, refilado, separación del refilado, mínimos L_min × A_min y modo de corte.
- En guillotina:
  1. busca, con programación dinámica sobre cortes de borde a borde en los bordes de las piezas, la descomposición que maximiza el área de regiones vacías que califican;
  2. intenta además una búsqueda voraz de rectángulos vacíos maximales (y sus partes recortadas en líneas de corte), aceptando cada uno sólo si el patrón completo (piezas + retazos) sigue siendo cortable de borde a borde (`validate.is_guillotine`);
  3. conserva la opción con mayor área recuperable (empate: menos retazos).
- En anidamiento libre: voraz sobre rectángulos vacíos maximales.
- Es determinista.

Uso: `optimizer.optimize` reclasifica el plan final del AG con ella (y comprueba que las piezas no cambiaron); `baseline.shelf_pack` clasifica sus hojas con ella; las áreas por hoja salen de una sola función `optimizer.layout_areas` para los dos planes. Durante la búsqueda el AG sigue usando la lectura rápida del árbol: RN-06 es una regla de clasificación y la búsqueda no cambia.

Comparación parcial: antes se exigía que AG y baseline dejaran sin colocar el **mismo número** de piezas. Ahora `compare_baseline` recibe los identificadores (material, pieza) de las piezas sin colocar de cada plan y exige que sean **las mismas**. Si no lo son, la comparación es "No comparable" con el motivo. También se reportan la diferencia de aprovechamiento y el material que el AG deja de usar, porque la merma sola puede engañar (sección 6).

### 5.3 Evidencia de regresión [Medido, 1 de diciembre de 2026]

`backend/tests/test_retazos_comunes.py`:

| Prueba | Qué comprueba |
|---|---|
| `test_known_case_baseline_now_recovers_the_cuttable_gap` | caso conocido: las piezas no se mueven; el retazo (216, 216) 403 × 297 aparece; no queda hueco cortable sin marcar; merma ≤ 173 546 − 119 691 mm² |
| `test_same_layout_gives_same_areas_regardless_of_method` | el acomodo del baseline y el del decodificador del AG, reconstruidos sin retazos y reclasificados, dan exactamente los mismos retazos, áreas y porcentajes que en su método de origen |
| `test_method_independence_on_random_instances` (10 variantes) | lo mismo en instancias aleatorias de 50 piezas, guillotina y libre, con validación geométrica completa |
| `test_end_to_end_identical_layout_gives_zero_difference` | con `optimize()`: cuando los dos métodos sólo pueden producir el mismo acomodo, las áreas y porcentajes son idénticos y la diferencia es 0 |
| `test_partial_comparison_requires_the_same_pieces` | mismo número de piezas sin colocar pero distintas → no comparable |
| `test_end_to_end_partial_plan_compares_identities` | plan parcial real: la misma pieza queda sin colocar en ambos → comparable |

Además, las pruebas anteriores de RN-06 (`test_guillotine_consolidates_split_offcut`, `test_consolidated_offcuts_valid_and_never_smaller`, `test_final_plan_marks_split_offcut`) y el caso maestro congelado (`test_caso_maestro.py`, firma idéntica con la semilla del caso y con otras cuatro) siguen pasando; en ellas la clasificación común nunca recupera menos área que la lectura directa del árbol de cortes del AG. Prueba adicional fuera de la suite: 710 hojas de 60 instancias aleatorias, ninguna con menos área de retazos que la lectura directa y todas válidas.

### 5.4 Efecto medido en la comparación [Medido]

Comando: `python scripts/medir_comparacion_justa.py` (desde `optimizacion_cortes/backend`). Salida completa: [`evidencia/correccion_comparacion/medicion.md`](evidencia/correccion_comparacion/medicion.md). Sobre las **mismas hojas del baseline** se calcula la merma con la regla anterior y con la común:

| Caso | Merma baseline antes | Merma baseline ahora | Merma AG | Ventaja AG antes | Ventaja AG ahora |
|---|---|---|---|---|---|
| Caso conocido (sólo baseline) | 173 546 mm² (21.69 %) | 53 573 mm² (6.70 %) | — | — | — |
| Caso maestro C-0001 | 31.1979 % | 29.8490 % | 29.8490 % | 1.35 pp (4.32 % relativo) | 0 pp (empate) |
| Datos industriales `seed.py`, semilla 42 | 10.1354 % | 5.4697 % | 5.4512 % | 4.68 pp (46.22 % relativo) | 0.02 pp (0.34 % relativo) |

En el caso industrial el AG usó 7 hojas y el baseline 13. La ventaja real del AG está en el material (menos hojas, mayor aprovechamiento), no en la merma neta. Con la regla anterior, la comparación atribuía esa ventaja a la merma.

Los números del caso industrial dependen del tiempo límite (25 s) y del equipo. Los del caso conocido y del caso maestro son deterministas.

Nota sobre documentos anteriores: `CORRECCION_RN06_RETAZOS.md` y la evidencia congelada `evidencia/caso_maestro/C-0001.json` se generaron con la versión anterior; sus valores de baseline (por ejemplo, merma del baseline 31.20 % en C-0001) ya no corresponden al programa actual. Se conservan como registro histórico. La firma del caso maestro (piezas, retazos y métricas del AG) no cambió.

## 6. Fórmulas de áreas y comparación justa

Por hoja j (áreas en mm², sin redondear):

```
A_material,j = W_j × H_j
A_piezas,j   = Σ ancho × alto de sus piezas
A_retazos,j  = Σ ancho × alto de sus retazos (classify_offcuts)
A_merma,j    = A_material,j − A_piezas,j − A_retazos,j
```

Globales: sumas sobre las hojas. Porcentajes sobre A_material: aprovechamiento, retazos y merma suman 100 %. Sin hojas, los porcentajes son N/A. La merma ya incluye refilado, kerf y sobrantes menores que el mínimo; no se suman aparte.

Comparación (`optimizer.compare_baseline`), sólo si ambos planes tienen hojas y dejan sin colocar **las mismas piezas**:

```
diferencia (pp)            = merma_base − merma_AG
reducción relativa (%)     = 100 × (merma_base − merma_AG) / merma_base     (N/A si merma_base = 0)
diferencia aprovechamiento = aprovechamiento_AG − aprovechamiento_base       (pp)
material ahorrado          = A_material,base − A_material,AG                 (mm²)
```

Condiciones de justicia: mismas entradas, mismas reglas (RN-01 a RN-06), misma clasificación de sobrantes, mismas piezas colocadas. El AG no se fuerza a ganar; pueden empatar.

## 7. Muestra del cuaderno

### 7.1 Datos (todos en mm) — cargados por `backend/cortes/muestra.py`

| Grupo | Valores |
|---|---|
| Inventario | `MUESTRA-CUADERNO`: 1 hoja 240 × 160, Blanco / Liso / 1 mm, sin veta direccional |
| Pedidos | `MUESTRA-01`: 2 piezas 110 × 70; `MUESTRA-02`: 1 pieza 150 × 60. Tipo Manual, mismo material, prioridad Normal, MUESTRA-01 primero; veta canónica "ancho" |
| Proceso | kerf 2; refilado 5; separación adicional; retazo mínimo 60 × 40; guillotina; selección de hoja "ambas" |
| Aptitud | normalizada; w1 = 1, w2 = 0.5, w3 = 0.3, w4 = 1; ventana 2 |
| AG | semilla 7; población 30; generaciones 60; estancamiento 25; tiempo 10 s |
| No fijados por el equipo | se dejan en su valor por defecto explícitamente: peso urgente 3, cruce OX, prob. cruce 0.9, prob. mutación 0.3, penalizar faltantes sí |

### 7.2 Cálculo independiente del acomodo manual [Esperado]

Dibujo en cm (×10 = mm): P1 (0.7, 0.7) 11 × 7; P2 (11.9, 0.7) 11 × 7; P3 (0.7, 7.9) 15 × 6; R1 (15.9, 7.9) 7.4 × 7.4.

| | cm² | mm² | % |
|---|---|---|---|
| Hoja | 384 | 38 400 | 100 |
| Piezas | 244 | 24 400 | 63.5416667 |
| Retazo R1 | 54.76 | 5 476 | 14.2604167 |
| Merma | 85.24 | 8 524 | 22.1979167 |

Desglose de la merma (no se suma aparte): banda de refilado 39 cm² + separación de 0.2 cm junto al refilado 15.04 cm² + kerf entre piezas y tiras menores que 6 × 4 cm 31.20 cm² = 85.24 cm². Desarrollo completo: [`MODELO_CUADERNO.md`](MODELO_CUADERNO.md) §4.

Comprobación automática del cálculo a mano [Medido]: `test_manual_layout_reference_values` construye ese acomodo en mm, lo valida (kerf, refilado, área útil, guillotina) y obtiene 38 400 / 24 400 / 5 476 / 8 524 mm² y los tres porcentajes; además la clasificación común asigna exactamente R1 = (159, 79) 74 × 74 mm a ese acomodo.

Estos valores son la referencia de **ese acomodo manual**. No son una medición física ni el óptimo global de merma.

### 7.3 Resultado del programa con la muestra [Pendiente]

No se ejecutó la optimización de la muestra como parte de la preparación. Se obtendrá en vivo pulsando **Optimizar**. Si el programa encuentra otro acomodo, se presentan sus resultados reales y se explican las diferencias ([`MODELO_CUADERNO.md`](MODELO_CUADERNO.md) §6). Para registrar lo ocurrido, anotar después de la exposición:

| Concepto | Valor en pantalla | Coincide con 7.2 |
|---|---|---|
| Hojas | | |
| A piezas / A retazos / A merma (mm²) | | |
| Aprovechamiento / retazos / merma (%) | | |
| Baseline: merma y si es comparable | | |
| Generaciones y criterio de parada | | |

### 7.4 Mediciones físicas [Pendiente]

Tabla para llenar en [`MODELO_CUADERNO.md`](MODELO_CUADERNO.md) §5. No hay fotografías ni mediciones a la fecha.

## 8. Matriz de requisitos (resumen) y limitaciones reales

Matriz completa con evidencias: [`MATRIZ_TRAZABILIDAD.md`](MATRIZ_TRAZABILIDAD.md).

| Grupo | Estado resumido |
|---|---|
| RN-01, RN-02, RN-03, RN-05 | cumplen con evidencia (pruebas automáticas) |
| RN-04 | parcial: mecanismo implementado; KPI 3 depende de calibrar w2 |
| RN-06 | cumple con evidencia; corregido el 30 de noviembre (AG) y el 1 de diciembre (criterio común con el baseline) |
| RF-01 a RF-05, RF-07, RF-09 a RF-11 | cumplen con evidencia |
| RF-06 | parcial: fórmulas de despiece de ejemplo |
| RF-08, RF-12 | cumplen con evidencia limitada (heurística sin óptimo garantizado; legibilidad con operarios pendiente) |
| RNF-01 a RNF-04 | cumplen con evidencia limitada o completa según el caso (medidos en un solo equipo) |
| KPI 1 (12–18 % frente al histórico) | **pendiente**: falta el histórico real y el piloto |
| KPI 2, 3, 4 | pendientes de demostrar en operación |
| Piloto industrial de 2 semanas | **pendiente**; no se puede hacer en la clase |

Limitaciones reales:

- El AG es una heurística: no garantiza el óptimo global.
- La aptitud por defecto no es la fórmula literal de la ERS (sección 4).
- El baseline es didáctico; no es el método manual real de SprintWindow.
- La clasificación de retazos no es un óptimo demostrado: la programación dinámica sólo considera cortes en los bordes de las piezas y se complementa con una búsqueda voraz; si la descomposición supera 40 000 regiones, sólo se usa la búsqueda voraz. Es la misma para los dos planes, que es lo que exige una comparación justa.
- La comparación AG vs. baseline de cada corrida **no demuestra** el KPI 1. **La demostración escolar no sustituye el piloto industrial de dos semanas ni demuestra por sí sola la reducción de 12–18 % frente al histórico.**
- Tiempos medidos en un solo equipo (i5-13420H).
- Fórmulas de despiece de ejemplo; PIN de administrador básico; SQLite con una optimización a la vez.

## 9. Procedimiento reproducible para cargar y presentar la muestra

1. Desde la raíz del repositorio:

   ```bash
   cd optimizacion_cortes/backend
   source .venv/bin/activate              # Windows: .venv\Scripts\Activate.ps1
   pip install -r requirements.txt        # sólo la primera vez
   python app.py --demo
   ```

   `--demo` usa `backend/data/demo_cuaderno.db` (se crea sola). La base real `data/cortes.db` no se abre. El caso maestro (`data/demo.db`) tampoco se toca.
2. Abrir http://localhost:5000 → **Planeación** → tarjeta **Demostración** → **Cargar muestra del cuaderno**. Mensaje: "Muestra cargada. Pulsa Optimizar".
   - Carga sólo inventario, pedidos y parámetros; no crea corridas, no llama al optimizador, no confirma ni descuenta inventario.
   - Repetirla deja la base de demostración otra vez en el estado inicial (sin corridas, inventario completo, mismos registros; la próxima corrida vuelve a ser C-0001).
   - En cualquier base que no se llame `demo_cuaderno*.db` responde 403 y no escribe nada; el botón aparece deshabilitado con la explicación.
3. Pulsar **Optimizar** manualmente durante la exposición. Revisar **Cuentas verificables → Ver valores exactos**, el plano y la comparación con el baseline.
4. Pasos detallados y reparto entre integrantes: [`GUIA_ESTUDIO_Y_EXPOSICION.md`](GUIA_ESTUDIO_Y_EXPOSICION.md) §10–11.

API equivalente (para pruebas): `POST /api/demo/muestra-cuaderno`; `GET /api/estado` informa `base` y `demo_cuaderno`.

## 10. Verificación realizada [Medido, 1 de diciembre de 2026]

Entorno: Linux, Python 3.12.3 (`optimizacion_cortes/backend/.venv`), i5-13420H; Node.js 22.19.0 para compilar la interfaz.

| Verificación | Resultado |
|---|---|
| `python -m pytest -v` (todas, incluidas las lentas), en bases temporales | **129 passed in 68.09 s** ([`evidencia/correccion_comparacion/pytest_completo.txt`](evidencia/correccion_comparacion/pytest_completo.txt)); antes de esta revisión eran 105 |
| Escenarios b) a i) (`demo/escenarios/ejecutar_escenarios.py`) | 32 de 32 comprobaciones correctas |
| Caso maestro contra lo congelado (`preparar_demo.py --verificar --db` a una base temporal) | C-0001 y C-0002 IGUAL |
| Carga de la muestra sin corridas ni optimizador | `test_sample_loads_only_inputs_and_never_optimizes` (el optimizador se reemplaza por uno que falla si se llama; 0 corridas; inventario sin descontar) |
| Base real intacta | misma prueba: SHA-256 de una base "real" con datos igual antes y después; `test_refuses_any_base_that_is_not_the_separate_demo` (cortes.db, demo.db y otras: 403 y archivo idéntico) |
| Sin duplicados | `test_repeating_the_load_does_not_duplicate` (3 cargas → 1 lote, 2 órdenes, 2 renglones de piezas, 0 corridas) |
| Restaurar después de un ensayo | `test_reload_after_a_rehearsal_restores_the_initial_state` (en una base temporal, con tiempo de 2 s: optimiza y confirma un ensayo y vuelve a cargar; no se usa para reportar resultados de la muestra) |
| Arranque real | `python app.py --demo` sobre una base temporal: `/api/estado` marca la base de demostración; dos cargas dejan 1 hoja y 2 órdenes; `/api/corridas` vacío. `--demo --db otra.db` se rechaza |
| Interfaz | `npm run build` recompiló `frontend/dist` |
| Base real del equipo | `optimizacion_cortes/backend/data/cortes.db` no se abrió en esta revisión (fecha de modificación 30 nov 13:45, anterior a la sesión); SHA-256 al terminar: `c15ddaf4aad5eb00fb76ae5414b0facefc82a317809cbea17f8104ce4c838969` |

## 11. Pendientes

| Pendiente | Responsable sugerido | Tipo |
|---|---|---|
| Optimizar la muestra en vivo y anotar la tabla 7.3 | Integrante 4 | evidencia |
| Dibujar el modelo, fotografiar con regla y llenar las mediciones | Integrantes 2 y 5 | evidencia física |
| Ensayar el guion de cinco integrantes | todos | exposición |
| Subir los cambios al repositorio (el agente no hace commits) | Integrante 1 | repositorio |
| Histórico real de merma, piloto de 2 semanas y aprobación de operarios | SprintWindow | KPI 1–4 |
| Validar con Ingeniería: aptitud normalizada, w4, separación del refilado, fórmulas de despiece | SprintWindow | decisiones (V) |
