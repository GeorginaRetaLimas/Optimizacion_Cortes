"""RN-06: clasificación de sobrantes COMÚN a todos los métodos de acomodo.

Por qué existe (corrección del 1 de diciembre de 2026):
antes, el plan del algoritmo genético consolidaba sus retazos con una rutina
y el baseline por franjas usaba otra (sólo miraba el hueco encima de cada pieza
y a la derecha de cada franja). Un mismo hueco cortable podía contarse como
retazo en un plan y como merma en el otro, lo que exageraba la reducción de
merma mostrada en la comparación.

Ahora la clasificación es una función ÚNICA de la geometría final:

    classify_offcuts(layout, p)

- Sólo lee la hoja (ancho, alto) y la posición/medida de cada pieza colocada.
  No sabe qué método produjo el acomodo ni mueve ninguna pieza.
- Usa los mismos parámetros para todos: kerf, refilado, separación del
  refilado (`p.edge`), mínimos L_min x A_min y modo de corte.
- En guillotina, cada retazo aceptado debe dejar el patrón completo
  (piezas + retazos) cortable de borde a borde (`validate.is_guillotine`).
- Es determinista: el mismo acomodo da exactamente los mismos retazos, áreas y
  porcentajes, sin importar si lo produjo el AG o el baseline.

Los métodos de acomodo siguen siendo independientes (packing.decode y
baseline.shelf_pack); sólo comparten esta clasificación y la validación
geométrica posterior (validate.check_layout).

Coordenadas "infladas": cada pieza se modela como (w+k) x (h+k) dentro de una
caja de (W-2·edge+k) x (H-2·edge+k) cuyo origen es el inicio del área de
colocación. Un rectángulo vacío inflado de w x h equivale a un retazo real de
(w-k) x (h-k): el kerf del corte que lo separa de su vecino.
"""
from __future__ import annotations

from .packing import EPS, PackParams, Rect, SheetLayout, _MaxRectsBin, _qualifies


def _qualifying(free, p: PackParams):
    k = p.kerf
    return [f for f in free if f[2] - k > EPS and f[3] - k > EPS
            and _qualifies(f[2] - k, f[3] - k, p)]


def _with(base: _MaxRectsBin, rects) -> _MaxRectsBin:
    """Copia de `base` con `rects` marcados como ocupados."""
    b = _MaxRectsBin(base.W, base.H)
    b.free = list(base.free)
    for r in rects:
        b.place(*r)
    return b


def _area(r) -> float:
    return r[2] * r[3]


class _TooBig(Exception):
    pass


def _best_leaves(used, W, H, p: PackParams, limit: int = 40000):
    """Mejor descomposición en cortes de borde a borde (programación dinámica).

    Recorre los cortes posibles (en los bordes inflados de las piezas) y, para
    cada región, elige el que maximiza el área de las regiones vacías que
    califican como retazo. Sólo depende de la geometría final. Las regiones
    vacías resultantes son disjuntas y, junto con las piezas, forman un patrón
    guillotina. Si el número de regiones supera `limit`, devuelve None (el
    llamador usa entonces la búsqueda voraz).

    Como el árbol de cortes del decodificador guillotina también corta en
    bordes de piezas, esta búsqueda nunca recupera menos que la lectura
    directa de ese árbol.
    """
    k = p.kerf
    lmin = max(p.offcut_min_long, p.offcut_min_short) + k
    smin = min(p.offcut_min_long, p.offcut_min_short) + k
    min_area = lmin * smin
    memo: dict = {}

    def empty_value(w, h):
        if w - k > EPS and h - k > EPS and _qualifies(w - k, h - k, p):
            return (w - k) * (h - k)
        return 0.0

    def solve(x0, y0, x1, y1, rects):
        key = (round(x0, 6), round(y0, 6), round(x1, 6), round(y1, 6))
        if key in memo:
            return memo[key]
        if len(memo) > limit:
            raise _TooBig()
        w, h = x1 - x0, y1 - y0
        if w <= EPS or h <= EPS:
            res = (0.0, [])
        elif not rects:
            v = empty_value(w, h)
            res = (v, [(x0, y0, w, h)] if v > 0 else [])
        elif (w * h - sum(_area(r) for r in rects) + EPS < min_area
              or max(w, h) + EPS < lmin or min(w, h) + EPS < smin):
            res = (0.0, [])  # aquí no cabe ningún retazo
        else:
            best = None
            for axis in (0, 1):
                lo, hi = (x0, x1) if axis == 0 else (y0, y1)
                cuts = sorted({r[axis] for r in rects} | {r[axis] + r[axis + 2] for r in rects})
                for c in cuts:
                    if c <= lo + EPS or c >= hi - EPS:
                        continue
                    a = [r for r in rects if r[axis] + r[axis + 2] <= c + EPS]
                    b = [r for r in rects if r[axis] >= c - EPS]
                    if len(a) + len(b) != len(rects):
                        continue
                    if axis == 0:
                        ra, rb = solve(x0, y0, c, y1, a), solve(c, y0, x1, y1, b)
                    else:
                        ra, rb = solve(x0, y0, x1, c, a), solve(x0, c, x1, y1, b)
                    tot = round(ra[0] + rb[0], 6)
                    if best is None or tot > best[0]:
                        best = (tot, ra[1] + rb[1])
            res = best if best is not None else (0.0, [])
        memo[key] = res
        return res

    try:
        return solve(0.0, 0.0, W, H, list(used))[1]
    except (_TooBig, RecursionError):
        return None


