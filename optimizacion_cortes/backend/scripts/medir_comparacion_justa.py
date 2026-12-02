"""Mide el efecto de la corrección del 1 de diciembre de 2026 (clasificación
COMÚN de retazos para el AG y el baseline).

Para cada caso corre el motor actual y, sobre las MISMAS hojas del baseline
(mismas piezas en las mismas posiciones), calcula la merma con:
  - la regla ANTERIOR del baseline (reproducida aquí sólo como evidencia:
    hueco encima de cada pieza dentro de su franja, resto a la derecha de cada
    franja y banda superior, cada uno por separado);
  - la clasificación común actual (retazos.classify_offcuts).

Casos:
  1. caso conocido: hoja 1000 x 800; piezas 200x500, 200x200, 200x200;
     kerf 3, refilado 10 adicional, retazo mínimo 300 x 150;
  2. caso maestro de la maqueta (optimizacion_cortes/demo/caso_maestro, C-0001);
  3. datos industriales de seed.py (semilla 42, base temporal).

NO usa la muestra del cuaderno (esa se optimiza en vivo durante la exposición).
Todas las bases son temporales; no toca data/cortes.db ni data/demo*.db.

Uso (desde optimizacion_cortes/backend):
    python scripts/medir_comparacion_justa.py            # los tres casos (~30 s)
    python scripts/medir_comparacion_justa.py --rapido   # sin el caso industrial
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
BACKEND = os.path.dirname(HERE)
sys.path.insert(0, BACKEND)
sys.path.insert(0, os.path.join(os.path.dirname(BACKEND), "demo"))

import cortes.optimizer as optimizer_mod  # noqa: E402
from cortes.baseline import shelf_pack  # noqa: E402
from cortes.packing import EPS, PackParams, SheetUnit, _qualifies  # noqa: E402

PIN = {"X-Admin-Pin": os.environ.get("SPRINTWINDOW_ADMIN_PIN", "1234")}


def old_offcut_area(layout, p: PackParams) -> float:
    """Regla ANTERIOR del baseline, reconstruida a partir de las franjas.

    En un acomodo por franjas, las piezas de una franja comparten la misma y;
    la altura de la franja es la de su primera pieza (la de menor x) más kerf.
    """
    k, e = p.kerf, p.edge
    Wb = layout.unit.w - 2 * e + k
    Hb = layout.unit.h - 2 * e + k
    rows: dict[float, list] = {}
    for q in layout.placements:
        rows.setdefault(round(q.y - e, 6), []).append((q.x - e, q.w + k, q.h + k))
    free = []
    top = 0.0
    for y in sorted(rows):
        items = sorted(rows[y])
        sh = items[0][2]
        for x, iw, ih in items:
            if sh - ih > EPS:
                free.append((x, y + ih, iw, sh - ih))
        cursor = items[-1][0] + items[-1][1]
        if Wb - cursor > EPS:
            free.append((cursor, y, Wb - cursor, sh))
        top = y + sh
    if Hb - top > EPS:
        free.append((0.0, top, Wb, Hb - top))
    area = 0.0
    for fx, fy, fw, fh in free:
        rw, rh = fw - k, fh - k
        if rw > EPS and rh > EPS and _qualifies(rw, rh, p):
            area += rw * rh
    return area


class Recorder:
    """Envuelve shelf_pack para anotar, hoja por hoja, la merma del baseline
    con la regla anterior y con la común (las hojas no cambian)."""

    def __init__(self):
        self.rows = []

    def __call__(self, items, units, p):
        layouts, unplaced = shelf_pack(items, units, p)
        for l in layouts:
            old_off = old_offcut_area(l, p)
            self.rows.append({"hoja": l.unit.code, "area": l.area, "piezas": l.used_area,
                              "retazos_antes": old_off, "merma_antes": l.area - l.used_area - old_off,
                              "retazos_ahora": l.offcut_area, "merma_ahora": l.scrap_area})
        return layouts, unplaced


def run_with_recorder(fn):
    rec = Recorder()
    original = optimizer_mod.shelf_pack
    optimizer_mod.shelf_pack = rec
    try:
        result = fn()
    finally:
        optimizer_mod.shelf_pack = original
    return result, rec.rows


def report(title, run, rows):
    m, c = run["metricas"], run["baseline"]
    A = sum(r["area"] for r in rows)
    ma = sum(r["merma_antes"] for r in rows)
    mn = sum(r["merma_ahora"] for r in rows)
    print(f"\n### {title}\n")
    print("| Hoja baseline | A material | A piezas | Retazos antes | Merma antes | Retazos ahora | Merma ahora |")
    print("|---|---:|---:|---:|---:|---:|---:|")
    for r in rows:
        print(f"| {r['hoja']} | {r['area']:.0f} | {r['piezas']:.0f} | {r['retazos_antes']:.0f} | "
              f"{r['merma_antes']:.0f} | {r['retazos_ahora']:.0f} | {r['merma_ahora']:.0f} |")
    base_before = ma / A * 100
    base_now = mn / A * 100
    ag = m["merma_neta"]
    print()
    print("| | Merma baseline | Merma AG | Diferencia (pp) | Reducción relativa |")
    print("|---|---:|---:|---:|---:|")
    print(f"| Regla anterior del baseline | {base_before:.4f} % | {ag:.4f} % | {base_before - ag:.4f} | "
          f"{(base_before - ag) / base_before * 100 if base_before else float('nan'):.2f} % |")
    print(f"| Clasificación común (actual) | {base_now:.4f} % | {ag:.4f} % | {base_now - ag:.4f} | "
          f"{(base_now - ag) / base_now * 100 if base_now else float('nan'):.2f} % |")
    print(f"\nComparable: {c['comparable']} · mismas piezas: {c.get('mismas_piezas')} · "
          f"hojas AG {m['total_hojas']} / baseline {c['baseline']['total_hojas']}")


def caso_conocido():
    p = PackParams(kerf=3, trim=10, offcut_min_long=300, offcut_min_short=150, guillotine=True, trim_kerf=True)
    layouts, _ = shelf_pack([(0, 200, 500), (1, 200, 200), (2, 200, 200)],
                            [SheetUnit("S#1", 1, "S", 1000, 800)], p)
    l = layouts[0]
    old = old_offcut_area(l, p)
    print("\n### 1. Caso conocido (sólo baseline, la misma hoja)\n")
    print("| | A retazos (mm²) | A merma (mm²) | Merma |")
    print("|---|---:|---:|---:|")
    print(f"| Regla anterior | {old:.0f} | {l.area - l.used_area - old:.0f} | "
          f"{(l.area - l.used_area - old) / l.area * 100:.4f} % |")
    print(f"| Clasificación común | {l.offcut_area:.0f} | {l.scrap_area:.0f} | {l.scrap_area / l.area * 100:.4f} % |")
    print("\nRetazos ahora: " + ", ".join(f"({r.x:g}, {r.y:g}) {r.w:g} x {r.h:g}" for r in l.offcuts))
    print("El hueco (216, 216) 403 x 297 = 119691 mm² antes quedaba como merma.")


def caso_maestro(tmp):
    import preparar_demo
    (_, runs), rows = run_with_recorder(lambda: preparar_demo.build(os.path.join(tmp, "demo.db"), "corrida1"))
    report("2. Caso maestro, corrida C-0001", runs["C-0001"], rows)


def industrial(tmp):
    from app import create_app
    db = os.path.join(tmp, "industrial.db")
    subprocess.run([sys.executable, os.path.join(BACKEND, "seed.py"), db, "--confirmar-borrado"],
                   check=True, cwd=BACKEND, capture_output=True)
    c = create_app(db).test_client()
    assert c.put("/api/parametros", json={"semilla": 42}, headers=PIN).status_code == 200
    run, rows = run_with_recorder(lambda: c.post("/api/corridas", json={}).json)
    report("3. Datos industriales de seed.py (semilla 42)", run, rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rapido", action="store_true", help="omite el caso industrial")
    a = ap.parse_args()
    print("## Comparación justa AG vs. baseline: antes y después de la clasificación común")
    caso_conocido()
    with tempfile.TemporaryDirectory() as tmp:
        caso_maestro(tmp)
        if not a.rapido:
            industrial(tmp)


if __name__ == "__main__":
    main()
