# Decisiones de diseño e interpretación de la ERS

La ERS v1.0 deja algunos puntos abiertos o ambiguos. Este documento registra cómo se resolvió cada uno en la implementación, para que el equipo y el cliente puedan validarlos o pedir cambios. Es la interpretación del desarrollador: ninguna de estas decisiones está aprobada por SprintWindow solo por estar escrita aquí.

Revisión del 30 de noviembre de 2026: se actualizaron las secciones 2, 3, 4, 5, 6, 9, 10 y 12 y se agregaron la 14 y la 15. El contraste detallado con la ERS está en `../../doc/FIDELIDAD_MOTOR_ERS.md`.

## 1. Material (RN-01, RF-07)

- Los subproblemas se agrupan por **(color, textura, espesor)**, no solo por (color, textura) como dice RF-07, porque RN-01 exige que coincida también el espesor.
- Al comparar se ignoran mayúsculas y espacios ("Blanco " = "blanco").
- Por eso se agregó el campo **espesor** a las hojas (RF-01) y a las órdenes (RF-04).

## 2. Convención de ejes y veta (RN-02)

- Toda medida está en milímetros. Hojas y piezas se describen como **Ancho (W) × Alto (H)**. El origen está en la esquina inferior izquierda.
- En una hoja con veta direccional, **la veta corre paralela al ancho** (eje X).
- Cada componente de una pieza indica qué dimensión debe ir paralela a la veta (`veta = ancho | alto`). Por ejemplo, una lama vertical lleva la veta a lo largo de su alto.
- La veta es una propiedad de cada hoja. En hojas con veta direccional el motor nunca gira las piezas; en hojas lisas puede girarlas 90°, aunque el mismo material (color, textura, espesor) tenga también hojas con veta. Antes, una sola hoja con veta bloqueaba el giro en todo el material.
- En el plano, la marca **⟳90°** indica que la pieza quedó girada respecto a su orientación de veta. Solo puede aparecer en hojas sin veta.

## 3. Kerf y refilado (RN-03, RF-09)

- **Refilado**: banda perimetral que se descarta en cada lado. El área útil es `[r, W−r] × [r, H−r]`.
- **Kerf**: separación mínima entre piezas adyacentes y entre una pieza y un retazo.
- Separación respecto al refilado (parámetro `separacion_refilado`):
  - "adicional" (por defecto, lectura literal de RN-03): entre la línea de refilado y la primera pieza o retazo queda al menos k. Zona de colocación [r+k, W−r−k].
  - "incluida" (comportamiento anterior): el kerf del corte de refilado cae en la banda r, por eso se exige **refilado ≥ kerf** y las piezas pueden empezar en r.
- Implementación: con borde e = r + k (adicional) o e = r (incluida), cada pieza se "infla" a (w+k, h+k) dentro de una caja de (W−2e+k) × (H−2e+k). Piezas y retazos se validan dentro de [e, W−e].

## 4. Función de aptitud (sección 4.2)

Se conservan los tres términos de la ERS, normalizados para que los pesos se puedan comparar entre sí:

```
F = w1 · Σ_j (A_merma,j / A_hoja,j)
  + w2 · Σ_i (P_i · ΔT_i) / Σ_i P_i
  − w3 · Σ_k A_retazo,k / Σ_j A_hoja,j
  + w4 · (Σ_j A_hoja,j / Σ A_piezas − 1)
  + 1000 · (área de piezas sin colocar / área total de piezas)
```

