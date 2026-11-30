# Salida de scripts/medir_rendimiento.py (2026-11-30T13:10:24-06:00)

## Tiempos con parámetros por defecto (T_max = 25 s)

Equipo: 13th Gen Intel(R) Core(TM) i5-13420H · 12 hilos · Linux 7.0.0-34-generic · Python 3.12.3

| Caso | Materiales | Segundos | Hojas | Aprov. % | Merma % | Retazos % | Adherencia % | Piezas colocadas |
|---|---|---|---|---|---|---|---|---|
| 200 piezas / 50 hojas | 1 | 25.18 | 19 | 76.57 | 5.83 | 17.60 | 100.00 | 200/200 |
| 200 piezas / 50 hojas | 2 | 22.40 | 20 | 72.75 | 5.12 | 22.14 | 100.00 | 200/200 |
| 200 piezas / 50 hojas | 4 | 22.55 | 22 | 70.63 | 4.75 | 24.63 | 90.00 | 200/200 |

Extremo a extremo por la API (4 materiales, 40 órdenes): importar 0.01 s (HTTP 200) · optimizar 18.97 s (HTTP 201) · generar ZIP de 26 planos 23.43 s (6.9 MB). El requisito RNF-01 aplica al motor (optimizar).

## Calidad por política de hoja y modo de aptitud (1 material, 200 piezas, 50 hojas, T_max 25 s)

| Política | Aptitud | Hojas | Área material m² | Aprov. % | Merma % | Retazos % | Adherencia % | Seg. |
|---|---|---|---|---|---|---|---|---|
| mayor_area | normalizada | 19 | 70.699 | 76.57 | 5.46 | 17.97 | 100.00 | 25.2 |
| mayor_area | ers | 21 | 78.141 | 69.28 | 5.55 | 25.17 | 100.00 | 19.6 |
| menor_area | normalizada | 23 | 68.466 | 79.07 | 6.42 | 14.51 | 100.00 | 25.3 |
| menor_area | ers | 25 | 74.420 | 72.75 | 5.79 | 21.47 | 100.00 | 25.2 |
| ambas | normalizada | 19 | 70.699 | 76.57 | 5.83 | 17.60 | 100.00 | 25.2 |
| ambas | ers | 21 | 78.141 | 69.28 | 5.91 | 24.80 | 100.00 | 25.3 |

Baseline didáctico por franjas (mismas entradas): 24 hojas, merma 6.31 %, aprovechamiento 75.78 %.
