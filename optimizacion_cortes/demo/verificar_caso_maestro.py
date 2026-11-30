"""Verificación INDEPENDIENTE del caso maestro (no importa el paquete `cortes`).

Compara tres fuentes:
  1. ESPERADO A MANO: valores escritos aquí a partir del cálculo desarrollado en
     doc/CASO_MAESTRO_PROTOTIPO.md (sumas y restas de rectángulos).
  2. WEB: la corrida congelada que produjo la aplicación
     (doc/evidencia/caso_maestro/C-0001.json y C-0002.json).
  3. MEDIDO: la tabla de mediciones físicas que el equipo llena
     (doc/evidencia/caso_maestro/mediciones_fisicas.csv). Mientras esté vacía,
     esa columna queda "PENDIENTE": NO se inventa que la maqueta exista.

Además revisa la geometría con un método propio: separación >= kerf entre
todos los rectángulos, todo dentro del área de colocación, retazos con el
mínimo de RN-06 y la identidad A_material = A_piezas + A_retazos + A_merma.

Uso (desde la raíz del repositorio):
    python optimizacion_cortes/demo/verificar_caso_maestro.py            # imprime tabla Markdown
    python optimizacion_cortes/demo/verificar_caso_maestro.py --json out.json  # o una corrida exportada
"""
from __future__ import annotations

import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
FROZEN = os.path.join(REPO, "doc", "evidencia", "caso_maestro")

KERF, TRIM, LMIN, AMIN = 2.0, 5.0, 60.0, 40.0
EDGE = TRIM + KERF  # separación de refilado "adicional": 5 + 2 = 7 mm

# ----------------------------------------------- 1. cálculo a mano (en mm y mm²)
HAND = {
    "C-0001": {
        "hojas": {
            # hoja: (lote, ancho, alto, A_piezas, A_retazos)
            "H001": ("MQ-MA-240", 240, 160, 2 * 100 * 120, 0),
            "H002": ("MQ-BL-240", 240, 160, 2 * 110 * 70 + 150 * 60, 74 * 74),
        },
        "orden_terminacion": ["OP-102", "OP-101", "OP-103"],
    },
    "C-0002": {
        "hojas": {"H001": ("RZ-C-0001-001", 74, 74, 50 * 40, 0)},
        "orden_terminacion": ["OP-104"],
    },
}
# Medidas de cada pieza según la orden (y el despiece didáctico de OP-101:
# W/paneles = 220/2 = 110; H - holgura_alto = 80 - 10 = 70; cantidad = paneles = 2)
PIECES = {"OP-101": (110, 70), "OP-102": (100, 120), "OP-103": (150, 60), "OP-104": (50, 40)}

# Tolerancias (se justifican en doc/CASO_MAESTRO_PROTOTIPO.md, sección 6)
TOL_NUM_MM2 = 1e-6     # aritmética de punto flotante: web vs. mano
TOL_NUM_PCT = 1e-9
TOL_FIS_MM = 1.0       # medición física de longitudes con regla milimétrica y cúter


def gap_ok(a, b, k):
    """Dos rectángulos (x, y, w, h) están separados al menos k en X o en Y."""
    ax0, ay0, aw, ah = a
    bx0, by0, bw, bh = b
    sep_x = max(bx0 - (ax0 + aw), ax0 - (bx0 + bw))
    sep_y = max(by0 - (ay0 + ah), ay0 - (by0 + bh))
    return sep_x >= k - 1e-9 or sep_y >= k - 1e-9


