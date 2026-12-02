# Plan de acción para cinco integrantes

Los nombres se sustituyen por Integrante 1 a 5. Cada tarea tiene un responsable y un revisor distinto. Las duraciones son estimaciones en horas de trabajo y se ajustan en la primera reunión.

Roles:

| Integrante | Rol principal | Revisa a |
|---|---|---|
| 1 | Requisitos, coordinación, matriz de trazabilidad y control de evidencias | 4 |
| 2 | Motor, geometría y cálculos independientes | 3 |
| 3 | API, integridad de datos y automatización de pruebas | 2 |
| 4 | Interfaz, métricas, planos y manual de uso | 5 |
| 5 | Maqueta, mediciones, fotografías y logística de la exposición | 1 |

Secuencia obligatoria: corregir → congelar caso → revisar cuentas → preparar y construir maqueta → medir y contrastar → ensayo → presentación.

Estados: Hecho (con evidencia en el repositorio), Pendiente, En curso.

## 1. Corregir

| # | Tarea | Resp. | Revisor | Depende de | Duración | Entregable | Criterio de listo | Estado |
|---|---|---|---|---|---|---|---|---|
| 1.1 | Leer ERS completa, `REVISION_ESTRICTA_ERS.txt` y la matriz | todos | 1 | | 2 h | firma en el acta de la reunión | cada integrante explica en 2 minutos el objetivo, una cuenta del caso maestro y una limitación | Pendiente |
| 1.2 | Revisar los cambios de integridad (plan vacío, huella, doble confirmación, validación de números) | 3 | 2 | | 2 h | comentarios en el PR o lista de dudas | `python -m pytest` pasa en su equipo; escenarios b y f pasan | Pendiente |
| 1.3 | Revisar cambios del motor (veta por hoja, refilado, política "ambas", adherencia global) | 2 | 3 | | 3 h | lista de dudas resueltas | puede rehacer a mano el caso del hallazgo 5 y el de adherencia 66.67 % | Pendiente |
| 1.4 | Revisar interfaz y planos con datos reales | 4 | 5 | | 2 h | lista de defectos visuales | los estados "sin solución", "parcial" y normal se ven bien en su navegador | Pendiente |
| 1.5 | Subir los cambios al repositorio, incluido `frontend/dist` | 1 | 3 | 1.2–1.4 | 1 h | commit | un clon limpio arranca con solo Python | Pendiente (el agente no hizo commit por indicación del usuario) |

## 2. Congelar el caso

| # | Tarea | Resp. | Revisor | Depende de | Duración | Entregable | Criterio de listo | Estado |
|---|---|---|---|---|---|---|---|---|
| 2.1 | Caso maestro con datos, parámetros y semilla | 2 | 1 | | | `optimizacion_cortes/demo/caso_maestro/` | `preparar_demo.py --verificar` dice IGUAL | Hecho |
| 2.2 | Corrida congelada, planos y plantillas 1:1 | 2 | 4 | 2.1 | | `doc/evidencia/caso_maestro/` | PNG y JSON de C-0001 y C-0002 | Hecho |
| 2.3 | Repetir `--verificar` en el equipo de cada integrante (Windows y Linux si los hay) | 3 | 2 | 1.5 | 30 min c/u | captura de la salida | los 5 equipos dan IGUAL | Pendiente |

## 3. Revisar cuentas

| # | Tarea | Resp. | Revisor | Depende de | Duración | Entregable | Criterio de listo | Estado |
|---|---|---|---|---|---|---|---|---|
| 3.1 | Cálculo a mano del caso maestro | 2 | 1 | 2.1 | | `CASO_MAESTRO_PROTOTIPO.md` sección 3 | | Hecho |
| 3.2 | Rehacer a mano las cuentas en papel, sin mirar el documento | 1 y 5 | 2 | 3.1 | 1 h | hoja escaneada | coinciden con la sección 3 | Pendiente |
| 3.3 | Verificador independiente | 2 | 3 | 3.1 | | `verificar_caso_maestro.py` | 54 comparaciones OK | Hecho |
| 3.4 | Explicar en una lámina la diferencia entre puntos porcentuales y reducción relativa con el ejemplo 10 % → 8.5 % | 4 | 1 | | 1 h | lámina | 1.5 pp y 15 % | Pendiente |

## 4. Preparar y construir la maqueta (tareas físicas, solo el equipo puede hacerlas)

