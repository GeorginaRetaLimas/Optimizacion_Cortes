"""Compara las políticas de apertura de hojas del decodificador contra la
referencia exacta independiente (scripts/referencia_exacta.py).

Uso (desde optimizacion_cortes/backend):
    python scripts/comparar_politicas.py            # tabla en Markdown
    python scripts/comparar_politicas.py --json     # resultados en JSON

Las instancias son pequeñas para que la referencia pueda enumerar todas las
soluciones. Se mide el ÁREA DE MATERIAL consumida (hojas completas): la
referencia da el mínimo posible; el motor la reporta en metricas.area_material.
"""
from __future__ import annotations

import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cortes.db import DEFAULT_PARAMS  # noqa: E402
from cortes.optimizer import optimize  # noqa: E402
from scripts.referencia_exacta import solve  # noqa: E402

KERF, TRIM = 3.0, 10.0


def instances():
    yield ("Auditoría H5: 1 pieza 100x100; hojas 500x500 y 3000x2000",
           [(100, 100)], [("A500", 500, 500, 1, False), ("B3000", 3000, 2000, 1, False)])
    yield ("Hojas 2440x1220 y 1220x1000, 3 piezas medianas",
           [(600, 400), (500, 400), (550, 300)],
           [("G", 2440, 1220, 2, False), ("C", 1220, 1000, 2, False)])
    yield ("Conviene la hoja grande: 4 piezas 600x600; hojas 700x700 (x4) y 1250x1250",
           [(600, 600)] * 4, [("P700", 700, 700, 4, False), ("G1250", 1250, 1250, 1, False)])
    yield ("Mixta: 2 piezas 1100x500 + 2 piezas 300x200; hojas 1250x1250, 1200x600 (x2)",
           [(1100, 500), (1100, 500), (300, 200), (300, 200)],
           [("G1250", 1250, 1250, 1, False), ("M1200", 1200, 600, 2, False)])
    rng = random.Random(11)
    for k in range(6):
        n = rng.randint(2, 5)
        pieces = [(rng.choice([150, 250, 300, 400, 600, 800]), rng.choice([100, 200, 300, 450, 500]))
                  for _ in range(n)]
        sheets = [("S1", rng.choice([600, 800, 1000]), rng.choice([500, 600, 800]), 2, False),
                  ("S2", rng.choice([1220, 1500]), rng.choice([900, 1000, 1220]), 2, False),
                  ("S3", 2440, 1220, 1, False)]
        yield (f"Aleatoria {k + 1} (semilla 11): {n} piezas", pieces, sheets)


def run_engine(pieces, sheets, policy):
    lots = [dict(id=i + 1, codigo=name, ancho=W, alto=H, espesor=3, color="B", textura="L",
                 veta_direccional=d, cantidad=q, costo_unitario=0, es_retazo=0)
            for i, (name, W, H, q, d) in enumerate(sheets)]
    orders = [dict(id=1, numero="OP-1", cliente="", tipo_persiana="Manual", color="B", textura="L", espesor=3,
                   prioridad="Normal", posicion=0,
                   piezas=[dict(id=100 + j, componente="P", ancho=w, alto=h, pendientes=1, veta="ancho")
                           for j, (w, h) in enumerate(pieces)])]
    params = dict(DEFAULT_PARAMS, kerf=KERF, refilado=TRIM, separacion_refilado="adicional",
                  seleccion_hoja=policy, semilla=5, poblacion=30, generaciones=60, estancamiento=30, tiempo_max=10)
    res = optimize(lots, orders, params)
    m = res["metricas"]
    return {"area": m["area_material"], "hojas": [s["codigo"] for s in res["hojas"]],
            "merma": m["merma_neta"], "aprovechamiento": m["aprovechamiento"], "pct_retazos": m["pct_retazos"],
            "colocadas": m["piezas_colocadas"]}


def main():
    out = []
    for name, pieces, sheets in instances():
        best, plan = solve(pieces, sheets, KERF, TRIM, trim_kerf=True)
        row = {"instancia": name, "piezas": pieces, "hojas": [s[:3] for s in sheets],
               "optimo_area": best, "optimo_hojas": [p[0] for p in plan] if plan else None}
        for pol in ("mayor_area", "menor_area", "ambas"):
            row[pol] = run_engine(pieces, sheets, pol)
        out.append(row)
    if "--json" in sys.argv:
        print(json.dumps(out, indent=1, ensure_ascii=False))
        return
    print("| Instancia | Óptimo exacto (m²) | mayor_area (m²) | menor_area (m²) | ambas (m²) |")
    print("|---|---|---|---|---|")
    for r in out:
        def cell(pol):
            a = r[pol]["area"]
            mark = "✔" if r["optimo_area"] is not None and abs(a - r["optimo_area"]) < 1e-6 else "✘"
            return f"{a / 1e6:.4f} {mark} ({'+'.join(r[pol]['hojas'])})"
        opt = f"{r['optimo_area'] / 1e6:.4f} ({'+'.join(r['optimo_hojas'])})" if r["optimo_area"] else "N/A"
        print(f"| {r['instancia']} | {opt} | {cell('mayor_area')} | {cell('menor_area')} | {cell('ambas')} |")
    for pol in ("mayor_area", "menor_area", "ambas"):
        hits = sum(1 for r in out if abs(r[pol]["area"] - r["optimo_area"]) < 1e-6)
        print(f"\n{pol}: alcanza el mínimo de material en {hits} de {len(out)} instancias", end="")
    print()


if __name__ == "__main__":
    main()