def load_measurements():
    path = os.path.join(FROZEN, "mediciones_fisicas.csv")
    out = {}
    if not os.path.exists(path):
        return out
    with open(path, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if (r.get("medido_mm") or "").strip():
                out[r["elemento"].strip()] = float(r["medido_mm"].replace(",", "."))
    return out


def verify(label: str, run: dict, measured: dict) -> tuple[list, list]:
    rows, problems = [], []
    hand = HAND[label]
    if [s["hoja_id"] for s in run["hojas"]] != list(hand["hojas"]):
        problems.append(f"{label}: hojas distintas a las esperadas")

    def row(elem, exp, web, tol, unit, fisico=False):
        phys_key = f"{label} {elem}" if fisico else None
        diff = abs(exp - web)
        ok = diff <= tol
        if not ok:
            problems.append(f"{label} {elem}: esperado {exp}, web {web}")
        med = measured.get(phys_key) if phys_key else None
        if phys_key:
            fis = "PENDIENTE" if med is None else f"{med:g}"
            fres = "PENDIENTE" if med is None else ("OK" if abs(med - exp) <= TOL_FIS_MM else "FUERA")
        else:
            fis, fres = "no aplica", ""
        rows.append((f"{label} {elem}", f"{exp:g} {unit}", f"{web:g} {unit}", fis, f"{diff:g}",
                     f"±{tol:g} {unit}" + (f" / físico ±{TOL_FIS_MM:g} mm" if phys_key else ""),
                     ("OK" if ok else "FALLA") + (f" · físico {fres}" if phys_key else "")))

    tot = {"A_mat": 0.0, "A_p": 0.0, "A_r": 0.0}
    for s in run["hojas"]:
        lote, W, H, ap, ar = hand["hojas"][s["hoja_id"]]
        hid = s["hoja_id"]
        if s["codigo"] != lote:
            problems.append(f"{label} {hid}: lote {s['codigo']} != {lote}")
        row(f"{hid} ancho", W, s["ancho"], 0, "mm", fisico=True)
        row(f"{hid} alto", H, s["alto"], 0, "mm", fisico=True)
        rects = []
        for n, p in enumerate(s["piezas"], start=1):
            w0, h0 = PIECES[p["orden"]]
            if (p["ancho_pieza"], p["alto_pieza"]) != (w0, h0):
                problems.append(f"{label} {hid} #{n}: medidas {p['ancho_pieza']}x{p['alto_pieza']} != {w0}x{h0}")
            dims = (h0, w0) if p["rotada"] else (w0, h0)
            if (p["ancho"], p["alto"]) != dims:
                problems.append(f"{label} {hid} #{n}: colocación con medidas alteradas")
            if p["rotada"] and s["veta_direccional"]:
                problems.append(f"{label} {hid} #{n}: pieza girada en hoja con veta (RN-02)")
            row(f"{hid} #{n} {p['orden']} ancho", w0, p["ancho_pieza"], 0, "mm", fisico=True)
            row(f"{hid} #{n} {p['orden']} alto", h0, p["alto_pieza"], 0, "mm", fisico=True)
            rects.append((p["x"], p["y"], p["ancho"], p["alto"]))
        for r in s["retazos"]:
            if not (max(r["ancho"], r["alto"]) >= LMIN and min(r["ancho"], r["alto"]) >= AMIN):
                problems.append(f"{label} {hid}: retazo menor que {LMIN}x{AMIN}")
            rects.append((r["x"], r["y"], r["ancho"], r["alto"]))
            row(f"{hid} retazo ancho", 74, r["ancho"], 0, "mm", fisico=True)
            row(f"{hid} retazo alto", 74, r["alto"], 0, "mm", fisico=True)
        for i, a in enumerate(rects):
            x, y, w, h = a
            if x < EDGE - 1e-9 or y < EDGE - 1e-9 or x + w > W - EDGE + 1e-9 or y + h > H - EDGE + 1e-9:
                problems.append(f"{label} {hid}: elemento {i} fuera del área de colocación")
            for b in rects[i + 1:]:
                if not gap_ok(a, b, KERF):
                    problems.append(f"{label} {hid}: separación menor al kerf entre {a} y {b}")
        A = W * H
        am = A - ap - ar  # merma por diferencia: nada se cuenta dos veces
        row(f"{hid} A_material", A, s["area"], TOL_NUM_MM2, "mm²")
        row(f"{hid} A_piezas", ap, s["area_piezas"], TOL_NUM_MM2, "mm²")
        row(f"{hid} A_retazos", ar, s["area_retazos"], TOL_NUM_MM2, "mm²")
        row(f"{hid} A_merma", am, s["area_merma"], TOL_NUM_MM2, "mm²")
        row(f"{hid} aprovechamiento", 100 * ap / A, s["aprovechamiento"], TOL_NUM_PCT, "%")
        row(f"{hid} merma", 100 * am / A, s["merma"], TOL_NUM_PCT, "%")
        tot["A_mat"] += A
        tot["A_p"] += ap
        tot["A_r"] += ar
    m = run["metricas"]
    A, ap, ar = tot["A_mat"], tot["A_p"], tot["A_r"]
    am = A - ap - ar
    row("GLOBAL A_material", A, m["area_material"], TOL_NUM_MM2, "mm²")
    row("GLOBAL A_piezas", ap, m["area_piezas"], TOL_NUM_MM2, "mm²")
    row("GLOBAL A_retazos", ar, m["area_retazos"], TOL_NUM_MM2, "mm²")
    row("GLOBAL A_merma", am, m["area_merma"], TOL_NUM_MM2, "mm²")
    row("GLOBAL aprovechamiento", 100 * ap / A, m["aprovechamiento"], TOL_NUM_PCT, "%")
    row("GLOBAL retazos", 100 * ar / A, m["pct_retazos"], TOL_NUM_PCT, "%")
    row("GLOBAL merma", 100 * am / A, m["merma_neta"], TOL_NUM_PCT, "%")
    # adherencia: orden de terminación sobre la secuencia de hojas
    fin = {}
    for s in run["hojas"]:
        for p in s["piezas"]:
            fin[p["orden"]] = max(fin.get(p["orden"], 0), s["secuencia"])
    queue = [o["numero"] for o in sorted(run["ordenes"], key=lambda o: o["posicion"])]
    seq = sorted(fin, key=lambda o: (fin[o], queue.index(o)))
    if seq != hand["orden_terminacion"]:
        problems.append(f"{label}: orden de terminación {seq} != {hand['orden_terminacion']}")
    on_time = sum(1 for o in seq if seq.index(o) - queue.index(o) - int(run["parametros"]["ventana_tolerancia"]) <= 0)
    row("GLOBAL adherencia", 100.0 * on_time / len(seq), m["adherencia_cola"], TOL_NUM_PCT, "%")
    return rows, problems


def main():
    measured = load_measurements()
    all_rows, all_problems = [], []
    for label in ("C-0001", "C-0002"):
        with open(os.path.join(FROZEN, f"{label}.json"), encoding="utf-8") as f:
            run = json.load(f)
        rows, probs = verify(label, run, measured)
        all_rows += rows
        all_problems += probs
    print("| Elemento | Esperado a mano | Calculado por web | Medido físicamente | Diferencia (mano−web) | Tolerancia | Resultado |")
    print("|---|---|---|---|---|---|---|")
    for r in all_rows:
        print("| " + " | ".join(r) + " |")
    print()
    if all_problems:
        print("PROBLEMAS:")
        for p in all_problems:
            print(" -", p)
        sys.exit(1)
    print(f"Verificación independiente: {len(all_rows)} comparaciones mano-web correctas; geometría "
          f"(kerf {KERF:g} mm, borde {EDGE:g} mm, retazos >= {LMIN:g}x{AMIN:g}) correcta.")
    pend = sum(1 for r in all_rows if "PENDIENTE" in r[3])
    if pend:
        print(f"Mediciones físicas pendientes: {pend} (llenar doc/evidencia/caso_maestro/mediciones_fisicas.csv).")


if __name__ == "__main__":
    main()
