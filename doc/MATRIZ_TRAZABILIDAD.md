# Matriz de trazabilidad (estado estricto)

Fuente: ERS v1.0 (`doc/proyecto.pdf`). Fecha de revisión: 30 de noviembre de 2026; actualizada el 1 de diciembre de 2026 (RN-06, RF-10, KPI 1 y requisitos escolares; ver `REPORTE_TECNICO.md`). Esta matriz reemplaza a la de `REVISION_ESTRICTA_ERS.txt` después de las correcciones; los cambios se marcan en la columna Brecha.

No se asigna un porcentaje global de cumplimiento: los requisitos pesan distinto. Una pantalla o una prueba que pasa no bastan para declarar cumplimiento.

Estados:

- Cumple con evidencia: hay prueba automática o cálculo independiente en el repositorio.
- Cumple con evidencia limitada: funciona y está probado, pero la prueba no cubre todo lo que pide el requisito (otro hardware, operación real, aprobación humana).
- Parcial: falta una parte del requisito.
- Pendiente de demostrar: no se puede demostrar con software en este repositorio.

Tipo de brecha: D = defecto, L = limitación de la heurística, V = decisión por validar con el cliente, E = evidencia aún no obtenida.

Rutas: `b/` = `optimizacion_cortes/backend/`, `t/` = `optimizacion_cortes/backend/tests/`, `d/` = `optimizacion_cortes/demo/`.

## Reglas de negocio

| ID | Exigencia (resumen) | Estado | Archivo responsable | Prueba / evidencia | Brecha (tipo) | Prioridad | Criterio de aceptación |
|---|---|---|---|---|---|---|---|
| RN-01 | pieza solo en hoja de igual color, textura y espesor | Cumple con evidencia | `b/cortes/optimizer.py` (`material_key`), `b/app.py` (huella) | `test_material_homogeneity_and_grain`, escenario b (OP-203), `test_changes_during_optimization_are_rejected` | Corregido: la carrera de versiones ya no permite confirmar contra stock distinto (D, cerrado) | Alta | ningún plano con material distinto; plan con datos cambiados se rechaza |
| RN-02 | no rotar con veta; rotar en liso | Cumple con evidencia | `b/cortes/packing.py` (`can_rotate`), `b/cortes/validate.py` | `test_mixed_grain_inventory_rotates_only_on_plain_sheets`, `test_grain_blocks_rotation_on_directional_sheet`, escenario c | Corregido: veta por hoja (D, cerrado). Convención "veta a lo largo del ancho" (V) | Alta | 0 piezas giradas en hojas con veta; la pieza del caso mixto se coloca |
| RN-03 | kerf entre piezas y respecto al refilado | Cumple con evidencia | `b/cortes/packing.py` (`edge`), `b/cortes/validate.py` | `test_trim_separation_modes`, `test_validator_detects_overlap_and_kerf_violation`, escenario d, verificador del caso maestro | Modo "adicional" por defecto; elegir entre "adicional" e "incluida" (V) | Alta | separación mínima ≥ kerf y distancia al borde ≥ refilado + kerf |
| RN-04 | priorizar cola, agrupar dentro de ventana | Parcial | `b/cortes/ga.py`, `b/cortes/optimizer.py` (`queue_adherence`) | `test_adherence_uses_final_global_sequence_audit_case`, `test_adherence_excludes_partial_and_missing_orders_and_handles_ties`, `doc/evidencia/mediciones/rendimiento.md` | Corregido el cálculo global (D, cerrado). Con varios materiales y w2 = 0.5 la adherencia puede quedar ≤ 95 % (L); calibrar w2 (V) | Alta | adherencia > 95 % en los datos de calibración que entregue SprintWindow |
| RN-05 | guillotina o anidamiento libre | Cumple con evidencia | `b/cortes/packing.py`, `b/cortes/validate.py` (`is_guillotine`) | 24 variantes de `test_layouts_are_geometrically_valid`, `test_guillotine_checker`, secuencia de cortes en `CASO_MAESTRO_PROTOTIPO.md` §4 | | Media | todo patrón en modo guillotina pasa el verificador |
| RN-06 | retazo ≥ L_min × A_min marcado como recuperable | Cumple con evidencia | `b/cortes/retazos.py` (`classify_offcuts`, común al AG y al baseline), `b/cortes/packing.py`, `b/app.py` (alta al confirmar) | `test_offcuts_respect_minimums`, `test_validator_checks_offcut_bounds_and_minimums`, `test_final_plan_marks_split_offcut`, `test_guillotine_consolidates_split_offcut`, `t/test_retazos_comunes.py` (15 casos), escenario d y g | Corregido: los retazos se validan dentro del área y contra el mínimo (D, cerrado). Corregido el 30 nov: en guillotina, los huecos repartidos en varios rectángulos libres se marcaban como merma (`doc/CORRECCION_RN06_RETAZOS.md`). Corregido el 1 dic: el baseline usaba otra regla y dejaba como merma huecos cortables (caso conocido: 119 691 mm²); ahora ambos planes usan la misma clasificación (`REPORTE_TECNICO.md` §5) (D, cerrado). El retazo registrado se redondea hacia abajo a 0.1 mm | Media | ningún retazo fuera del área o bajo el mínimo; el retazo se reutiliza en otra corrida |

