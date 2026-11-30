"""Acomodo de referencia (baseline) para comparar contra el algoritmo genético.

TIPO: baseline DIDÁCTICO y ALGORÍTMICO. No es el promedio histórico del corte
manual de SprintWindow (ese dato no existe en el repositorio). Sirve para
comparar con las MISMAS entradas y las MISMAS reglas (RN-01 material, RN-02
veta por hoja, RN-03 kerf y refilado, RN-05 cortes de borde a borde, RN-06
retazos mínimos, RF-03 retazos primero).

Imita una práctica manual sencilla de "corte por franjas" (anaquel o shelf):
- Recorre las órdenes en el orden de la cola y sus piezas en el orden capturado.
- La pieza va con su veta a lo largo del eje X; solo se gira si NO cabe así y la
  hoja no tiene veta direccional.
- Llena franjas horizontales de izquierda a derecha. La altura de la franja es
  la de su primera pieza. Si no cabe en la franja, abre otra encima; si no
  cabe en la hoja, abre una hoja nueva.
- Hojas: primero el retazo más pequeño que aloje la pieza; después las hojas
  nuevas en el orden en que están registradas en el inventario (id de lote).
- Todo patrón por franjas es cortable en guillotina (dos etapas).

Este código NO reutiliza los decodificadores de packing.py: se escribió aparte
para que la comparación no dependa del mismo algoritmo. Las hojas resultantes
se validan con validate.check_layout antes de usarse.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .packing import EPS, PackParams, Placement, Rect, SheetLayout, SheetUnit, _qualifies

BASELINE_LABEL = ("Baseline didáctico por franjas (orden de cola, sin optimizar). "
                  "No es el histórico real de corte manual.")


@dataclass
class _Shelf:
    y: float  # coordenada inflada (relativa al inicio del área de colocación)
    h: float  # altura inflada de la franja
    x: float = 0.0  # cursor inflado
    items: list = field(default_factory=list)  # (x, w_inflado, h_inflado)


class _ShelfSheet:
    def __init__(self, unit: SheetUnit, p: PackParams):
        self.unit = unit
        self.p = p
        self.Wb = unit.w - 2 * p.edge + p.kerf
        self.Hb = unit.h - 2 * p.edge + p.kerf
        self.shelves: list[_Shelf] = []
        self.layout = SheetLayout(unit)

    def _top(self) -> float:
        return self.shelves[-1].y + self.shelves[-1].h if self.shelves else 0.0

    def try_place(self, idx: int, w: float, h: float, allow_rot: bool) -> bool:
        k = self.p.kerf
        options = [(w, h, False)]
        if allow_rot and abs(w - h) > EPS:
            options.append((h, w, True))
        # 1) en la franja actual, sin girar y después girada
        if self.shelves:
            s = self.shelves[-1]
            for pw, ph, rot in options:
                if s.x + pw + k <= self.Wb + EPS and ph + k <= s.h + EPS:
                    self._put(s, idx, pw, ph, rot)
                    return True
        # 2) en una franja nueva
        for pw, ph, rot in options:
            if pw + k <= self.Wb + EPS and self._top() + ph + k <= self.Hb + EPS:
                s = _Shelf(self._top(), ph + k)
                self.shelves.append(s)
                self._put(s, idx, pw, ph, rot)
                return True
        return False

    def _put(self, s: _Shelf, idx, pw, ph, rot):
        e = self.p.edge
        self.layout.placements.append(Placement(idx, s.x + e, s.y + e, pw, ph, rot))
        s.items.append((s.x, pw + self.p.kerf, ph + self.p.kerf))
        s.x += pw + self.p.kerf

    def offcuts(self) -> list[Rect]:
        """Sobrantes rectangulares disjuntos que califican como retazo (RN-06):
        encima de cada pieza dentro de su franja, a la derecha de cada franja y
        la banda superior completa. Cada uno respeta el kerf respecto a sus
        vecinos porque se mide en coordenadas infladas."""
        p, k, e = self.p, self.p.kerf, self.p.edge
        free = []
        for s in self.shelves:
            for x, iw, ih in s.items:
                if s.h - ih > EPS:
                    free.append((x, s.y + ih, iw, s.h - ih))
            if self.Wb - s.x > EPS:
                free.append((s.x, s.y, self.Wb - s.x, s.h))
        top = self._top()
        if self.Hb - top > EPS:
            free.append((0.0, top, self.Wb, self.Hb - top))
        out = []
        for fx, fy, fw, fh in free:
            rw, rh = fw - k, fh - k
            if rw > EPS and rh > EPS and _qualifies(rw, rh, p):
                out.append(Rect(fx + e, fy + e, rw, rh))
        return out


def shelf_pack(items, units: list[SheetUnit], p: PackParams):
    """items: lista de (idx, w, h) en el orden de la cola, con la veta sobre X.
    units: inventario del material en el orden de registro.
    Devuelve (layouts, unplaced)."""
    offcuts = sorted((u for u in units if u.is_offcut), key=lambda u: (u.w * u.h, u.uid))
    sheets = [u for u in units if not u.is_offcut]
    remaining = offcuts + sheets
    open_: list[_ShelfSheet] = []
    unplaced = []
    for idx, w, h in items:
        if any(s.try_place(idx, w, h, p.can_rotate(s.unit)) for s in open_):
            continue
        placed = False
        for j, u in enumerate(remaining):
            s = _ShelfSheet(u, p)
            if s.try_place(idx, w, h, p.can_rotate(u)):
                open_.append(s)
                remaining.pop(j)
                placed = True
                break
        if not placed:
            unplaced.append(idx)
    for s in open_:
        s.layout.offcuts = s.offcuts()
    return [s.layout for s in open_], unplaced
