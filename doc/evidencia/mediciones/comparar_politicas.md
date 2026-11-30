# Salida de scripts/comparar_politicas.py (2026-11-30T13:10:23-06:00)

| Instancia | Óptimo exacto (m²) | mayor_area (m²) | menor_area (m²) | ambas (m²) |
|---|---|---|---|---|
| Auditoría H5: 1 pieza 100x100; hojas 500x500 y 3000x2000 | 0.2500 (A500) | 6.0000 ✘ (B3000) | 0.2500 ✔ (A500) | 0.2500 ✔ (A500) |
| Hojas 2440x1220 y 1220x1000, 3 piezas medianas | 1.2200 (C) | 2.9768 ✘ (G) | 1.2200 ✔ (C) | 1.2200 ✔ (C) |
| Conviene la hoja grande: 4 piezas 600x600; hojas 700x700 (x4) y 1250x1250 | 1.5625 (G1250) | 1.5625 ✔ (G1250) | 1.9600 ✘ (P700+P700+P700+P700) | 1.5625 ✔ (G1250) |
| Mixta: 2 piezas 1100x500 + 2 piezas 300x200; hojas 1250x1250, 1200x600 (x2) | 1.5625 (G1250) | 1.5625 ✔ (G1250) | 3.0025 ✘ (M1200+M1200+G1250) | 1.5625 ✔ (G1250) |
| Aleatoria 1 (semilla 11): 5 piezas | 1.5000 (S2) | 2.9768 ✘ (S3) | 1.5000 ✔ (S2) | 1.5000 ✔ (S2) |
| Aleatoria 2 (semilla 11): 3 piezas | 1.4884 (S2) | 2.9768 ✘ (S3) | 1.4884 ✔ (S2) | 1.4884 ✔ (S2) |
| Aleatoria 3 (semilla 11): 2 piezas | 1.2200 (S2) | 2.9768 ✘ (S3) | 1.2200 ✔ (S2) | 1.2200 ✔ (S2) |
| Aleatoria 4 (semilla 11): 4 piezas | 1.0000 (S1+S1) | 2.9768 ✘ (S3) | 1.0000 ✔ (S1+S1) | 1.0000 ✔ (S1+S1) |
| Aleatoria 5 (semilla 11): 4 piezas | 1.2200 (S2) | 2.9768 ✘ (S3) | 1.2200 ✔ (S2) | 1.2200 ✔ (S2) |
| Aleatoria 6 (semilla 11): 2 piezas | 0.5000 (S1) | 2.9768 ✘ (S3) | 0.5000 ✔ (S1) | 0.5000 ✔ (S1) |

mayor_area: alcanza el mínimo de material en 2 de 10 instancias
menor_area: alcanza el mínimo de material en 8 de 10 instancias
ambas: alcanza el mínimo de material en 10 de 10 instancias