## Requerimientos funcionales

| ID | Exigencia | Estado | Archivo | Prueba / evidencia | Brecha (tipo) | Prioridad | Criterio |
|---|---|---|---|---|---|---|---|
| RF-01 | alta y edición de lotes con código, medidas, color, textura, veta, cantidad, costo | Cumple con evidencia | `b/app.py`, `b/cortes/importer.py`, `frontend/src/Inventario.jsx` | `test_lot_crud_and_validation`, `test_lots_reject_invalid_numbers` | Corregido: NaN, infinito, booleanos y fracciones en cantidad se rechazan (D, cerrado) | Alta | 400 con mensaje y sin cambios ante cualquier dato inválido |
| RF-02 | carga masiva .csv/.xlsx validando antes | Cumple con evidencia | `b/cortes/importer.py` | `test_bulk_import_validates_before_loading`, `test_imports_reject_fractional_and_non_finite_atomically`, escenario b | | Alta | un error en cualquier fila impide cargar todo el archivo |
| RF-03 | alta de retazos y consumo prioritario | Cumple con evidencia | `b/cortes/packing.py` (`order_stock`), `b/app.py` | `test_offcuts_consumed_before_new_sheets`, `test_offcut_from_first_run_is_reused_in_second_run`, caso maestro C-0002 | Demostrada la segunda corrida (E, cerrado) | Media | un retazo que aloja la pieza se abre antes que una hoja nueva |
| RF-04 | captura de órdenes con prioridad y despiece | Cumple con evidencia | `b/app.py` (`_build_order`), `frontend/src/Ordenes.jsx` | `test_manual_orders_reject_fractions_and_non_finite` (6 casos), `test_queue_order_and_reorder` | Corregido: cantidades manuales ya no se truncan (D, cerrado) | Alta | 1.9 piezas devuelve error, no 1 pieza |
| RF-05 | reordenar con flechas o arrastre y recalcular impacto | Cumple con evidencia limitada | `frontend/src/Ordenes.jsx`, `frontend/src/Planeacion.jsx` | `test_queue_order_and_reorder`, escenario e, captura | Falta prueba manual de arrastre registrada por el equipo (E) | Media | al reordenar, la corrida anterior queda obsoleta y la nueva muestra métricas coherentes |
| RF-06 | despiece con holguras | Parcial | `b/cortes/despiece.py`, `frontend/src/Configuracion.jsx` | `test_despiece_and_formula_safety`, `test_editing_order_keeps_pieces_when_rules_change`, despiece didáctico en el caso maestro | Fórmulas industriales no validadas (V, E). Corregido el recálculo silencioso al editar (D, cerrado) | Media | Ingeniería captura y firma las fórmulas reales |
| RF-07 | particionar por (color, textura) | Cumple con evidencia | `b/cortes/optimizer.py` | `test_material_homogeneity_and_grain` | Se agrupa también por espesor porque RN-01 lo exige (V) | Media | un subproblema por material |
| RF-08 | AG que minimice desperdicio respetando RN-01 a RN-05 | Cumple con evidencia limitada | `b/cortes/ga.py`, `b/cortes/optimizer.py` | escenario h, `comparar_politicas.md` (10/10 con "ambas"), `test_sheet_policy_avoids_opening_largest_sheet_for_small_piece` | Aptitud no literal por defecto (V). Sin garantía de óptimo global (L) | Alta | planos válidos; en casos pequeños igual a la referencia exacta |
| RF-09 | parámetros sin tocar código, PIN | Cumple con evidencia | `b/app.py` (`guardar_parametros`), `frontend/src/Configuracion.jsx` | `test_params_require_admin_and_validate`, `test_invalid_parameters_return_400_without_partial_changes` (10 casos) | Corregido: semilla inválida daba error 500 (D, cerrado) | Alta | todo valor inválido devuelve 400 sin cambios parciales |
| RF-10 | métricas proyectadas: hojas, aprovechamiento, merma, cubiertas y pendientes | Cumple con evidencia | `b/cortes/optimizer.py`, `frontend/src/Planeacion.jsx` | `test_empty_solution_is_not_reported_as_success`, `test_area_identity_per_sheet_and_global`, `test_same_layout_gives_same_areas_regardless_of_method`, `test_partial_comparison_requires_the_same_pieces`, captura sin solución | Corregido: N/A sin denominador y adherencia global (D, cerrado). Corregido el 1 dic: la comparación con el baseline exageraba la reducción de merma (criterios de retazo distintos) y aceptaba planes parciales con piezas distintas; ahora criterio común e identidad de piezas (D, cerrado) | Alta | sin hojas: estado "sin solución" y N/A; con hojas: las áreas cuadran |
| RF-11 | PNG por hoja, individual o ZIP | Cumple con evidencia | `b/cortes/render.py`, `b/app.py` | `test_full_flow_optimize_render_confirm`, escenario i | Corregido: no se exporta ZIP de un plan vacío (D, cerrado) | Media | ZIP con un PNG por hoja; 409 si no hay hojas |
| RF-12 | elementos obligatorios del plano | Cumple con evidencia limitada | `b/cortes/render.py` | `test_png_labels_and_table_never_drop_data`, revisión visual de `doc/evidencia/caso_maestro/*.png` y de un plano de 35 piezas | Piezas diminutas llevan "#n" y nota que remite a la tabla: alternativa a la etiqueta literal (V). Falta prueba de impresión (E) | Media | aprobación de operarios (KPI 4) |

