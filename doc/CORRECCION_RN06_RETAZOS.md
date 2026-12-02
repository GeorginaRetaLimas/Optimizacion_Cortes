# Corrección RN-06: retazos que se reportaban como merma (modo guillotina)

> **Actualización del 1 de diciembre de 2026.** La consolidación descrita aquí se reemplazó por una clasificación **común** al AG y al baseline (`backend/cortes/retazos.py`), que depende sólo de la geometría final. El plan final ya no se vuelve a decodificar: se reclasifica. Motivo y evidencia: [`REPORTE_TECNICO.md`](REPORTE_TECNICO.md) §5. Los números de este documento se midieron con la versión del 30 de noviembre y se conservan como registro.

Fecha: 30 de noviembre de 2026 · Equipo de prueba: Linux, Python 3.13 · Evidencia en [`evidencia/correccion_rn06/`](evidencia/correccion_rn06/)

## 1. El defecto

RN-06 pide que **todo** sobrante rectangular de al menos L_min × A_min (300 × 150 mm por defecto) se etiquete como "Retazo Recuperable" y no como merma.

En modo guillotina, el decodificador guarda el espacio libre como un árbol de cortes: rectángulos libres que no se traslapan. `extract_offcuts` (en `packing.py`) revisaba **cada rectángulo libre por separado**. Cuando un hueco grande quedaba partido en dos o más rectángulos pegados, ninguno calificaba solo y el hueco completo se pintaba gris como merma.

Ejemplo mínimo (prueba `test_guillotine_consolidates_split_offcut`): hoja de 1000 × 800 mm con dos piezas de 200 × 500 mm, kerf 3 y refilado 10. Arriba de las piezas sobra un hueco de **403 × 271 mm**. La partición lo deja como dos tiras de unos 200 × 271, que no llegan a 300 mm de largo, así que el hueco se reportaba como merma.

Consecuencias:

- la merma reportada salía más alta que la real (RF-10, pie del plano RF-12);
- al confirmar el corte, ese material no se daba de alta en el inventario como retazo (RF-03);
- en anidamiento libre no pasaba (0 hojas afectadas), porque ese modo ya usa rectángulos libres maximales.

## 2. La corrección

Archivos: `optimizacion_cortes/backend/cortes/packing.py` y `optimizacion_cortes/backend/cortes/optimizer.py`.

1. **Lectura directa (sin cambios):** primero se toman, igual que antes, los rectángulos libres del árbol que califican.
2. **Consolidación:** si todavía queda espacio vacío que califica y no se marcó, se calculan los rectángulos vacíos **maximales** (como en anidamiento libre) y se eligen de forma voraz, del mayor al menor. Cada candidato se acepta **solo si el patrón completo (piezas + retazos) sigue siendo cortable de borde a borde**, comprobado con el mismo `is_guillotine` que usa el validador. Si un hueco maximal cruza una línea de corte, se prueban sus partes recortadas hasta esa línea.
3. Se prueban dos variantes (desde cero y conservando los de la lectura directa) y se queda la de mayor área recuperable. Así nunca se recupera menos área que antes.
4. **Dónde se aplica:** solo al **plan final**. `optimizer.py` vuelve a decodificar el mejor cromosoma con `consolidate_offcuts=True` y comprueba que las piezas queden exactamente en las mismas posiciones; si no, rechaza la corrida. El algoritmo genético sigue usando la lectura directa en cada evaluación. RN-06 es una regla de clasificación ("informativa / operativa"), así que la búsqueda no tiene por qué cambiar.

Por qué no dentro del AG: se probó primero así, y el decodificador pasó de 0.2 a 1.1 ms por cromosoma. Con 2 y 4 materiales el AG llegó al límite de 25 s (antes paraba por estancamiento en 14–16 s) y la calidad bajó un poco. Aplicándola solo al plan final, los tiempos y la calidad quedan iguales que antes (sección 4.3).

## 3. Pruebas nuevas (`tests/test_motor.py`)

| Prueba | Qué comprueba | Con el código original |
|---|---|---|
| `test_guillotine_consolidates_split_offcut` | el caso de 1000 × 800: el retazo 403 × 271 aparece, las piezas no se mueven, el validador no reporta errores y las áreas cuadran | no aplica (usa el parámetro nuevo) |
| `test_consolidated_offcuts_valid_and_never_smaller` (4 semillas, 60 piezas) | la consolidación no mueve piezas, el patrón sigue siendo válido y cortable en guillotina, y el área de retazos nunca baja | no aplica |
| `test_final_plan_marks_split_offcut` | extremo a extremo con `optimize()`: ninguna hoja del plan entregado deja un hueco cortable ≥ mínimo marcado como merma | **falla**: encuentra el hueco 403 × 271 sin marcar |

La última prueba usa una hoja con veta direccional para que el AG no pueda esquivar el caso girando piezas.

## 4. Resultados

### 4.1 Corrida industrial (`seed.py`, semilla 42, misma corrida antes y después)

Mismas 7 hojas, mismas 101 piezas en **las mismas posiciones** (comprobado pieza por pieza en `comparacion.json`).

| Hoja | Antes: retazos / merma | Después: retazos / merma | Hueco que se recupera |
|---|---|---|---|
| H002 | 0 retazos · 9.66 % | 1 retazo · 7.94 % | 383 × 251 mm |
| H003 | 3 retazos · 8.71 % | 4 retazos · 7.34 % | 181 × 424 mm |
| H001, H004–H007 | sin cambio | sin cambio | — |

