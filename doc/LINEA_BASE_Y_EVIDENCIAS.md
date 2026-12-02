# Línea base, reproducción de hallazgos y evidencias

Registro de lo que se ejecutó el 30 de noviembre de 2026, con qué comandos y qué salió. Las salidas completas están en `doc/evidencia/mediciones/`.

## 1. Entorno

| Elemento | Valor |
|---|---|
| Equipo | 13th Gen Intel Core i5-13420H, 12 hilos, 15 GiB de RAM |
| Sistema | Linux 7.0.0-34-generic (Ubuntu 24.04) |
| Python | 3.12.3, entorno `optimizacion_cortes/backend/.venv` |
| Dependencias | Flask 3.1.3, Pillow 13.0.0, Matplotlib 3.11.2, openpyxl 3.1.5, pytest 9.2.0 |
| Node.js | 22.19.0 (solo para compilar la interfaz) |
| Repositorio | rama `main`, último commit `f741dd2 Primer commit`, sin cambios locales al empezar |

## 2. Protección de la base actual

- Antes de tocar nada se copió `optimizacion_cortes/backend/data/cortes.db` a un respaldo temporal. Su SHA-256 era `b9aa93d9eb83767bfb5c9e4fea4deac1c171323ba7362e5b93ea718bd8596d5a` y seguía igual al terminar.
- No se ejecutó `seed.py` sobre ninguna base.
- La migración del esquema (columnas nuevas `revision` y `huella` en `corridas`, tabla `meta`, parámetros nuevos) se probó sobre una COPIA de la base: los 30 lotes y la corrida C-0001 se leen, sus planos y su reporte se generan, y confirmarla otra vez devuelve 409. La base real se migrará sola la próxima vez que el equipo arranque la aplicación; la migración solo agrega columnas.
- Las pruebas, la demo y los escenarios usan bases temporales o `data/demo.db`.

Estado actual de la base real (difiere del que describe `REVISION_ESTRICTA_ERS.txt`): 30 lotes con 56 hojas y 25 retazos disponibles, 0 órdenes pendientes, 7 órdenes cortadas y 1 corrida (C-0001, confirmada, aprovechamiento 74.08 %). La auditoría mencionaba 7 lotes, 4 corridas y C-0004; esa base no es la que hay en este equipo, así que esos números no se pudieron recomprobar y no se usan.

## 3. Línea base antes de los cambios

```
$ cd optimizacion_cortes/backend
$ .venv/bin/python -m pytest -q
43 passed in 32.63s
```

## 4. Reproducción de los hallazgos de la auditoría

Script de reproducción ejecutado en bases temporales antes de corregir (mismos datos que la auditoría) y otra vez después. Los resultados "después" también están cubiertos por pruebas automáticas.

| # | Hallazgo | Antes (reproducido) | Después | Prueba de regresión |
|---|---|---|---|---|
| 1 | Plan vacío parece exitoso | orden sin lotes: merma 0 %, aprovechamiento 0 %, adherencia 100 %, confirmar devuelve 200 | estado "sin_solucion", porcentajes `null` (N/A), confirmar 422, ZIP 409 | `test_empty_solution_is_not_reported_as_success` |
| 2 | Confirmar con datos cambiados durante el cálculo | se guardaba y confirmaba (según la auditoría) | 409 "datos cambiaron"; no se guarda; confirmar compara revisión y huella SHA-256 | `test_changes_during_optimization_are_rejected` (5 variantes), `test_stale_plan_and_double_confirmation_are_rejected` |
| 3 | Adherencia sobre subproblemas | caso de 6 órdenes X/Y: reportaba 83.33 %; recalculada con la secuencia final 66.67 % | reporta 66.67 % (igual al recálculo independiente) | `test_adherence_uses_final_global_sequence_audit_case` |
| 4 | Veta aplicada a todo el material | pieza 800 × 300 con lote A con veta y B liso: 0 órdenes cubiertas | 1 cubierta, girada en la hoja lisa | `test_mixed_grain_inventory_rotates_only_on_plain_sheets` |
| 5 | Siempre la hoja más grande | pieza 100 × 100 abría la hoja de 3000 × 2000 (aprovechamiento 0.1667 %, retazos 94.941 %, merma 4.8923 %) | con "ambas" abre la de 500 × 500 (aprovechamiento 4 %) | `test_sheet_policy_avoids_opening_largest_sheet_for_small_piece` |
| 6 | Entradas truncadas o error 500 | cantidad 1.9 se guardaba como 1 (201); semilla "abc" daba 500; ancho "nan" pasaba la validación | 400 o 422 con mensaje; nada se guarda | `test_manual_orders_reject_fractions_and_non_finite`, `test_invalid_parameters_return_400_without_partial_changes`, `test_imports_reject_fractional_and_non_finite_atomically` |
| 7 | Aptitud no literal | | modo "ers" literal disponible; contraste término por término | `FIDELIDAD_MOTOR_ERS.md` §3 |
| 8 | Despiece de referencia | | despiece didáctico derivado; editar ya no recalcula en silencio | `test_editing_order_keeps_pieces_when_rules_change` |
| 9 | Etiquetas incompletas y texto truncado en la tabla | | etiquetas con los 4 campos o "#n" con aviso; tabla agrupada y con renglones, sin recortar texto | `test_png_labels_and_table_never_drop_data` y revisión visual |
| 10 | Validación de retazos y tiempo multimaterial | | retazos validados; plazo global; 4 materiales en 22.6 s | `test_validator_checks_offcut_bounds_and_minimums`, `test_performance_200_pieces_50_sheets_four_materials` |
| 11 | Baseline y KPI | | baseline independiente en cada corrida; KPI 1 sigue pendiente | `test_baseline_relative_reduction_examples` |
| 12 | Paquete de demostración | | caso maestro, verificador, escenarios, manual, guion y plan | `test_caso_maestro.py` |
| 13 | Huecos ≥ mínimo marcados como merma en guillotina (revisión del 30 nov) | 53 de 358 hojas aleatorias con un hueco cortable sin marcar; en la corrida de `seed.py`, H002 dejaba 383 × 251 mm como merma | 0 de 358; H002 y H003 recuperan 383 × 251 y 181 × 424 mm; merma global 5.99 → 5.48 % | `test_final_plan_marks_split_offcut`, `test_guillotine_consolidates_split_offcut`, `test_consolidated_offcuts_valid_and_never_smaller`; detalle en `CORRECCION_RN06_RETAZOS.md` |

