# Guion de la demostración

Actualizado el 1 de diciembre de 2026: la demostración principal usa la **muestra del cuaderno**. El guion anterior con el caso maestro de la maqueta queda como anexo (sección "Anexo").

Duración total: 20 minutos. Explicación detallada de cada bloque, preguntas probables y respuestas: [`GUIA_ESTUDIO_Y_EXPOSICION.md`](GUIA_ESTUDIO_Y_EXPOSICION.md). Dibujo y cuentas: [`MODELO_CUADERNO.md`](MODELO_CUADERNO.md). Tareas y responsables: [`PLAN_CINCO_INTEGRANTES.md`](PLAN_CINCO_INTEGRANTES.md).

## Antes de empezar (20 minutos antes, Integrante 4)

1. Desde la raíz del repositorio:

   ```bash
   cd optimizacion_cortes/backend
   source .venv/bin/activate            # Windows: .venv\Scripts\Activate.ps1
   python app.py --demo
   ```

   La terminal debe decir `MODO DEMOSTRACIÓN: base separada; la base real cortes.db no se usa.`
2. Abrir http://localhost:5000 en pantalla completa, pestaña **Planeación**. La tarjeta **Demostración** debe decir "Base de demostración: demo_cuaderno.db".
3. Si hubo ensayos antes: pulsar **Cargar muestra del cuaderno** una vez para dejar la base como al inicio. **No pulsar Optimizar.**
4. Sobre la mesa: el dibujo del cuaderno, la regla física y la tabla de mediciones (`MODELO_CUADERNO.md` §5).

## Desarrollo

| Minuto | Quién | Bloque | Qué se hace | Qué se dice (idea, no texto para leer) |
|---|---|---|---|---|
| 0–3 | 1 | Problema y requisitos | lámina con entradas, restricciones (RN-01 a RN-06) y salidas | SprintWindow corta PVC; reducir merma sin desordenar la cola. Hoy: un caso pequeño que se calcula a mano y en la web. El piloto de dos semanas y el KPI de 12–18 % no se demuestran hoy |
| 3–7 | 2 | Dibujo y cálculos | mostrar el dibujo con la regla; desarrollar las cuentas | 24 × 16 cm, refilado 0.5, separación 0.2, piezas desde 0.7. 384 = 244 + 54.76 + 85.24 cm²; 63.54 %, 14.26 %, 22.20 %. 1 cm² = 100 mm². No se suman dos veces kerf ni refilado. Es un acomodo manual de referencia, no una medición ni el óptimo |
| 7–11 | 3 | Algoritmos | explicar el AG y el baseline | cromosoma (pieza, giro), decodificador, aptitud, torneo k = 3, elitismo 5 %, OX/PMX, mutaciones, parada (60 gen., 25 sin mejora, 10 s). Baseline por franjas: otro algoritmo, didáctico |
| 11–16 | 4 | Demostración de la página | **Cargar muestra del cuaderno** → mensaje "Muestra cargada. Pulsa Optimizar" → mostrar cola, inventario y parámetros → **Optimizar** (a mano) → métricas → **Cuentas verificables → Ver valores exactos** → plano | leer los números REALES que salgan y compararlos con el dibujo; si el acomodo es otro, explicar dónde quedó el sobrante |
| 16–20 | 5 | Comparación, conclusiones y limitaciones | bajar a la tabla AG vs. baseline | mismo criterio de retazos y mismas piezas; pueden empatar; qué demuestra y qué no; pendientes: histórico, piloto, aprobación de operarios, fórmulas reales. Preguntas |

## Si algo falla

- El botón **Cargar muestra del cuaderno** está deshabilitado o dice que no es la base de demostración: `Ctrl + C` y `python app.py --demo`.
- Se pulsó **Optimizar** o **Confirmar** antes de tiempo: pulsar **Cargar muestra del cuaderno** otra vez; vuelve al estado inicial sin duplicar.
- El servidor no arranca: mostrar el dibujo, [`figuras/modelo_cuaderno.png`](figuras/modelo_cuaderno.png) y las cuentas a mano; explicar que el resultado del programa se obtiene en vivo y no hay uno guardado.
- La página dice "Frontend no compilado": falta `optimizacion_cortes/frontend/dist` (ver README).

## Anexo: caso maestro de la maqueta (guion anterior)

Sigue disponible para quien quiera mostrar la segunda corrida con reutilización de retazo:

```bash
python optimizacion_cortes/demo/preparar_demo.py
python optimizacion_cortes/backend/app.py --db optimizacion_cortes/backend/data/demo.db
```

Cola: OP-102 (URGENTE), OP-101 y OP-103. Detalle y cuentas en [`CASO_MAESTRO_PROTOTIPO.md`](CASO_MAESTRO_PROTOTIPO.md). Nota: la comparación con el baseline de ese caso cambió con la corrección del 1 de diciembre (ahora empatan en merma, 29.85 %); la evidencia congelada de `evidencia/caso_maestro/` conserva el valor anterior del baseline como registro histórico.
