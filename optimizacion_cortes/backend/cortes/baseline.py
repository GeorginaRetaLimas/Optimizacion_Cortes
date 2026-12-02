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
para que la comparación no dependa del mismo algoritmo. Lo único compartido es
lo POSTERIOR al acomodo: la clasificación de sobrantes en retazo o merma
(retazos.classify_offcuts, idéntica para el AG y el baseline) y la validación
geométrica (validate.check_layout).

Corrección del 1 de diciembre de 2026: antes el baseline clasificaba sus
sobrantes con una regla propia (el hueco encima de cada pieza dentro de su
franja y el resto a la derecha de cada franja, por separado). Huecos cortables
que abarcan varias piezas de la franja quedaban como merma, mientras que el
plan del AG sí los consolidaba. Eso inflaba la reducción de merma mostrada.
"""
from __future__ import annotations

from dataclasses import dataclass

from .packing import EPS, PackParams, Placement, SheetLayout, SheetUnit
from .retazos import reclassify

BASELINE_LABEL = ("Baseline didáctico por franjas (orden de cola, sin optimizar). "
                  "No es el histórico real de corte manual.")


@dataclass
class _Shelf:
    y: float  # coordenada inflada (relativa al inicio del área de colocación)
    h: float  # altura inflada de la franja
    x: float = 0.0  # cursor inflado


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
        s.x += pw + self.p.kerf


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
    # RN-06: los sobrantes se clasifican con la MISMA función que el plan del
    # AG (retazos.classify_offcuts); sólo depende de la geometría final.
    layouts = reclassify([s.layout for s in open_], p)
    return layouts, unplaced
