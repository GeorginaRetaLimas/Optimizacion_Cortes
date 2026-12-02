# Checklist de cumplimiento

Revisión punto por punto de `PROMPT_AGENTE_MEJORAS_Y_DEMOSTRACION.txt` y `REVISION_ESTRICTA_ERS.txt` (raíz del repositorio), al 30 de noviembre de 2026.

Marcas: [x] hecho y comprobado · [~] hecho en parte o con evidencia limitada · [ ] pendiente (con motivo y responsable).

## A. PROMPT_AGENTE_MEJORAS_Y_DEMOSTRACION.txt

### Fuentes y alcance

- [x] Leer ERS completa (PDF), READMEs, código, pruebas, DECISIONES.md y la revisión estricta.
- [x] Tratar DECISIONES.md como interpretación, no aprobación (aviso al inicio de DECISIONES.md y en FIDELIDAD_MOTOR_ERS.md).
- [x] No atribuir al PDF las medidas o materiales de la maqueta (CASO_MAESTRO_PROTOTIPO.md, primer párrafo).
- [x] Respetar cambios ajenos: los dos .txt se dejaron donde estaban; no se hizo commit ni push (el usuario lo hará).
- [x] Conservar la base actual: SHA-256 idéntico antes y después; migración probada solo en una copia.
- [x] Base de demostración separada: `data/demo.db` con `preparar_demo.py`, que rechaza `cortes.db`.
- [x] No ejecutar `seed.py`; además ahora exige `--confirmar-borrado`.

### Paso 1. Línea base y trazabilidad

- [x] Ejecutar pruebas y registrar comandos, entorno y resultados (LINEA_BASE_Y_EVIDENCIAS.md §1, §3, §5).
- [x] Reproducir los hallazgos y actualizar el diagnóstico (§4; la base real difiere de la descrita en la auditoría, §2).
- [x] Matriz con exigencia, estado, archivo, prueba, brecha, prioridad y criterio para cada RN, RF, RNF y KPI (MATRIZ_TRAZABILIDAD.md).
- [x] Distinguir defectos, limitaciones, decisiones por validar y evidencia pendiente (tipos D, L, V, E).
- [x] No declarar cumplimiento por pantalla o pruebas (estados "evidencia limitada" y "pendiente").

### Paso 2. Integridad y resultados engañosos

- [x] Cero hojas: estado "sin solución", N/A en porcentajes, sin confirmar ni exportar.
- [x] Detectar cambios durante la optimización y entre simulación y confirmación con revisión + huella SHA-256 y transacción `BEGIN IMMEDIATE`; rechazar planes obsoletos y doble confirmación.
- [x] Adherencia sobre la secuencia global final con varios materiales, prioridades, empates, parciales y faltantes; denominador explicado; cobertura separada.
- [x] Rechazar fracciones, NaN, infinitos y parámetros inválidos en semilla, despiece manual, fórmulas, formularios, API y archivos, con errores claros y sin cambios parciales; pruebas de regresión (`test_integridad.py`).

### Paso 3. Fidelidad del motor

- [x] Revisar material, veta por hoja, kerf, refilado, ventana, guillotina/libre, retazos y reutilización (FIDELIDAD_MOTOR_ERS.md §1).
- [x] Caso de hojas con distinta direccionalidad en el mismo material: veta por hoja (§1.1).
- [x] Aclarar la separación en el límite del refilado (§1.2) y validar piezas Y retazos dentro del área útil.
- [x] Evaluar "abrir siempre la hoja más grande" contra referencia independiente con ejemplos pequeños (§2; 10 casos, enumeración exacta).
- [x] Conservar el AG exigido: genes pieza/rotación, torneo 3, elitismo 5 %, OX/PMX, mutaciones, tres paradas (§5).
- [x] No prometer óptimo global.
- [x] Contrastar la aptitud término a término; documentar normalizaciones, w4, penalización, unidades y pesos; aclarar que w4 = 0 no basta (§3).
- [x] Compatibilidad con la ERS: modo "ers" literal; la desviación por defecto queda identificada para validación.
- [x] Despiece didáctico derivado y verificado (CASO_MAESTRO_PROTOTIPO.md §2); fórmulas reales como tarea de Ingeniería.

### Paso 4. Números verificables

- [x] Por hoja y global: dimensiones, A_material, A_piezas, A_retazos, A_merma, porcentajes, piezas y órdenes cubiertas y pendientes, con unidades y valores sin redondear (pantalla "Cuentas verificables" y `reporte.csv`).
- [x] Identidad A_material = A_piezas + A_retazos + A_merma y los tres porcentajes (prueba `test_area_identity_per_sheet_and_global`).
- [x] Sin duplicar kerf ni refilado; sin sumar rectángulos traslapados (merma por diferencia; validador de solapes).
- [x] Explicar área bruta frente a útil y merma frente a sobrante recuperable (MANUAL_USUARIO.md §7, CASO_MAESTRO §3.4).
- [x] Comparación con baseline independiente con las mismas entradas y reglas, identificado como didáctico.
- [x] Reducción relativa con N/A para base cero, distinta de los puntos porcentuales.
- [x] No ajustar datos para fabricar la meta de 12–18 % ni presentar el ensayo como piloto.