| Global | Antes | Después |
|---|---|---|
| Aprovechamiento | 74.08 % | 74.08 % (igual: mismas piezas y hojas) |
| Merma neta | 5.99 % | **5.48 %** |
| Área en retazos | 19.93 % (24 retazos) | **20.44 % (26 retazos)** |
| Costo estimado de la merma | $549 | **$504** |

Al confirmar el corte en la versión corregida (`POST /api/corridas/1/confirmar`, HTTP 200) se dieron de alta los 26 retazos, entre ellos `RZ-C-0001-005` (383 × 251 mm) y `RZ-C-0001-009` (181 × 424 mm), que antes se habrían perdido como merma.

Capturas:

- [`comparacion_H002.png`](evidencia/correccion_rn06/comparacion_H002.png) y [`comparacion_H003.png`](evidencia/correccion_rn06/comparacion_H003.png): plano antes y después, lado a lado, con el hueco en un recuadro rojo.
- [`comparacion_metricas_interfaz.png`](evidencia/correccion_rn06/comparacion_metricas_interfaz.png): las métricas de la pantalla Planeación antes y después.
- [`interfaz_despues_plano_H002.png`](evidencia/correccion_rn06/interfaz_despues_plano_H002.png): el plano H002 abierto en la aplicación, ya con el retazo verde.
- `interfaz_antes_planeacion.png`, `interfaz_despues_planeacion.png`: pantallas completas.
- `planos_antes/` y `planos_despues/`: los 7 PNG y el `reporte.csv` de cada versión.

### 4.2 Instancias aleatorias (`scripts/medir_retazos_rn06.py`)

358 hojas en guillotina; cada hueco se busca por enumeración exhaustiva, independiente del motor.

| Versión | Hojas con hueco **cortable** sin marcar | Hojas con hueco no cortable | Retazos (% del material) | Errores de validación |
|---|---|---|---|---|
| Antes | 53 (14.8 %) | 7 | 30.75 % | 0 |
| Después | **0 (0.0 %)** | 11 | 31.11 % | 0 |

Los huecos "no cortables" no se pueden sacar sin cortar a través de una pieza o de otro retazo, así que está bien que cuenten como merma. Que suban de 7 a 11 es esperado: una hoja cuenta en esa columna solo cuando ya no le queda ningún hueco cortable, y después de la corrección hay más hojas en esa situación.

### 4.3 Rendimiento (RNF-01, `scripts/medir_rendimiento.py --rapido`, 200 piezas y 50 hojas)

| Materiales | Antes: s · aprov. · merma · retazos | Después: s · aprov. · merma · retazos |
|---|---|---|
| 1 | 25.14 · 76.57 · 5.52 · 17.90 | 25.31 · 76.57 · 5.52 · 17.91 |
| 2 | 15.95 · 72.75 · 5.12 · 22.14 | 15.92 · 72.75 · 5.12 · 22.14 |
| 4 | 14.30 · 70.63 · 4.75 · 24.63 | 14.60 · 70.63 · 4.75 · 24.63 |

Sin cambios fuera del ruido de medición; sigue por debajo de 30 s.

### 4.4 Regresión

- `pytest`: **105 passed** (99 anteriores + 6 nuevas). Salida en [`salida_pruebas.txt`](evidencia/correccion_rn06/salida_pruebas.txt) y [`pruebas_terminal.png`](evidencia/correccion_rn06/pruebas_terminal.png).
- `preparar_demo.py --verificar`: C-0001 y C-0002 **IGUAL** a las corridas congeladas. El caso maestro no tenía huecos partidos, así que su evidencia no cambia y no hubo que volver a congelarla.
- `verificar_caso_maestro.py`: 54 comparaciones correctas.
- `ejecutar_escenarios.py`: 32 de 32.

## 5. Cómo reproducirlo (Linux, desde la raíz del repositorio)

```bash
cd optimizacion_cortes/backend
source .venv/bin/activate
python -m pytest tests/test_motor.py -k "consolid or split or final_plan" -v   # las 6 pruebas nuevas
python -m pytest                                                              # las 105
python scripts/medir_retazos_rn06.py                                          # tabla 4.2 (~30 s)
```

La corrida de la sección 4.1 se obtuvo así, con el código original (zip recibido el 30 de noviembre) y con el corregido:

```bash
python seed.py data/demo_ind.db --confirmar-borrado
python app.py --db data/demo_ind.db
# en otra terminal:
curl -X PUT -H 'Content-Type: application/json' -H 'X-Admin-Pin: 1234' -d '{"semilla": 42}' localhost:5000/api/parametros
curl -X POST -H 'Content-Type: application/json' -d '{}' localhost:5000/api/corridas
```

## 6. Límites

- La consolidación es voraz (elige primero el hueco más grande). No garantiza la combinación de retazos de mayor área posible, pero sí que no quede ningún hueco cortable ≥ mínimo sin marcar, según la enumeración de la sección 4.2.
- Como el AG no "ve" la consolidación, no busca a propósito acomodos que la aprovechen. Integrarla en la aptitud sería una mejora futura si se acelera el cálculo.
- El término de aptitud que se muestra en la tabla por material sigue siendo el de la búsqueda (con la lectura directa).
