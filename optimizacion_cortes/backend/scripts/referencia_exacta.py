"""Referencia EXACTA e INDEPENDIENTE para casos muy pequeños (<= 6 piezas).

No importa nada del paquete `cortes`: sirve para comprobar al motor con otro
método. Resuelve: ¿cuál es el MENOR área de material (hojas completas) con la
que se pueden cortar todas las piezas respetando kerf, refilado, veta y corte
guillotina? La respuesta se obtiene por enumeración completa:

1. Se enumeran todas las combinaciones de hojas disponibles, de menor a mayor
   área total.
2. Para cada combinación se prueban todas las formas de repartir las piezas
   entre esas hojas (cada hoja recibe al menos una pieza).
3. Cada reparto se comprueba con un verificador exacto de corte guillotina:
   un conjunto de piezas cabe en un rectángulo si existe un corte de borde a
   borde (vertical u horizontal) que lo divida en dos partes que caben cada
   una en su lado. Se prueban todas las divisiones y todas las posiciones de
   corte relevantes (sumas de medidas de piezas).

Modelo del kerf (el mismo de la ERS, pero programado aparte): cada pieza ocupa
(w + k) x (h + k) dentro de una caja de (W - 2e + k) x (H - 2e + k), donde e es
la distancia del borde a la zona de colocación (refilado, más kerf si la
separación de refilado es "adicional"). Así entre piezas vecinas queda >= k.

Uso como programa:  python scripts/referencia_exacta.py
"""
from __future__ import annotations

import itertools
from functools import lru_cache

EPS = 1e-9


def solve(pieces, sheets, kerf, trim, trim_kerf=True):
    """pieces: [(w, h)] con la veta sobre X.  sheets: [(nombre, W, H, cantidad, direccional)].
    Devuelve (area_minima, [(nombre_hoja, [indices de pieza])]) o (None, None)."""
    e = trim + (kerf if trim_kerf else 0.0)
    n = len(pieces)
    inflated = [(w + kerf, h + kerf) for w, h in pieces]
    units = []
    for name, W, H, qty, directional in sheets:
        for _ in range(qty):
            units.append((name, W, H, directional))
    # combinaciones de unidades (multiconjuntos por tipo), ordenadas por área
    types = sorted({(u[0], u[1], u[2], u[3]) for u in units})
    counts = {t: sum(1 for u in units if u == t) for t in types}
    combos = []
    for ks in itertools.product(*[range(counts[t] + 1) for t in types]):
        if 0 < sum(ks) <= n:
            area = sum(k * t[1] * t[2] for k, t in zip(ks, types))
            combos.append((area, ks))
    combos.sort()

    @lru_cache(maxsize=None)
    def fits(mask: int, X: float, Y: float, rot: bool) -> bool:
        idx = [i for i in range(n) if mask >> i & 1]
        if len(idx) == 1:
            w, h = inflated[idx[0]]
            return (w <= X + EPS and h <= Y + EPS) or (rot and h <= X + EPS and w <= Y + EPS)
        area = sum(inflated[i][0] * inflated[i][1] for i in idx)
        if area > X * Y + EPS:
            return False
        # posiciones de corte candidatas: sumas de medidas infladas de subconjuntos
        dims = set()
        for i in idx:
            dims.add(inflated[i][0])
            dims.add(inflated[i][1])
        sub = mask
        while sub:
            sub = (sub - 1) & mask
            if not sub or sub == mask:
                continue
            rest = mask ^ sub
            if sub > rest:  # cada partición una vez
                continue
            for c in _cuts(sub, X):
                if fits(sub, c, Y, rot) and fits(rest, X - c, Y, rot):
                    return True
                if fits(rest, c, Y, rot) and fits(sub, X - c, Y, rot):
                    return True
            for c in _cuts(sub, Y):
                if fits(sub, X, c, rot) and fits(rest, X, Y - c, rot):
                    return True
                if fits(rest, X, c, rot) and fits(sub, X, Y - c, rot):
                    return True
        return False

    def _cuts(mask, limit):
        idx = [i for i in range(n) if mask >> i & 1]
        vals = {0.0}
        for i in idx:
            vals = {v + d for v in vals for d in inflated[i]} | vals
        return sorted(v for v in vals if EPS < v < limit - EPS)

    for area, ks in combos:
        chosen = []
        for k, t in zip(ks, types):
            chosen += [t] * k
        m = len(chosen)
        # repartir piezas entre las m hojas (asignación de cada pieza a una hoja)
        for assign in itertools.product(range(m), repeat=n):
            if len(set(assign)) != m:
                continue
            ok = True
            for j, (name, W, H, directional) in enumerate(chosen):
                mask = sum(1 << i for i in range(n) if assign[i] == j)
                if not fits(mask, W - 2 * e + kerf, H - 2 * e + kerf, not directional):
                    ok = False
                    break
            if ok:
                plan = [(chosen[j][0], [i for i in range(n) if assign[i] == j]) for j in range(m)]
                return area, plan
    return None, None


if __name__ == "__main__":
    # Hallazgo 5 de la auditoría: pieza 100x100, hojas 500x500 y 3000x2000
    print(solve([(100, 100)], [("A", 500, 500, 1, False), ("B", 3000, 2000, 1, False)], 3, 10))