### Paso 5. Caso maestro para el prototipo

- [x] Caso pequeño calculable a mano con medidas en mm, cantidades, materiales, orientación, kerf, refilado, mínimos y prioridades.
- [x] Kerf no forzado a cero; se explica cómo se simula (tira de 2 mm).
- [x] Medidas reales de la maqueta (1:1); explicación de cómo escalar todo si se usara 1:n.
- [x] Aclarar que un PNG de 300 DPI ajustado a carta no es 1:1; se agregó la plantilla 1:1 con barra de control.
- [x] Cálculo independiente y cota que prueba el mínimo de material.
- [x] Parámetros y semilla fijos; corrida, entradas y planos congelados en `doc/evidencia/caso_maestro/`.
- [x] No depender de una sola semilla (mismo plano con semillas 1, 2, 3, 7, 99).
- [x] Plano congelado con IDs, coordenadas, rotaciones y secuencia; secuencia de cortes para la maqueta.
- [x] Tabla elemento / mano / web / medido / diferencia / tolerancia / resultado (54 filas, generada por el verificador).
- [x] Tolerancias numéricas, físicas y de redondeo por separado, justificadas.
- [x] Espacios para medidas y fotos, sin afirmar que se construyó (`mediciones_fisicas.csv` vacío, lista de fotos).
- [x] Persiana ensamblada registrada como tarea adicional por validar.
- [ ] Construir, medir y fotografiar la maqueta. Motivo: requiere trabajo físico. Responsable: Integrante 5 (PLAN, bloque 4 y 5).

### Paso 6. Pruebas repetibles

- [x] a) Caso maestro: mano = web (verificador); medición física pendiente.
- [x] b) Falta de stock, pieza que no cabe, material incorrecto, entrada inválida.
- [x] c) Veta impide el giro; hoja lisa permite el giro.
- [x] d) Kerf, refilado, solapes, límites, retazos mínimos.
- [x] e) Cambio de cola con nuevo plan y métricas coherentes.
- [x] f) Cambio durante el cálculo, plan obsoleto, doble confirmación.
- [x] g) Confirmación, pendientes parciales, alta y reutilización de retazos en una segunda corrida.
- [x] h) OX/PMX, elitismo, paradas; ≤ 30 s con 200 piezas y 50 hojas en 1, 2 y 4 materiales, con hardware y alcance registrados.
- [~] i) PNG/ZIP: resolución, DPI, elementos de RF-12, etiquetas largas, piezas estrechas, muchas piezas, veta, rotaciones, sin perder datos. Falta la prueba de impresión (Integrante 4).
- [~] j) RNF-03: protocolo y conteo de interacciones escritos; falta realizarlo con una persona externa (Integrante 4).
- [x] Esperados no producidos solo por el mismo algoritmo (cálculo a mano, verificador independiente, enumeración exacta, baseline aparte).

### Paso 7. Manual

- [x] Problema, qué existe y qué falta, glosario y mapa de archivos.
- [x] Instalación y arranque desde la raíz, dependencias, URL y cómo detener; comandos verificados en Linux (instalación limpia con `pip` probada).
- [~] Alternativa para Windows escrita; no se pudo verificar en Windows (no hay equipo Windows en este entorno).
- [x] Corregir la referencia a `requirements-dev.txt` inexistente.
- [x] Aclarar que `frontend/dist` se recompila tras modificar React; `.gitignore` ya no lo excluye.
- [x] Separar uso normal y desarrollo.
- [x] Paso a paso con nombres reales de botones: Inventario, órdenes y despiece, parámetros, Optimizar, interpretar, planos, confirmar, historial.
- [x] Datos exactos de la demo, cálculos desarrollados, resultados esperados, capturas verificadas, errores y recuperación.
- [x] Preparar y reiniciar solo la base de demo sin duplicar pedidos ni borrar la real; salida de respaldo.
- [x] Explicación sencilla del AG y diferencias frente a la ERS.
- [x] Qué afirmar con evidencia y qué queda pendiente.

### Paso 8. Plan para cinco integrantes

- [x] Integrante 1 a 5 sin nombres, responsables y revisores por rol.
- [x] Tarea, responsable, revisor, dependencia, duración, entregable, criterio de listo y estado.
- [x] Secuencia corregir → congelar → revisar cuentas → maqueta → medir → ensayo → presentación.
- [x] Bloque de exposición por integrante, duraciones y preguntas probables.
- [x] Tareas físicas pendientes con materiales, dimensiones, costos por cotizar y criterio de aceptación.

### Paso 9. Entrega