- **Merma y retazos no se traslapan**: merma = área de la hoja − piezas − retazos recuperables. Así un retazo no se cuenta dos veces.
- Este modo ("normalizada") es el valor por defecto y es una DESVIACIÓN de la fórmula de la ERS. El modo "ers" calcula la fórmula literal: w1·Σ merma_j/A_j + w2·Σ P_i·ΔT_i − w3·Σ A_retazo (en m², porque la ERS no fija la unidad), sin w4.
- **Término w4 (consumo de material)**: es un término **agregado** a la ERS. En pruebas con 200 piezas, la fórmula original premiaba repartir las piezas en más hojas, porque cada hoja nueva deja retazos que "bonifican" en w3. En modo guillotina el resultado fue 21 hojas con 70 % de aprovechamiento sin w4, contra 19 hojas y 77 % con w4. En anidamiento libre no hubo diferencia (18 hojas en ambos casos). Poner `w4 = 0` NO recupera la fórmula de la ERS (siguen las normalizaciones y la penalización); para eso está el modo "ers".
- **Penalización por faltante**: obliga al motor a cubrir primero todas las piezas posibles. Se puede desactivar con `penalizar_faltantes`; no se recomienda sin evaluar resultados, porque sin ella la aptitud no distingue entre colocar o no una pieza cuando falta inventario.

## 5. Desplazamiento en la cola ΔT_i y ventana de tolerancia (RN-04)

- La "terminación" de una orden es la posición, dentro de la secuencia de corte, de la última hoja que contiene una de sus piezas.
- Las órdenes se ordenan por terminación (los empates se resuelven por su posición en la cola). ΔT_i = máx(0, rango obtenido − posición original − ventana).
- **Ventana de tolerancia**: número de posiciones que una orden puede atrasarse sin penalización. Esto permite el *batching* de órdenes cercanas del mismo material.
- P_i vale 1 para órdenes normales y `peso_urgente` (3 por defecto) para las urgentes.
- Las órdenes urgentes nuevas se insertan en la cola detrás de las urgentes ya existentes. El usuario puede reordenar después.
- **Prioridad entre materiales**: cada material se optimiza por separado (RF-07). Después se arma una **secuencia global de corte**: las hojas se ordenan según la orden más prioritaria que contienen.
- **Dentro del AG** el ΔT se mide en la secuencia del material y se multiplica por (órdenes totales / órdenes del material) antes de restar la ventana, para aproximar el atraso global. Los empates de terminación se resuelven de forma pesimista dentro de la aptitud (como si la orden más antigua saliera al final), para que el AG no reparta una orden temprana hasta la última hoja.
- **Métrica reportada**: "Adherencia a la cola" se recalcula sobre la secuencia global FINAL. Solo cuentan las órdenes completadas en el plan; las parciales y sin material se reportan en cobertura. Los empates se resuelven por posición en la cola. Es el % de órdenes completadas con ΔT = 0; sin órdenes completadas es N/A. También se reporta la adherencia estricta (ventana 0). KPI 3 exige más de 95 %.

## 6. Decodificadores y selección de hojas (sección 4.1)

- **Guillotina**: partición recursiva de rectángulos libres, con elección del rectángulo por *Best Area Fit* y la regla de corte que deja el sobrante más grande. Los patrones son siempre cortables de borde a borde, y las pruebas lo verifican.
- **Anidamiento libre (CNC)**: MaxRects con regla *Bottom-Left*, equivalente a BLF para rectángulos.
- **Orden de apertura de hojas**: cuando una pieza no cabe en ninguna hoja abierta, se abre primero un **retazo** (el más pequeño de los que la alojan, RF-03). Si no hay, se abre una hoja nueva según `seleccion_hoja`: "mayor_area" (la más grande; era la única regla antes), "menor_area" (la más pequeña que sirva) o "ambas" (por defecto: cada cromosoma se decodifica con las dos reglas y se conserva la de menor aptitud). En empate de área, la de menor costo. Comparación contra una enumeración exacta en `../../doc/FIDELIDAD_MOTOR_ERS.md`.
- Si el gen pide una rotación que no cabe y la textura lo permite, se intenta la otra orientación.

## 7. Retazos recuperables (RN-06)

- Un sobrante califica como retazo si su lado largo es ≥ L_min y su lado corto es ≥ A_min, en cualquier orientación.
- Al confirmar el corte, cada retazo se da de alta en el inventario como lote `RZ-<corrida>-<n>`, con el mismo material y veta, y un costo prorrateado por área. Así entra en la siguiente optimización.

## 8. Despiece (RF-06)