El hallazgo 2 no se reprodujo antes de corregir con un experimento propio: se tomó la descripción y las líneas de código citadas por la auditoría (el bloqueo se liberaba antes de guardar y confirmar solo revisaba cantidades), que se comprobaron leyendo `app.py`.

## 5. Resultados después de los cambios

| Comprobación | Comando (desde la raíz) | Resultado |
|---|---|---|
| Pruebas automáticas completas | `cd optimizacion_cortes/backend && python -m pytest -v` | 99 passed in 62.28 s (`mediciones/pytest_completo.txt`); tras la corrección RN-06: 105 passed in 48.57 s (`correccion_rn06/salida_pruebas.txt`) |
| Pruebas tras la revisión del 1 dic (comparación justa y muestra) | `cd optimizacion_cortes/backend && python -m pytest -v` | 129 passed in 68.09 s (`correccion_comparacion/pytest_completo.txt`) |
| Escenarios b) a i) | `python optimizacion_cortes/demo/escenarios/ejecutar_escenarios.py` | 32 de 32 (`mediciones/escenarios.txt`); repetido el 1 dic: 32 de 32 |
| Caso maestro igual al congelado | `python optimizacion_cortes/demo/preparar_demo.py --verificar` | C-0001 y C-0002 IGUAL |
| Verificador independiente | `python optimizacion_cortes/demo/verificar_caso_maestro.py` | 54 comparaciones correctas; 20 mediciones físicas PENDIENTES |
| Políticas de hoja vs. enumeración exacta | `cd optimizacion_cortes/backend && python scripts/comparar_politicas.py` | ambas 10/10, menor_area 8/10, mayor_area 2/10 |
| Rendimiento RNF-01 | `cd optimizacion_cortes/backend && python scripts/medir_rendimiento.py` | 1, 2 y 4 materiales en 25.18, 22.40 y 22.55 s; API 18.97 s |
| Compilación de la interfaz | `cd optimizacion_cortes/frontend && npm install && npm run build` | `dist/app.js 273.0kb`, sin errores; 1 dic: recompilado sin errores |
| Comparación justa AG vs. baseline | `cd optimizacion_cortes/backend && python scripts/medir_comparacion_justa.py` | `correccion_comparacion/medicion.md` (1 dic) |
| Protección de la demo | `preparar_demo.py --db .../cortes.db` y `--db /tmp/x.db` | ambos rechazados con mensaje |
| `seed.py` sin confirmación | `python seed.py` | se niega y no borra nada |

## 6. Revisión visual

- Planos del caso maestro (`doc/evidencia/caso_maestro/*.png`): encabezado, flecha de veta en H001, etiquetas completas, retazo verde 74 × 74, pie con porcentajes y áreas que suman (0.0384 = 0.0244 + 0.0055 + 0.0085 m² en H002).
- Plantilla 1:1 de H002: la hoja de 240 mm ocupa 2 835 px de 3 300 (300 DPI = 11.81 px/mm) y la barra de control mide 1 181 px = 100 mm. Falta imprimirla y medirla con regla.
- Plano denso de prueba con 35 piezas (lamas de 89 × 1100, piezas de 45 × 30, órdenes con número de 30 caracteres y piezas giradas): las etiquetas que caben llevan orden, tipo, medidas y ⟳90°; 18 piezas diminutas llevan "#n" y el aviso rojo; la tabla lateral muestra todas agrupadas.
- Interfaz en Firefox sin pantalla: `doc/evidencia/capturas/planeacion_C-0001.png` (corrida normal) y `planeacion_sin_solucion.png` (estado vacío con N/A).

## 7. Lo que no se pudo comprobar aquí

- Impresión real de planos y plantillas.
- Instalación en Windows: los comandos están escritos para PowerShell, pero el equipo de prueba es Linux.
- Rendimiento en otro hardware.
- Cualquier medición física de la maqueta.