| # | Tarea | Resp. | Revisor | Depende de | Duración | Entregable | Criterio de listo | Estado |
|---|---|---|---|---|---|---|---|---|
| 4.1 | Cotizar y comprar materiales (lista en `CASO_MAESTRO_PROTOTIPO.md` §7) | 5 | 1 | | 2 h | tabla con costos reales | costos anotados con tienda y fecha | Pendiente |
| 4.2 | Imprimir plantillas 1:1 al 100 % y medir la barra de control | 5 | 4 | 2.2 | 30 min | foto `02_plantilla_1a1_barra_100mm.jpg` | barra = 100 ± 1 mm | Pendiente |
| 4.3 | Cortar hojas de 240 × 160 (2 blancas, 1 madera con flecha de veta) y rotular códigos | 5 | 2 | 4.1 | 1 h | foto `01_…` | medidas ± 1 mm | Pendiente |
| 4.4 | Cortar H001 y H002 siguiendo la secuencia de `CASO_MAESTRO_PROTOTIPO.md` §4 | 5 | 2 | 4.2, 4.3 | 2 h | fotos `03_…`, `04_…` | piezas rotuladas con corrida, hoja, número y orden | Pendiente |
| 4.5 | Guardar el retazo 74 × 74 y cortar C-0002 sobre él | 5 | 3 | 4.4 | 30 min | fotos `05_…`, `06_…` | pieza 50 × 40 ± 1 mm | Pendiente |

## 5. Medir y contrastar

| # | Tarea | Resp. | Revisor | Depende de | Duración | Entregable | Criterio de listo | Estado |
|---|---|---|---|---|---|---|---|---|
| 5.1 | Medir las 20 longitudes y llenar `mediciones_fisicas.csv` | 5 | 1 | 4.4, 4.5 | 1 h | CSV lleno con quién midió y quién revisó | las dos personas firman | Pendiente |
| 5.2 | Correr `verificar_caso_maestro.py` con las mediciones | 2 | 5 | 5.1 | 15 min | salida guardada en `doc/evidencia/mediciones/` | todas "físico OK" o causa anotada | Pendiente |
| 5.3 | Protocolo de usabilidad RNF-03 con una persona externa | 4 | 1 | 1.5 | 1 h | tabla de `PRUEBAS_DEMOSTRACION.md` j llena | interacciones y tiempo registrados | Pendiente |
| 5.4 | Imprimir un plano normal y revisar legibilidad | 4 | 5 | 2.2 | 30 min | foto y notas | se leen todas las etiquetas a distancia de brazo | Pendiente |
| 5.5 | Actualizar matriz con la evidencia física | 1 | 3 | 5.2–5.4 | 1 h | `MATRIZ_TRAZABILIDAD.md` | sin afirmaciones sin evidencia | Pendiente |

## 6. Ensayo

| # | Tarea | Resp. | Revisor | Depende de | Duración | Entregable | Criterio de listo | Estado |
|---|---|---|---|---|---|---|---|---|
| 6.1 | Ensayo completo con el guion, cronometrado | todos | 1 | 5.x | 1.5 h | tiempos por bloque | total ≤ 20 min, cada bloque en su tiempo | Pendiente |
| 6.2 | Simulacro de falla: apagar Wi-Fi o cerrar el navegador y seguir con la salida de respaldo | 5 | 4 | 6.1 | 20 min | | se continúa en menos de 1 min | Pendiente |
| 6.3 | Ronda de preguntas cruzadas (cada uno responde 2 preguntas de la lista) | todos | 1 | 6.1 | 30 min | | respuestas sin leer | Pendiente |

## 7. Presentación

| # | Tarea | Resp. | Revisor | Depende de | Duración | Entregable | Criterio de listo | Estado |
|---|---|---|---|---|---|---|---|---|
| 7.1 | Llegar 20 min antes, correr `preparar_demo.py` y abrir la página | 5 | 3 | 6.x | 20 min | | pantalla de Planeación con 3 órdenes | Pendiente |
| 7.2 | Exposición según `GUION_DEMOSTRACION.md` | todos | 1 | 7.1 | 20 min | | | Pendiente |

## 8. Muestra del cuaderno (agregado el 1 de diciembre de 2026)