- La ERS no incluye las fórmulas de despiece. Se implementó un **editor de reglas por tipo de persiana**: holguras con nombre y fórmulas aritméticas para ancho, alto y cantidad.
- Las fórmulas se evalúan de forma segura, sin `eval`.
- Las reglas que vienen precargadas (Enrollable, Vertical, Panel japonés) son **de referencia**. Ingeniería de SprintWindow debe sustituirlas por las reales.
- Las piezas se calculan al capturar la orden y se guardan con ella, así que un cambio posterior en las reglas no altera órdenes ya registradas.

## 9. Confirmación, órdenes parciales y consistencia

- Una simulación se puede **confirmar** una sola vez. Al hacerlo se descuentan hojas, se dan de alta los retazos y se registran las piezas cortadas.
- Si falta material, la orden se corta parcialmente y **queda en la cola con sus piezas restantes**.
- Cualquier cambio en inventario, cola o parámetros deja **obsoletas** las simulaciones sin confirmar y aumenta una revisión de datos.
- Cada corrida guarda la revisión y una huella SHA-256 de sus entradas (lotes, órdenes, piezas, posiciones y parámetros). Al terminar el cálculo y al confirmar se recalcula la huella con los datos actuales; si no coincide, el plan se rechaza. Así también se detectan cambios hechos durante el cálculo o directamente en la base. El bloqueo no se mantiene mientras se calcula, para no congelar la interfaz.
- La confirmación es una sola transacción con bloqueo de escritura (`BEGIN IMMEDIATE`) y marca la corrida como confirmada solo si sigue simulada, lo que impide la doble confirmación.
- Una corrida sin hojas no se puede confirmar ni exportar.
- Los retazos se registran con sus medidas redondeadas hacia abajo a 0.1 mm.
- Antes de guardar una corrida se valida cada hoja con pruebas geométricas: sin solapes, separación ≥ kerf, dentro del área útil, veta respetada y patrón guillotinable cuando aplica. Si alguna falla, la corrida se rechaza (RNF-04).

## 10. Planos PNG (RNF-02)

