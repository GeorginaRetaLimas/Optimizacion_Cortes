# Fidelidad del motor a la ERS (paso 3)

Contraste punto por punto entre `doc/proyecto.pdf` (ERS v1.0, secciones 2 y 4) y el código de `optimizacion_cortes/backend/cortes/`. Cuando el programa se aparta de la ERS se dice aquí; estar documentado no significa que el cliente lo haya aprobado. `optimizacion_cortes/doc/DECISIONES.md` es la interpretación del desarrollador.

## 1. Reglas de negocio

| Regla | Qué pide la ERS | Qué hace el código | Archivo y prueba | Estado |
|---|---|---|---|---|
| RN-01 material | color, textura y espesor exactos | agrupa por (color, textura, espesor) ignorando mayúsculas y espacios | `optimizer.material_key`; `test_material_homogeneity_and_grain`, escenario b | cumple |
| RN-02 veta | con veta no se gira; liso sí | se evalúa POR HOJA: en hojas con veta nunca se gira, en hojas lisas del mismo material sí. La veta corre a lo largo del ancho (eje X) y cada pieza indica qué lado va paralelo a la veta | `packing.PackParams.can_rotate`, `validate.check_layout`; `test_mixed_grain_inventory_rotates_only_on_plain_sheets`, `test_grain_blocks_rotation_on_directional_sheet`, escenario c | cumple; la convención de ejes es decisión por validar |
| RN-03 kerf | separación entre piezas y respecto a los bordes de refilado | kerf entre cualquier par de elementos (piezas y retazos). Respecto al refilado hay dos modos; por defecto "adicional" | `packing.PackParams.edge`; `test_trim_separation_modes` | cumple en modo "adicional" |
| RN-04 cola | priorizar el inicio de la cola; agrupar solo dentro de una ventana | término w2 con ventana; secuencia global por orden más prioritaria de cada hoja; adherencia medida sobre la secuencia final | `ga._displacement`, `optimizer.queue_adherence`; `test_adherence_*` | cumple el mecanismo; KPI 3 depende de calibrar w2 (sección 4) |
| RN-05 guillotina o libre | configurable | partición recursiva o MaxRects bottom-left; verificador independiente de guillotina | `packing._GuillotineBin`, `_MaxRectsBin`, `validate.is_guillotine`; 24 variantes en `test_layouts_are_geometrically_valid` | cumple; la secuencia de cortes del caso físico está en `CASO_MAESTRO_PROTOTIPO.md` |
| RN-06 retazos | sobrante ≥ L_min × A_min se marca como retazo | retazos disjuntos, separados por kerf, dentro de la zona de colocación y validados contra el mínimo; al confirmar se dan de alta y se usan antes que hojas nuevas. Desde el 1 dic el plan del AG y el baseline usan la misma clasificación (`retazos.classify_offcuts`) | `retazos.classify_offcuts`, `packing.extract_offcuts` (durante la búsqueda), `validate.check_layout`; `test_retazos_comunes.py`, `test_offcuts_respect_minimums`, `test_validator_checks_offcut_bounds_and_minimums`, `test_offcut_from_first_run_is_reused_in_second_run` | cumple |

### 1.1 Hojas con distinta direccionalidad en el mismo material

Antes, si un lote de un material tenía veta, se prohibía girar en TODAS las hojas de ese material. La auditoría lo reprodujo: lote A con veta de 200 × 200, lote B liso de 500 × 1000 y una pieza de 800 × 300 que solo cabe girada en B. Quedaba pendiente sin motivo.

Política elegida: la veta es una propiedad de cada hoja física. La pieza se gira solo en hojas lisas. La tabla por material de la interfaz avisa "Por hoja: n con veta, m sin veta". Se descartó rechazar el inventario mixto porque la ERS define la restricción en términos de la hoja ("si la hoja posee una textura direccional"). Queda por validar con SprintWindow si dos lotes con el mismo color y textura pueden diferir en veta en la realidad; si no pueden, convendría separar la textura en el catálogo.

### 1.2 Separación en el límite del refilado

RN-03 dice "respecto a los bordes de refilado". Hay dos lecturas:

- "Adicional" (por defecto desde esta revisión): la línea de refilado está a r mm del borde y la primera pieza empieza a r + k. Es la lectura literal y la más conservadora: nunca deja menos separación.
- "Incluida" (comportamiento anterior): el kerf del corte de refilado cae dentro de la banda r, por eso se exige r ≥ k y la pieza puede empezar en r.

