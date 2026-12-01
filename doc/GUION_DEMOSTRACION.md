# Guion de la demostración

Duración total: 20 minutos. Bloques y responsables en [`PLAN_CINCO_INTEGRANTES.md`](PLAN_CINCO_INTEGRANTES.md).

## Antes de empezar (20 minutos antes, Integrante 5)

1. Activar el entorno y preparar la base de demostración desde la raíz del repositorio:

   ```bash
   python optimizacion_cortes/demo/preparar_demo.py
   python optimizacion_cortes/backend/app.py --db optimizacion_cortes/backend/data/demo.db
   ```

2. Abrir http://localhost:5000 en pantalla completa. Debe verse la cola con OP-102 (URGENTE), OP-101 y OP-103 y el mensaje "Aún no hay una simulación".
3. Tener abiertas, en otra ventana, la carpeta `doc/evidencia/caso_maestro/` (respaldo) y este guion.
4. Sobre la mesa: la maqueta, la regla, las plantillas impresas y la hoja de cálculo a mano.

## Desarrollo

| Minuto | Quién | Qué se hace | Qué se dice (idea, no texto para leer) |
|---|---|---|---|
| 0–3 | 1 | Lámina del problema | SprintWindow corta láminas de PVC; la ERS pide reducir merma sin desordenar la cola. Hoy mostramos un caso pequeño que se calcula a mano, se calcula en la web y se corta en cartulina. El piloto industrial y los KPI históricos no se demuestran hoy. |
| 3–7 | 2 | Pizarrón o lámina con la sección 3 de `CASO_MAESTRO_PROTOTIPO.md` | Zona de colocación 226 × 146; una hoja por material es el mínimo; áreas 76 800 = 48 400 + 5 476 + 22 924; 63.02 %, 7.13 %, 29.85 %. Por qué la madera no se gira. Qué es el AG y por qué no garantiza el óptimo. |
| 7–11 | 4 | En vivo: **2 Optimizar** | Aparecen 2 hojas, 63 %, 29.8 %, 3/3 órdenes. Abrir **Cuentas verificables** → **Ver valores exactos**: los mismos números del pizarrón. Abrir H002 y señalar el retazo de 74 × 74. Mostrar el botón **1:1**. |
| 11–15 | 5 | Maqueta | Mostrar las hojas cortadas siguiendo la plantilla; medir una pieza con la regla frente al profesor; mostrar la tabla mano-web-medición. **Confirmar orden de corte**, **1 Importar órdenes** con `ordenes_segunda_corrida.csv`, **2 Optimizar**: C-0002 usa el retazo RZ-C-0001-001. Cortar la pieza de 50 × 40 en el retazo. |
| 15–18 | 3 | En vivo: robustez | Editar un lote en Inventario y volver: la corrida queda obsoleta y no se puede confirmar. Agregar una orden Rojo sin inventario: "Plan parcial"; con solo esa orden, "Sin solución material" y N/A. Mencionar las 105 pruebas automáticas y los 32 escenarios. |
| 18–20 | 1 | Lámina de cierre | Demostrado: caso maestro, reglas RN, integridad, tiempos, planos. Pendiente: fórmulas reales, histórico de merma, piloto de dos semanas, aprobación de operarios. Preguntas. |

## Si algo falla

- El servidor no arranca: mostrar los PNG y la plantilla de `doc/evidencia/caso_maestro/` y las capturas de `doc/evidencia/capturas/`.
- Se confirmó por error antes de tiempo: `Ctrl + C`, `python optimizacion_cortes/demo/preparar_demo.py --hasta corrida1` y arrancar otra vez.
- Se quiere repetir todo: `Ctrl + C`, `preparar_demo.py` sin opciones y arrancar.
- La impresora escaló la plantilla: usar las plantillas impresas de respaldo que se midieron en el ensayo.
