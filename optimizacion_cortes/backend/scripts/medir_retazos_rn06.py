"""RN-06 en guillotina: mide los huecos que califican como retazo y se quedan
marcados como merma, con la lectura directa (antes de la corrección) y con la
consolidación del plan final (después).

Uso (desde optimizacion_cortes/backend):
    python scripts/medir_retazos_rn06.py              # 40 instancias x 3 permutaciones
    python scripts/medir_retazos_rn06.py --n 10       # más rápido

Para cada hoja busca, por enumeración exhaustiva (independiente del motor), el
mayor rectángulo vacío que respeta el kerf, cumple L_min x A_min y no está
marcado como retazo, y lo clasifica:
  - "cortable": se puede sacar con cortes de borde a borde sin tocar piezas
    ni retazos (debió marcarse como retazo);
  - "no cortable": sacarlo rompería la guillotina (es merma de verdad).
"""
from __future__ import annotations

import argparse
import itertools
import os
import random
import sys
from dataclasses import replace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cortes.packing import PackParams, Piece, SheetUnit, _qualifies, decode, order_stock  # noqa: E402
from cortes.validate import check_layout, is_guillotine  # noqa: E402


def hueco(layout, p):
    """(cortable, no_cortable): mayor área de cada tipo de hueco sin marcar."""
    k, e, W, H = p.kerf, p.edge, layout.unit.w, layout.unit.h
    obs = [(q.x - k, q.y - k, q.x + q.w + k, q.y + q.h + k) for q in layout.placements]
    obs += [(r.x - k, r.y - k, r.x + r.w + k, r.y + r.h + k) for r in layout.offcuts]
    rs = [(q.x, q.y, q.w + k, q.h + k) for q in layout.placements]
    rs += [(r.x, r.y, r.w + k, r.h + k) for r in layout.offcuts]
    xs = sorted({e, W - e} | {v for o in obs for v in (o[0], o[2]) if e <= v <= W - e})
    ys = sorted({e, H - e} | {v for o in obs for v in (o[1], o[3]) if e <= v <= H - e})
    cort = nocort = 0.0
    for x0, x1 in itertools.combinations(xs, 2):
        for y0, y1 in itertools.combinations(ys, 2):
            w, h = x1 - x0, y1 - y0
            if w * h <= min(cort, nocort) or not _qualifies(w, h, p):
                continue
            if not all(o[2] <= x0 + 1e-6 or o[0] >= x1 - 1e-6 or o[3] <= y0 + 1e-6 or o[1] >= y1 - 1e-6
                       for o in obs):
                continue
            if w * h > cort and is_guillotine(rs + [(x0, y0, w + k, h + k)], e, e, W - e + k, H - e + k):
                cort = w * h
            elif w * h > nocort:
                nocort = w * h
    return cort, nocort


def instance(rng):
    n = rng.randint(15, 45)
    medidas_w = [89, 120, 250, 300, 450, 600, 637.5, 800, 1085, 1365]
    medidas_h = [80, 150, 300, 400, 700, 1080, 1085, 1550]
    pieces = [Piece(i, float(rng.choice(medidas_w)), float(rng.choice(medidas_h)), i // 4, i // 4)
              for i in range(n)]
    stock = order_stock([SheetUnit(f"S{j}", 1, "S", 3050, 1830) for j in range(20)], "mayor_area")
    return pieces, stock


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=40, help="instancias aleatorias (cada una con 3 permutaciones)")
    ap.add_argument("--semilla", type=int, default=2026)
    a = ap.parse_args()
    base = PackParams(kerf=3, trim=10, offcut_min_long=300, offcut_min_short=150, guillotine=True)
    print(f"Guillotina · kerf 3 · refilado 10 · retazo mínimo 300 x 150 · {a.n} instancias x 3 permutaciones\n")
    print("| Versión | Hojas | Con hueco cortable sin marcar | Con hueco no cortable | Retazos (% material) "
          "| Errores de validación |")
    print("|---|---|---|---|---|---|")
    for nombre, p in (("Antes: lectura directa", base),
                      ("Después: consolidación del plan final", replace(base, consolidate_offcuts=True))):
        rng = random.Random(a.semilla)
        hojas = cort = nocort = errores = 0
        a_ret = a_mat = 0.0
        for _ in range(a.n):
            pieces, stock = instance(rng)
            for _perm in range(3):
                chrom = [(i, rng.random() < 0.5) for i in range(len(pieces))]
                rng.shuffle(chrom)
                layouts, _ = decode(tuple(chrom), pieces, stock, p)
                for l in layouts:
                    hojas += 1
                    a_mat += l.area
                    a_ret += l.offcut_area
                    errores += len(check_layout(l, p, pieces))
                    c, nc = hueco(l, p)
                    cort += c > 0
                    nocort += c == 0 and nc > 0
        print(f"| {nombre} | {hojas} | {cort} ({100 * cort / hojas:.1f} %) | {nocort} "
              f"| {100 * a_ret / a_mat:.2f} | {errores} |")


if __name__ == "__main__":
    main()
