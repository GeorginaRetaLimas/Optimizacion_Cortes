"""Validaciones geométricas (RNF-04, RN-01, RN-02, RN-03, RN-05, RN-06).

Se usan en las pruebas automáticas y también antes de devolver cada corrida:
si alguna falla, la corrida se rechaza en lugar de entregar un plano inválido.

Invariantes que se comprueban en cada hoja:
- cada pieza aparece una sola vez y conserva sus medidas (o las intercambia
  solo si está marcada como rotada);
- piezas Y retazos quedan dentro del área de colocación [edge, W-edge] x
  [edge, H-edge] (ver packing.PackParams.edge y el parámetro separacion_refilado);
- entre cualquier par de elementos (pieza o retazo) hay al menos el kerf;
- ningún retazo es menor que L_min x A_min (RN-06);
- no hay piezas giradas en hojas con veta direccional (RN-02);
- la suma de áreas de piezas no excede el área neta útil;
- en modo guillotina, el patrón se puede separar con cortes de borde a borde.
"""
from __future__ import annotations

from .packing import EPS, PackParams, SheetLayout, _qualifies


def _rects(layout: SheetLayout, k: float):
    """Rectángulos 'inflados' con kerf a la derecha y arriba."""
    rs = [(pl.x, pl.y, pl.w + k, pl.h + k) for pl in layout.placements]
    rs += [(o.x, o.y, o.w + k, o.h + k) for o in layout.offcuts]
    return rs


def _overlap(a, b) -> bool:
    return (a[0] < b[0] + b[2] - EPS and b[0] < a[0] + a[2] - EPS
            and a[1] < b[1] + b[3] - EPS and b[1] < a[1] + a[3] - EPS)


def _outside(x, y, w, h, u, e) -> bool:
    return (x < e - EPS or y < e - EPS or x + w > u.w - e + EPS or y + h > u.h - e + EPS
            or w <= EPS or h <= EPS)


def check_layout(layout: SheetLayout, p: PackParams, pieces=None) -> list[str]:
    errors: list[str] = []
    u = layout.unit
    uid = u.uid
    e = p.edge
    if layout.used_area > (u.w - 2 * e) * (u.h - 2 * e) + EPS:
        errors.append(f"{uid}: el área de piezas excede el área neta útil")
    seen: set[int] = set()
    for pl in layout.placements:
        if pl.piece in seen:
            errors.append(f"{uid}: la pieza {pl.piece} aparece más de una vez")
        seen.add(pl.piece)
        if _outside(pl.x, pl.y, pl.w, pl.h, u, e):
            errors.append(f"{uid}: la pieza {pl.piece} sale del área útil")
        if pieces is not None:
            pc = pieces[pl.piece]
            exp = (pc.h, pc.w) if pl.rotated else (pc.w, pc.h)
            if abs(pl.w - exp[0]) > EPS or abs(pl.h - exp[1]) > EPS:
                errors.append(f"{uid}: dimensiones alteradas en pieza {pl.piece}")
        if pl.rotated and not p.can_rotate(u):
            errors.append(f"{uid}: pieza {pl.piece} rotada sobre textura direccional")
    for n, o in enumerate(layout.offcuts):
        if _outside(o.x, o.y, o.w, o.h, u, e):
            errors.append(f"{uid}: el retazo {n} sale del área útil")
        if not _qualifies(o.w, o.h, p):
            errors.append(f"{uid}: el retazo {n} ({o.w:g} x {o.h:g}) es menor que el mínimo")
    rs = _rects(layout, p.kerf)
    for i in range(len(rs)):
        for j in range(i + 1, len(rs)):
            if _overlap(rs[i], rs[j]):
                errors.append(f"{uid}: solapamiento o separación menor al kerf "
                              f"entre elementos {i} y {j}")
    if p.guillotine and not is_guillotine(rs, e, e, u.w - e + p.kerf, u.h - e + p.kerf):
        errors.append(f"{uid}: el patrón no es cortable en guillotina")
    return errors


def check_solution(layouts, unplaced, n_pieces: int) -> list[str]:
    """Conteo global: cada pieza del subproblema está colocada exactamente una
    vez o figura como no colocada, nunca ambas ni ninguna."""
    placed = [pl.piece for l in layouts for pl in l.placements]
    allp = sorted(placed + list(unplaced))
    if allp != list(range(n_pieces)):
        return [f"conteo de piezas inconsistente: {len(placed)} colocadas + {len(unplaced)} "
                f"sin colocar para {n_pieces} requeridas"]
    return []


def is_guillotine(rects, x0, y0, x1, y1) -> bool:
    """Comprueba recursivamente que exista una secuencia de cortes de borde a
    borde que separe todos los rectángulos (coordenadas infladas)."""
    if len(rects) <= 1:
        return True
    for axis in (0, 1):
        lo, hi = (x0, x1) if axis == 0 else (y0, y1)
        cuts = sorted({r[axis] + r[axis + 2] for r in rects})
        for c in cuts:
            if c <= lo + EPS or c >= hi - EPS:
                continue
            a = [r for r in rects if r[axis] + r[axis + 2] <= c + EPS]
            b = [r for r in rects if r[axis] >= c - EPS]
            if len(a) + len(b) == len(rects) and a and b:
                if axis == 0:
                    return (is_guillotine(a, x0, y0, c, y1)
                            and is_guillotine(b, c, y0, x1, y1))
                return (is_guillotine(a, x0, y0, x1, c)
                        and is_guillotine(b, x0, c, x1, y1))
    return False