- [x] Cambios probados (105 pruebas tras la corrección RN-06 del 30 nov, 32 escenarios), matriz, caso maestro, cálculos independientes, manual, guion y plan.
- [x] Documentación en `doc/` con nombres claros y enlazada desde el README.
- [x] Markdown editable. No se generó PDF (opcional en el pedido).
- [x] Comandos y resultados registrados (`doc/evidencia/mediciones/`).
- [x] Separar lo demostrado de fórmulas industriales, maqueta, aprobación humana y piloto (MANUAL §13, MATRIZ).
- [ ] Commit y push. Motivo: el usuario pidió hacerlo él mismo.

## B. REVISION_ESTRICTA_ERS.txt

### Hallazgos

- [x] 1. Resultados vacíos: estado sin solución, N/A, aviso visible, sin confirmar ni exportar; cobertura separada de adherencia.
- [x] 2. Confirmación con datos cambiados: revisión + huella de inventario, cola, piezas y parámetros; transacción; sin bloqueo largo de interfaz.
- [x] 3. Adherencia global: recalculada sobre la secuencia final; caso reproducido da 66.67 %; pruebas con varios materiales, empates, faltantes y parciales; umbral estrictamente mayor a 95 %.
- [x] 4. Veta: elegibilidad por hoja; nunca se gira sobre veta.
- [x] 5. Hoja más grande: política "ambas" y comparación contra enumeración exacta y baseline; se aclara que es calidad de la heurística.
- [x] 6. Entradas inválidas: enteros exactos y finitos en formularios, API, CSV/XLSX y fórmulas; límites de kerf y refilado validados.
- [x] 7. Aptitud: términos, unidades, pesos y justificación documentados; modo literal; protecciones conservadas y evaluadas.
- [~] 8. Despiece: didáctico derivado y etiquetado; sin cambios silenciosos al editar. Pendiente validar fórmulas reales con Ingeniería.
- [~] 9. Planos: etiquetas completas o alternativa documentada; tabla sin cortar texto; escala explícita y plantilla 1:1. Pendiente prueba de impresión y aprobación de operarios.
- [x] 10. Validación de retazos y conteos; interpretación del refilado resuelta con dos modos y documentada; tiempo con varios materiales medido.
- [~] 11. Baseline y KPIs: protocolo, baseline independiente, áreas por hoja y globales, ejemplo 10 % → 8.5 %. Pendiente el histórico real, el piloto y la aprobación.
- [~] 12. Paquete de demostración: caso congelado, cálculos, tolerancias, manual, guion, reinicio seguro y plan; README corregido. Pendientes fotos y contraste físico.

### Matriz de trazabilidad

- [x] Rehecha con estados estrictos y sin porcentaje global (MATRIZ_TRAZABILIDAD.md). Cambios respecto a la revisión: RN-01, RN-02, RN-03, RN-06, RF-01, RF-03, RF-04, RF-09, RF-10, RF-11 y RNF-04 pasan a cumplir con evidencia; RN-04, RF-06 y KPI 3 siguen parciales; KPI 1, 2, 4 y el piloto siguen pendientes.

### Orden sugerido de trabajo

- [x] 1. Guardar base actual y levantar matriz y casos de regresión.
- [x] 2. Corregir integridad, estados vacíos, métrica global y validación.
- [x] 3. Revisar restricciones, objetivos, elección de stock y legibilidad.
- [x] 4. Caso pequeño verificable de forma independiente y demo reproducible.
- [~] 5. Documentar y preparar maqueta, ensayo y plan de cinco roles (documentado; la construcción y el ensayo los hace el equipo).
- [x] 6. Separar limitaciones industriales y tareas físicas pendientes de lo demostrado.

## C. Revisión del 1 de diciembre de 2026 (corrección de la comparación y muestra del cuaderno)

- [x] Clasificación de retazos común al AG y al baseline, sin mover piezas (`backend/cortes/retazos.py`); métodos de acomodo independientes.
- [x] Regresión: un mismo acomodo da las mismas áreas y porcentajes con cualquier método; caso conocido 119 691 mm² recuperado (`tests/test_retazos_comunes.py`).
- [x] Comparaciones parciales exigen las mismas piezas, no sólo el mismo número.
- [x] Botón **Cargar muestra del cuaderno** en base separada; no optimiza, no confirma, no descuenta, no duplica; mensaje "Muestra cargada. Pulsa Optimizar" (`tests/test_muestra_cuaderno.py`).
- [x] Modelo del cuaderno con cuentas y figura (`MODELO_CUADERNO.md`, `figuras/modelo_cuaderno.png`).
- [x] Guía de estudio y exposición con guion de cinco integrantes (`GUIA_ESTUDIO_Y_EXPOSICION.md`).
- [x] Reporte técnico central (`REPORTE_TECNICO.md`); manual, matriz, guion y plan actualizados; `frontend/dist` recompilado.
- [ ] Optimizar la muestra en vivo y anotar resultados (lo hace el equipo en la exposición).
- [ ] Dibujo físico, fotografías con regla y mediciones (equipo).
- [ ] Piloto industrial, histórico de merma y aprobación de operarios (SprintWindow).