- Las imágenes miden **3300 × 2550 px a 300 DPI**: tamaño carta horizontal a resolución completa. Superan el mínimo de 1920 × 1080 y se imprimen sin escalar.
- La etiqueta interna lleva orden, tipo, medidas y ⟳90° (RF-12), con letra de 40 a 16 px y en vertical si la pieza es angosta. Solo si no cabe ni así, la pieza lleva su número (#n) y el plano muestra un aviso rojo que remite a la tabla lateral. Esta alternativa a la etiqueta literal debe aprobarla el usuario (KPI 4).
- La tabla lateral agrupa piezas iguales y parte el texto en renglones; no recorta caracteres.
- El dibujo se ajusta a la hoja carta (escala gráfica, se imprime la escala aproximada). La plantilla `?plantilla=1` dibuja a escala real 1:1 para hojas que caben en una carta, con barra de control de 100 mm.

## 11. Usabilidad (RNF-03) y roles

- **Flujo de 3 clics** en la pestaña Planeación: ① Importar órdenes (el servidor valida y carga en el mismo paso), ② Optimizar, ③ Descargar planos (.zip).
- Parámetros y reglas de despiece están protegidos con un PIN de administrador (variable de entorno `SPRINTWINDOW_ADMIN_PIN`, por defecto `1234`). Es un control básico; si se necesita gestión real de usuarios, habría que agregar autenticación.

## 12. Rendimiento (RNF-01)

- T_max por defecto es 25 s y es un plazo GLOBAL de la corrida: el tiempo restante se reparte entre los materiales según sus piezas pendientes, sin mínimos fijos, y la población inicial aleatoria deja de evaluarse si se acaba el plazo. El caso de 200 piezas y 50 hojas termina en ≤ 30 s con 1 y con 4 materiales (`test_performance_200_pieces_50_sheets`, `test_performance_200_pieces_50_sheets_four_materials`), medido en un i5-13420H.

## 13. Bibliotecas (RNF-05)

- La ERS **recomienda** DEAP/PyGAD y Shapely/rectpack. El algoritmo genético y los decodificadores se programaron directamente en Python, sin esas dependencias, por tres razones:
  - el cromosoma necesita genes `(ID_Pieza, Rotación)`, y los cruces OX y PMX deben mover la rotación junto con la pieza;
  - el decodificador tiene que aplicar kerf, refilado, veta y la política de retazos;
  - así no hay dependencias pesadas que instalar.
- Se usan Flask para la API, Pillow para dibujar los planos (con la fuente DejaVu que trae Matplotlib) y openpyxl para leer y escribir Excel.

## 14. Validación de entradas

- Todo número de entrada (formularios, API, CSV, XLSX, holguras y resultado de fórmulas) debe ser finito: se rechazan NaN, infinito y valores booleanos.
- Los campos enteros (cantidades, población, generaciones, semilla) no se truncan: 1.9 es un error.
- La semilla es un entero de 0 a 4 294 967 295 o vacío.
- Un error en cualquier campo o fila rechaza toda la operación (sin cambios parciales).

## 15. Resultados sin solución

- Si no se coloca ninguna pieza, la corrida tiene `estado_solucion = "sin_solucion"` y los porcentajes son `null` (N/A en pantalla): no hay área de material que sirva de denominador. No se muestra 0 % de merma ni 100 % de adherencia.
- Si se colocan algunas piezas pero no todas, el estado es "parcial" y se informa cuántas piezas y órdenes quedan pendientes.

## 16. Retazos en guillotina: huecos repartidos (RN-06, 30 nov 2026)

- En guillotina, el espacio libre queda partido en rectángulos que no se traslapan. Un hueco grande puede quedar repartido en varios que no califican por separado; antes se reportaba como merma.
- En el plan final se consolidan: se buscan los rectángulos vacíos maximales y se aceptan, del mayor al menor, solo si el patrón completo (piezas + retazos) sigue siendo cortable de borde a borde. Nunca se recupera menos área que con la lectura directa.
- La consolidación no se usa dentro del AG: multiplicaba el costo del decodificador y, con varios materiales, el AG llegaba al límite de tiempo con soluciones algo peores. RN-06 es informativa, así que se aplica al plan final volviendo a decodificar el mejor cromosoma (mismas piezas, mismas posiciones; si no coinciden, la corrida se rechaza).
- Evidencia y mediciones: `doc/CORRECCION_RN06_RETAZOS.md`.

## 17. Clasificación de retazos común al AG y al baseline (RN-06, 1 dic 2026)

- La clasificación de sobrantes en retazo o merma es una sola función de la geometría final, `cortes/retazos.py::classify_offcuts`. Se aplica al plan final del AG y a las hojas del baseline, con los mismos mínimos, kerf, refilado y verificación de guillotina. No mueve piezas.
- Motivo: el baseline tenía su propia regla por franjas y dejaba como merma huecos cortables que el AG sí recuperaba; la reducción de merma mostrada se exageraba (ver `doc/REPORTE_TECNICO.md` §5).
- El plan final ya no se vuelve a decodificar: se reclasifica la geometría del mejor cromosoma y se comprueba que las piezas no cambiaron.
- La comparación AG vs. baseline exige que ambos dejen sin colocar exactamente las mismas piezas, no sólo el mismo número.
- Los métodos de acomodo siguen siendo independientes: sólo comparten la clasificación y la validación posteriores.

## 18. Muestra del cuaderno en base separada (1 dic 2026)

- `python app.py --demo` usa `backend/data/demo_cuaderno.db`. El botón **Cargar muestra del cuaderno** (`POST /api/demo/muestra-cuaderno`) sólo funciona en archivos `demo_cuaderno*.db`; en cualquier otra base responde 403 sin escribir.
- Cargar la muestra deja esa base dedicada en el estado inicial de la demostración (reemplaza inventario, cola y corridas de ensayos) para que repetirla no duplique registros. No optimiza, no confirma y no descuenta inventario. No requiere PIN porque sólo afecta a la base de demostración.
- Los parámetros que la muestra no fija (peso urgente, cruce, probabilidades, penalización) se escriben con su valor por defecto para que la corrida sea reproducible.