## Requerimientos no funcionales

| ID | Exigencia | Estado | Archivo | Prueba / evidencia | Brecha (tipo) | Prioridad | Criterio |
|---|---|---|---|---|---|---|---|
| RNF-01 | ≤ 30 s con 200 piezas y 50 hojas | Cumple con evidencia limitada | `b/cortes/optimizer.py` (plazo global), `b/cortes/ga.py` | `test_performance_200_pieces_50_sheets`, `test_performance_200_pieces_50_sheets_four_materials`, `doc/evidencia/mediciones/rendimiento.md` | Medido en un solo equipo (i5-13420H); no garantiza otro hardware (E) | Alta | ≤ 30 s en el equipo de la planta |
| RNF-02 | ≥ 1920 × 1080, 150–300 DPI, legible | Cumple con evidencia limitada | `b/cortes/render.py` | escenario i, PNG de evidencia | Falta prueba de impresión y de legibilidad con operarios (E) | Media | impresión legible a distancia de brazo |
| RNF-03 | máximo 3 clics para cargar, optimizar y descargar | Cumple con evidencia limitada | `frontend/src/Planeacion.jsx`, `frontend/src/ui.jsx` | protocolo en `PRUEBAS_DEMOSTRACION.md` j | 3 clics en la app más 1 o 2 en el diálogo de archivos del sistema; falta prueba con usuario externo (E) | Media | registro de interacciones reales |
| RNF-04 | suma de áreas ≤ área útil; sin solapes, con pruebas unitarias | Cumple con evidencia | `b/cortes/validate.py` | 24 variantes geométricas, `check_solution`, identidad de áreas, verificador independiente | Corregido: invariantes de retazos y conteos (D, cerrado) | Alta | toda corrida pasa el validador antes de guardarse |
| RNF-05 | arquitectura desacoplada (recomendación) | Cumple con evidencia | `frontend/`, `b/` | | DEAP/PyGAD y Shapely/rectpack no se usan; la ERS las recomienda, no las exige | Baja | |

