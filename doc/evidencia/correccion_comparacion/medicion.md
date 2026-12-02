# Medición: comparación justa AG vs. baseline (1 de diciembre de 2026)

Comando (desde `optimizacion_cortes/backend`): `python scripts/medir_comparacion_justa.py`

Entorno: Python 3.12.3, Linux, CPU: 13th Gen Intel(R) Core(TM) i5-13420H. Bases temporales; no se usó la muestra del cuaderno.

Los casos 1 y 2 son deterministas. El caso 3 tiene límite de tiempo de 25 s: en otro equipo el AG puede detenerse en otra generación y dar números algo distintos.

### 1. Caso conocido (sólo baseline, la misma hoja)

| | A retazos (mm²) | A merma (mm²) | Merma |
|---|---:|---:|---:|
| Regla anterior | 446454 | 173546 | 21.6932 % |
| Clasificación común | 566427 | 53573 | 6.6966 % |

Retazos ahora: (622, 13) 365 x 774, (13, 516) 606 x 271, (216, 216) 403 x 297
El hueco (216, 216) 403 x 297 = 119691 mm² antes quedaba como merma.

### 2. Caso maestro, corrida C-0001

| Hoja baseline | A material | A piezas | Retazos antes | Merma antes | Retazos ahora | Merma ahora |
|---|---:|---:|---:|---:|---:|---:|
| MQ-MA-240 | 38400 | 24000 | 0 | 14400 | 0 | 14400 |
| MQ-BL-240 | 38400 | 24400 | 4440 | 9560 | 5476 | 8524 |

| | Merma baseline | Merma AG | Diferencia (pp) | Reducción relativa |
|---|---:|---:|---:|---:|
| Regla anterior del baseline | 31.1979 % | 29.8490 % | 1.3490 | 4.32 % |
| Clasificación común (actual) | 29.8490 % | 29.8490 % | 0.0000 | 0.00 % |

Comparable: True · mismas piezas: True · hojas AG 2 / baseline 2

### 3. Datos industriales de seed.py (semilla 42)

| Hoja baseline | A material | A piezas | Retazos antes | Merma antes | Retazos ahora | Merma ahora |
|---|---:|---:|---:|---:|---:|---:|
| PVC-BL-3050 | 5581500 | 3022740 | 1749930 | 808830 | 2162569 | 396191 |
| PVC-BL-3050 | 5581500 | 3371095 | 1381205 | 829200 | 1857024 | 353381 |
| PVC-BL-3050 | 5581500 | 3371095 | 1381205 | 829200 | 1857024 | 353381 |
| PVC-BL-2440 | 2976800 | 2026910 | 596258 | 353632 | 748816 | 201074 |
| PVC-BL-2440 | 2976800 | 2052000 | 762807 | 161993 | 762807 | 161993 |
| PVC-BL-2440 | 2976800 | 1377000 | 1494249 | 105551 | 1494249 | 105551 |
| PVC-BL-2440 | 2976800 | 1377000 | 1494249 | 105551 | 1494249 | 105551 |
| PVC-BL-2440 | 2976800 | 1377000 | 1494249 | 105551 | 1494249 | 105551 |
| PVC-NO-2440 | 2976800 | 2407980 | 0 | 568820 | 258858 | 309962 |
| PVC-NO-2440 | 2976800 | 1028660 | 1658678 | 289462 | 1827448 | 120692 |
| PVC-GR-2440 | 2976800 | 1512000 | 1119030 | 345770 | 1344564 | 120236 |
| PVC-GR-2440 | 2976800 | 1080000 | 1791474 | 105326 | 1791525 | 105275 |
| PVC-GR-2440 | 2976800 | 1080000 | 1791474 | 105326 | 1791525 | 105275 |

| | Merma baseline | Merma AG | Diferencia (pp) | Reducción relativa |
|---|---:|---:|---:|---:|
| Regla anterior del baseline | 10.1354 % | 5.4512 % | 4.6842 | 46.22 % |
| Clasificación común (actual) | 5.4697 % | 5.4512 % | 0.0186 | 0.34 % |

Comparable: True · mismas piezas: True · hojas AG 7 / baseline 13