def _guillotine_choice(used, W, H, p: PackParams):
    from .validate import is_guillotine  # import local: validate importa packing

    k = p.kerf
    base = _with(_MaxRectsBin(W, H), used)
    if not _qualifying(base.free, p):
        return []  # ningún hueco alcanza el mínimo: nada que buscar
    leaves = _best_leaves(used, W, H, p)
    direct = sorted(leaves or [], key=lambda r: (-_area(r), r[1], r[0]))

    def trimmed(cands, occupied):
        """Variantes de cada hueco maximal recortadas hasta líneas de corte
        (bordes de piezas y retazos): un hueco que cruza una línea de corte no
        se puede sacar entero, pero sí la parte de un lado."""
        xs = {v for r in occupied for v in (r[0], r[0] + r[2])}
        ys = {v for r in occupied for v in (r[1], r[1] + r[3])}
        out = set()
        for cx, cy, cw, ch in cands:
            xv = [(cx, cw)] + [(a, b - a) for x in xs if cx + EPS < x < cx + cw - EPS
                               for a, b in ((cx, x), (x, cx + cw))]
            yv = [(cy, ch)] + [(a, b - a) for y in ys if cy + EPS < y < cy + ch - EPS
                               for a, b in ((cy, y), (y, cy + ch))]
            for x, w in xv:
                for y, h in yv:
                    out.add((x, y, w, h))
        return _qualifying(out, p)

    def greedy(start):
        sel = list(start)
        b = _with(base, sel)
        while True:
            maximal = _qualifying(b.free, p)
            if not maximal:
                return sel
            found = None
            for cands in (maximal, lambda: trimmed(maximal, used + sel)):
                cands = cands() if callable(cands) else cands
                for c in sorted(cands, key=lambda r: (-_area(r), r[1], r[0], r[2], r[3])):
                    if is_guillotine(used + sel + [c], 0.0, 0.0, W, H):
                        found = c
                        break
                if found:
                    break
            if found is None:
                return sel
            sel.append(found)
            b.place(*found)

    def score(sel):
        # mayor área recuperable; empate: menos retazos (más grandes)
        return (round(sum((r[2] - k) * (r[3] - k) for r in sel), 6), -len(sel))

    return max((direct, greedy([]), greedy(direct)), key=score)


def _free_choice(used, W, H, p: PackParams):
    """Anidamiento libre: se toma de forma voraz el mayor rectángulo vacío
    maximal que califica, se marca como ocupado y se repite."""
    b = _with(_MaxRectsBin(W, H), used)
    out = []
    while True:
        cands = _qualifying(b.free, p)
        if not cands:
            return out
        best = max(cands, key=lambda r: (_area(r), -r[1], -r[0]))
        out.append(best)
        b.place(*best)


def classify_offcuts(layout: SheetLayout, p: PackParams) -> list[Rect]:
    """Retazos recuperables (coordenadas reales, mm) de un acomodo terminado.

    Función pura de (hoja, piezas colocadas, parámetros). No modifica `layout`.
    """
    k, e = p.kerf, p.edge
    W = layout.unit.w - 2 * e + k
    H = layout.unit.h - 2 * e + k
    if W <= EPS or H <= EPS:
        return []
    used = sorted((pl.x - e, pl.y - e, pl.w + k, pl.h + k) for pl in layout.placements)
    chosen = _guillotine_choice(used, W, H, p) if p.guillotine else _free_choice(used, W, H, p)
    return [Rect(fx + e, fy + e, fw - k, fh - k) for fx, fy, fw, fh in chosen]


def reclassify(layouts, p: PackParams):
    """Aplica classify_offcuts a cada hoja (las piezas no se tocan)."""
    for l in layouts:
        l.offcuts = classify_offcuts(l, p)
    return layouts