## KPI y piloto (sección 6)

| KPI | Exigencia | Estado | Evidencia disponible | Brecha (tipo) | Criterio |
|---|---|---|---|---|---|
| 1 | reducción de merma de 12 a 18 % frente al histórico manual | Pendiente de demostrar | comparación didáctica contra baseline en cada corrida, con criterio común de retazos desde el 1 dic (antes exageraba la reducción: `evidencia/correccion_comparacion/medicion.md`) | falta el promedio histórico real (E). La demostración escolar no sustituye el piloto ni demuestra el KPI | medir en el piloto con las mismas entradas |
| 2 | 0 % de errores de color, veta o medida imputables al plano | Pendiente de demostrar en operación | validador geométrico, RN-01/02, verificador independiente | las pruebas no sustituyen el registro de errores en planta (E) | bitácora del piloto sin errores |
| 3 | adherencia > 95 % | Parcial | 100 % en caso maestro y casos de 1 y 2 materiales; 90 % en 4 materiales con w2 = 0.5 | calibrar w2 con datos reales (V, L) | > 95 % en el piloto |
| 4 | aprobación explícita de supervisores y operarios | Pendiente | planos de evidencia | requiere personas de SprintWindow (E) | acta firmada |
| Piloto | 2 semanas en paralelo con el método actual | Pendiente | protocolo y caso didáctico | no se puede hacer en la clase (E) | informe del piloto |

## Requisitos escolares adicionales (no vienen en la ERS)

| Requisito | Estado | Evidencia |
|---|---|---|
| Caso maestro reproducible | Cumple con evidencia | `d/caso_maestro/`, `doc/evidencia/caso_maestro/`, `test_caso_maestro.py` |
| Cálculo independiente | Cumple con evidencia | `d/verificar_caso_maestro.py`, `b/scripts/referencia_exacta.py` |
| Maqueta construida y medida | Pendiente | `mediciones_fisicas.csv` vacío a propósito |
| Manual, guion y plan de cinco integrantes | Cumple | `MANUAL_USUARIO.md`, `GUION_DEMOSTRACION.md`, `PLAN_CINCO_INTEGRANTES.md` (actualizados el 1 dic para la muestra del cuaderno) |
| Carga de la muestra del cuaderno sin optimizar, en base separada | Cumple con evidencia | `b/cortes/muestra.py`, `b/app.py` (`--demo`, `POST /api/demo/muestra-cuaderno`), `t/test_muestra_cuaderno.py` (9 casos: sin corridas, sin llamar al optimizador, sin duplicar, base real intacta) |
| Modelo del cuaderno y cálculo a mano | Cumple con evidencia (cálculo); dibujo físico pendiente | `MODELO_CUADERNO.md`, `figuras/modelo_cuaderno.png`, `test_manual_layout_reference_values` |
| Resultado del programa con la muestra | Pendiente | se obtiene en vivo al pulsar Optimizar; anotar en `REPORTE_TECNICO.md` §7.3 |
| Fotografías y mediciones del dibujo | Pendiente | tabla en `MODELO_CUADERNO.md` §5 sin llenar |
| Guía de estudio y reporte técnico | Cumple | `GUIA_ESTUDIO_Y_EXPOSICION.md`, `REPORTE_TECNICO.md` |