| # | Tarea | Resp. | Revisor | Depende de | Duración | Entregable | Criterio de listo | Estado |
|---|---|---|---|---|---|---|---|---|
| 8.1 | Corrección de la comparación AG vs. baseline (criterio común de retazos, mismas piezas) | agente | 2 | | | `backend/cortes/retazos.py`, `tests/test_retazos_comunes.py`, `REPORTE_TECNICO.md` §5 | pruebas pasan; medición en `evidencia/correccion_comparacion/` | Hecho (falta revisión del integrante 2) |
| 8.2 | Botón **Cargar muestra del cuaderno** en base separada | agente | 3 | | | `backend/cortes/muestra.py`, `app.py --demo`, `Planeacion.jsx`, `tests/test_muestra_cuaderno.py` | carga sin optimizar; no duplica; base real intacta | Hecho (falta revisión del integrante 3) |
| 8.3 | Revisar que `python app.py --demo` y el botón funcionan en el equipo de cada integrante | 3 | 4 | 1.5 | 15 min c/u | captura de "Muestra cargada. Pulsa Optimizar" | los 5 equipos lo logran | Pendiente |
| 8.4 | Dibujar el modelo del cuaderno según `MODELO_CUADERNO.md` | 2 | 5 | | 1 h | dibujo en cuaderno | medidas dentro de ± 1 mm | Pendiente |
| 8.5 | Fotografiar el dibujo con la regla visible y llenar la tabla de mediciones | 5 | 1 | 8.4 | 30 min | fotos y tabla §5 llena | dos personas firman la tabla | Pendiente |
| 8.6 | Estudiar `GUIA_ESTUDIO_Y_EXPOSICION.md`; cada quien responde 3 preguntas de la §9 sin leer | todos | 1 | | 1 h | | respuestas correctas | Pendiente |
| 8.7 | Ensayo cronometrado del guion nuevo (empieza con **Cargar muestra del cuaderno**; **Optimizar** se pulsa a mano) | todos | 1 | 8.3–8.6 | 1 h | tiempos por bloque | total ≤ 20 min | Pendiente |
| 8.8 | Después de la exposición: anotar los resultados reales en `REPORTE_TECNICO.md` §7.3 | 4 | 1 | exposición | 15 min | tabla llena | valores copiados de la pantalla | Pendiente |

## Bloques de exposición (guion vigente, muestra del cuaderno)

| Bloque | Integrante | Duración | Contenido |
|---|---|---|---|
| 1. Problema y requisitos | 1 | 3 min | SprintWindow, entradas, RN-01 a RN-06, salidas; qué se demuestra hoy y qué no |
| 2. Dibujo y cálculos | 2 | 4 min | dibujo del cuaderno con regla; 384 = 244 + 54.76 + 85.24 cm²; conversión cm/mm; no contar dos veces kerf ni refilado |
| 3. Algoritmos | 3 | 4 min | AG (cromosoma, aptitud, torneo, elitismo, cruces, mutaciones, parada) y baseline por franjas |
| 4. Demostración de la página | 4 | 5 min | **Cargar muestra del cuaderno** → revisar datos → **Optimizar** a mano → cuentas exactas → plano |
| 5. Comparación, conclusiones y limitaciones | 5 | 4 min | AG vs. baseline con criterio común; pueden empatar; pendientes (histórico, piloto de dos semanas, operarios) |

Los bloques del caso maestro (versión del 30 de noviembre) quedan en el historial de git y en el anexo de `GUION_DEMOSTRACION.md`.

## Preguntas probables del profesor

Para la muestra del cuaderno, usar la lista de [`GUIA_ESTUDIO_Y_EXPOSICION.md`](GUIA_ESTUDIO_Y_EXPOSICION.md) §9. Las siguientes son del caso maestro de la maqueta. Todos deben poder responderlas:

1. ¿Por qué el aprovechamiento es 63 % y no más? (Las piezas no llenan las hojas; con una hoja por material no se puede usar menos material: es el mínimo para este inventario. El resto es merma por refilado, kerf y sobrantes chicos, más un retazo de 74 × 74.)
2. ¿El algoritmo genético encuentra el óptimo? (No lo garantiza. En casos pequeños coincidió con una enumeración exacta; en grandes solo se compara con el baseline.)
3. ¿Qué diferencia hay entre merma y retazo? (El retazo mide al menos 60 × 40 en la demo y vuelve al inventario; lo demás es merma.)
4. ¿Cumplen la reducción de 12 a 18 %? (No se puede afirmar: falta el histórico real y el piloto. La comparación con el baseline es didáctica.)
5. ¿Qué pasa si cambian el inventario mientras se optimiza? (El plan se descarta: se compara una huella SHA-256 de las entradas antes de guardar y al confirmar.)
6. ¿Por qué el kerf es 2 mm si el cúter casi no quita material? (Se simula para que la maqueta respete la misma regla que la sierra; se recorta una tira.)
7. ¿Por qué no giraron las piezas de madera? (RN-02: con veta no se gira; la flecha de veta va a lo largo de los 240 mm.)
8. ¿La adherencia de 100 % cumple el KPI 3? (En este caso sí, el KPI exige más de 95 %. En un caso sintético de 4 materiales con w2 = 0.5 dio 90 %: depende de los pesos.)
9. ¿Por qué la fórmula de aptitud no es igual a la de la ERS? (Normaliza y agrega w4 y penalización; existe un modo literal; los pesos los decide Ingeniería.)
10. ¿Qué falta para usarlo en planta? (Fórmulas reales de despiece, calibración de pesos, piloto de dos semanas, aprobación de operarios.)