Las dos están en Parámetros, "Separación respecto al refilado". Cuál corresponde a la sierra real lo decide Ingeniería; no hay equivalencia demostrada entre ambas.

Validación: piezas y retazos se comprueban dentro de [borde, W − borde] × [borde, H − borde], con borde = r + k o r según el modo (`validate.check_layout`).

## 2. Política de apertura de hojas

Cuando una pieza no cabe en las hojas abiertas, el decodificador abre otra. Siempre prueba primero los retazos, del más pequeño al más grande (RF-03). Para las hojas nuevas había una sola regla: la de mayor área. Con inventario heterogéneo eso desperdicia material: una pieza de 100 × 100 abría la hoja de 3000 × 2000 aunque hubiera una de 500 × 500.

Se agregó el parámetro "Apertura de hojas nuevas":

- `mayor_area`: la regla anterior.
- `menor_area`: la hoja más pequeña donde cabe la pieza.
- `ambas` (por defecto): cada cromosoma se decodifica con las dos reglas y se conserva la de menor aptitud. El cromosoma sigue siendo (ID_Pieza, Rotación) como pide la ERS.

Comparación contra una referencia exacta independiente (`backend/scripts/referencia_exacta.py`, que enumera todas las combinaciones de hojas y todos los repartos de piezas con un verificador exacto de guillotina, sin usar el código del motor). Se mide el área de material consumida; la referencia da el mínimo posible.

Salida de `python scripts/comparar_politicas.py` (✔ = igual al mínimo exacto; entre paréntesis las hojas usadas). Copia en `doc/evidencia/mediciones/comparar_politicas.md`.

| Instancia | Óptimo exacto (m²) | mayor_area (m²) | menor_area (m²) | ambas (m²) |
|---|---|---|---|---|
| Auditoría H5: 1 pieza 100x100; hojas 500x500 y 3000x2000 | 0.2500 (A500) | 6.0000 ✘ (B3000) | 0.2500 ✔ (A500) | 0.2500 ✔ (A500) |
| Hojas 2440x1220 y 1220x1000, 3 piezas medianas | 1.2200 (C) | 2.9768 ✘ (G) | 1.2200 ✔ (C) | 1.2200 ✔ (C) |
| Conviene la hoja grande: 4 piezas 600x600; hojas 700x700 (x4) y 1250x1250 | 1.5625 (G1250) | 1.5625 ✔ (G1250) | 1.9600 ✘ (P700+P700+P700+P700) | 1.5625 ✔ (G1250) |
| Mixta: 2 piezas 1100x500 + 2 piezas 300x200; hojas 1250x1250, 1200x600 (x2) | 1.5625 (G1250) | 1.5625 ✔ (G1250) | 3.0025 ✘ (M1200+M1200+G1250) | 1.5625 ✔ (G1250) |
| Aleatoria 1 (semilla 11): 5 piezas | 1.5000 (S2) | 2.9768 ✘ (S3) | 1.5000 ✔ (S2) | 1.5000 ✔ (S2) |
| Aleatoria 2 (semilla 11): 3 piezas | 1.4884 (S2) | 2.9768 ✘ (S3) | 1.4884 ✔ (S2) | 1.4884 ✔ (S2) |
| Aleatoria 3 (semilla 11): 2 piezas | 1.2200 (S2) | 2.9768 ✘ (S3) | 1.2200 ✔ (S2) | 1.2200 ✔ (S2) |
| Aleatoria 4 (semilla 11): 4 piezas | 1.0000 (S1+S1) | 2.9768 ✘ (S3) | 1.0000 ✔ (S1+S1) | 1.0000 ✔ (S1+S1) |
| Aleatoria 5 (semilla 11): 4 piezas | 1.2200 (S2) | 2.9768 ✘ (S3) | 1.2200 ✔ (S2) | 1.2200 ✔ (S2) |
| Aleatoria 6 (semilla 11): 2 piezas | 0.5000 (S1) | 2.9768 ✘ (S3) | 0.5000 ✔ (S1) | 0.5000 ✔ (S1) |

mayor_area: alcanza el mínimo de material en 2 de 10 instancias
menor_area: alcanza el mínimo de material en 8 de 10 instancias
ambas: alcanza el mínimo de material en 10 de 10 instancias

Lectura: "mayor_area" pierde cuando hay hojas chicas que bastan; "menor_area" pierde cuando una hoja grande evita abrir varias chicas; "ambas" alcanzó el mínimo en los 10 casos. Son casos de 1 a 5 piezas: no demuestran que el motor encuentre el óptimo en casos grandes, y un algoritmo genético no lo garantiza.

En el caso de 200 piezas con hojas de 2440 × 1220 y 3050 × 1220 (sección 4) "menor_area" usó menos área de material pero más hojas que "mayor_area"; "ambas" quedó igual que "mayor_area". La elección depende de los pesos de la aptitud.

## 3. Función de aptitud, término por término

ERS, sección 4.2:

```
min F(x) = w1 · Σ_j (A_merma,j / A_hoja,j) + w2 · Σ_i P_i · ΔT_i − w3 · Σ_k A_retazo,k
```

| Término | ERS literal | Modo "ers" del programa | Modo "normalizada" (por defecto) | Diferencia |
|---|---|---|---|---|
| Merma | w1 · Σ A_merma,j / A_hoja,j | igual | igual | ninguna. A_merma excluye los retazos (si no, un retazo contaría como merma y como bono) |
| Cola | w2 · Σ P_i · ΔT_i | w2 · Σ P_i · ΔT_i | w2 · Σ P_i · ΔT_i / Σ P_i | la versión normalizada divide entre la suma de prioridades para que el término no crezca con el número de órdenes |
| Retazos | − w3 · Σ A_retazo,k | − w3 · Σ A_retazo,k en m² | − w3 · Σ A_retazo,k / Σ A_hoja,j | la ERS no fija unidad. En mm² el término valdría millones y anularía a los otros; por eso el modo literal usa m². La versión normalizada usa fracción del área consumida |
| Consumo | no existe | no se usa | + w4 · (Σ A_hoja / Σ A_piezas − 1) | término agregado. Sin él, el motor abría más hojas para ganar el bono de retazos (DECISIONES.md, sección 4) |
| Faltantes | no existe | + 1000 · área sin colocar / área requerida, si "Penalizar piezas sin colocar" = Sí | igual | protección agregada. Sin ella la fórmula literal no distingue entre colocar o no una pieza cuando falta inventario |

Detalles comunes a los dos modos:

- ΔT_i se calcula dentro de cada material (el AG resuelve un material a la vez, RF-07). Para aproximar el atraso global, el desplazamiento local se multiplica por (órdenes totales / órdenes del material) antes de restar la ventana. Los empates de terminación se resuelven de forma pesimista dentro de la aptitud, para que el AG no reparta una orden temprana hasta la última hoja. La métrica que se reporta no usa nada de esto: se recalcula sobre la secuencia global final.
- P_i = 1 para normal y `peso_urgente` (3) para urgente.
- Unidades: áreas en mm² salvo el término de retazos del modo literal (m²); los cocientes no tienen unidad; ΔT en posiciones de la cola.
- Pesos por defecto: w1 = 1, w2 = 0.5, w3 = 0.3, w4 = 1, ventana 2.

Poner w4 = 0 NO recupera la fórmula de la ERS: siguen las normalizaciones y la penalización. Para la fórmula literal hay que elegir "Literal de la ERS" y "Penalizar piezas sin colocar = No". Esa combinación existe en el programa, pero no se recomienda sin evaluarla: cuando falta inventario puede dejar sin colocar piezas grandes si eso reduce la merma.

Evaluación de los dos modos (200 piezas, 1 material, 25 s): la tabla está en la sección 4. El modo literal usó más hojas y más área de material que el normalizado con la misma semilla, porque el bono de retazos en m² empuja a dejar sobrantes grandes. Ninguno de los dos se declara aprobado: los pesos y la forma de la aptitud los calibra Ingeniería de Procesos.

## 4. Rendimiento y calidad medidos

Salida de `python scripts/medir_rendimiento.py` (copia en `doc/evidencia/mediciones/rendimiento.md`). Durante una parte de esta medición se ejecutaban en paralelo los escenarios de demostración, así que los tiempos son, si acaso, algo mayores que en un equipo sin carga.

### Tiempos con parámetros por defecto (T_max = 25 s)

Equipo: 13th Gen Intel(R) Core(TM) i5-13420H · 12 hilos · Linux 7.0.0-34-generic · Python 3.12.3

| Caso | Materiales | Segundos | Hojas | Aprov. % | Merma % | Retazos % | Adherencia % | Piezas colocadas |
|---|---|---|---|---|---|---|---|---|
| 200 piezas / 50 hojas | 1 | 25.18 | 19 | 76.57 | 5.83 | 17.60 | 100.00 | 200/200 |
| 200 piezas / 50 hojas | 2 | 22.40 | 20 | 72.75 | 5.12 | 22.14 | 100.00 | 200/200 |
| 200 piezas / 50 hojas | 4 | 22.55 | 22 | 70.63 | 4.75 | 24.63 | 90.00 | 200/200 |

Extremo a extremo por la API (4 materiales, 40 órdenes): importar 0.01 s (HTTP 200) · optimizar 18.97 s (HTTP 201) · generar ZIP de 26 planos 23.43 s (6.9 MB). El requisito RNF-01 aplica al motor (optimizar).

### Calidad por política de hoja y modo de aptitud (1 material, 200 piezas, 50 hojas, T_max 25 s)

| Política | Aptitud | Hojas | Área material m² | Aprov. % | Merma % | Retazos % | Adherencia % | Seg. |
|---|---|---|---|---|---|---|---|---|
| mayor_area | normalizada | 19 | 70.699 | 76.57 | 5.46 | 17.97 | 100.00 | 25.2 |
| mayor_area | ers | 21 | 78.141 | 69.28 | 5.55 | 25.17 | 100.00 | 19.6 |
| menor_area | normalizada | 23 | 68.466 | 79.07 | 6.42 | 14.51 | 100.00 | 25.3 |
| menor_area | ers | 25 | 74.420 | 72.75 | 5.79 | 21.47 | 100.00 | 25.2 |
| ambas | normalizada | 19 | 70.699 | 76.57 | 5.83 | 17.60 | 100.00 | 25.2 |
| ambas | ers | 21 | 78.141 | 69.28 | 5.91 | 24.80 | 100.00 | 25.3 |

Baseline didáctico por franjas (mismas entradas): 24 hojas, merma 6.31 %, aprovechamiento 75.78 %.

En el caso de 1 material el algoritmo genético usó 19 hojas con merma de 5.83 % y el baseline por franjas 24 hojas con merma de 6.31 %: 0.48 puntos de diferencia y 7.6 % de reducción relativa de la merma. Es un dato sintético y didáctico, no el KPI 1.

Notas:

- Con 4 materiales y w2 = 0.5 la adherencia no supera 95 % en este caso sintético. Con w2 = 2 llegó a 100 % pero usó 26 hojas en vez de 22 (medición del 30 de noviembre de 2026 con semilla 1). Es el compromiso que la ERS deja a "peso de prioridad de cola frente al ahorro de material" (RF-09).
- El tiempo de la corrida termina cerca de T_max porque el AG usa todo el tiempo disponible; nunca pasó de 30 s en el equipo de prueba.

## 5. Algoritmo genético

| Elemento ERS 4.3 / 4.4 | Implementación | Prueba |
|---|---|---|
| Gen (ID_Pieza, Estado_Rotación) | tupla (índice, bool) | `test_crossovers_keep_valid_permutations` |
| Torneo determinístico k = 3 | `GeneticOptimizer._tournament` | escenario h |
| Elitismo 5 % | `ceil(0.05 · población)` individuos pasan intactos | `test_ga_improves_over_initial_population` (la mejor aptitud nunca empeora) |
| OX o PMX | `_ox`, `_pmx`; la rotación viaja con su pieza | 200 cruces aleatorios + escenario h |
| Mutación swap, inversión, rotación | `_mutate`; la rotación solo si alguna hoja del material es lisa | |
| Parada G_max, X sin mejora, T_max | las tres, más un plazo global de la corrida | escenario h |

El plazo global es nuevo: antes cada material recibía al menos 1 s y la población inicial se evaluaba completa, lo que con muchos materiales podía pasar del límite. Ahora el tiempo restante se reparte por piezas pendientes y la población aleatoria deja de evaluarse si se acaba el plazo (las soluciones heurísticas iniciales se evalúan siempre).

No se promete óptimo global. Lo que se afirma es: cada plano pasa el validador geométrico; en casos pequeños el motor alcanzó el mínimo de material de la enumeración exacta; frente al baseline por franjas la merma se compara con las mismas reglas.

## 6. Despiece (RF-06)

Las reglas precargadas (Enrollable, Vertical, Panel japonés) son de referencia y lo dicen en la interfaz. La ERS no trae fórmulas industriales, así que no se pueden validar aquí. Para la clase se agregó en la base de demostración el tipo "Panel didáctico" y su derivación está en `CASO_MAESTRO_PROTOTIPO.md`. La validación de fórmulas reales queda como tarea de Ingeniería de SprintWindow.

Cambio de esta revisión: editar una orden ya no recalcula sus piezas si no cambian tipo, ancho, alto ni cantidad (`test_editing_order_keeps_pieces_when_rules_change`). Antes, cambiar el nombre del cliente aplicaba en silencio las reglas nuevas.
