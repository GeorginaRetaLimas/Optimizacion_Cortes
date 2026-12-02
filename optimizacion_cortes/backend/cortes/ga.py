"""Algoritmo genético (sección 4 de la ERS).

- Cromosoma: permutación de genes (ID_Pieza, Estado_Rotación) + decodificador
  constructivo (BLF / guillotina recursiva, ver packing.py).
- Aptitud (minimizar). Dos modos, parámetro `modo_aptitud`:
  * "ers" (fórmula literal de la sección 4.2):
      F = w1 * sum_j(A_merma_j / A_hoja_j) + w2 * sum_i(P_i * dT_i) - w3 * sum_k(A_retazo_k)
    con A_retazo en m² (la ERS no fija la unidad; ver el reporte técnico, sección 4).
  * "normalizada" (valor por defecto, desviación documentada):
      F = w1 * sum_j(A_merma_j / A_hoja_j)
        + w2 * sum_i(P_i * dT_i) / sum_i(P_i)
        - w3 * sum_k(A_retazo_k) / sum_j(A_hoja_j)
        + w4 * (sum_j(A_hoja_j) / sum(A_piezas) - 1)     (consumo de material)
  En ambos modos se suma 1000 * (área sin colocar / área requerida) si
  `penalizar_faltantes` está activo (no viene en la ERS; ver DECISIONES.md).
- dT_i dentro del AG se mide en la secuencia LOCAL del subproblema de material
  y se escala por (órdenes totales / órdenes del material) para aproximar el
  atraso en la cola global antes de descontar la ventana de tolerancia. La
  métrica que se reporta se recalcula sobre la secuencia global final
  (optimizer.queue_adherence).
- Selección por torneo determinístico (k=3) con elitismo (5 %).
- Cruce OX o PMX. Mutación swap, inversión y alternancia de rotación.
- Parada por G_max, estancamiento o T_max (más un plazo global de la corrida).
"""
from __future__ import annotations

import math
import random
import time
from dataclasses import dataclass, field

from .packing import PackParams, Piece, SheetUnit, decode

UNPLACED_PENALTY = 1000.0


@dataclass
class GAParams:
    population: int = 60
    generations: int = 300  # G_max
    stagnation: int = 60  # X generaciones sin mejora
    time_limit: float = 20.0  # T_max (segundos)
    elite_frac: float = 0.05
    tournament_k: int = 3
    crossover: str = "OX"  # "OX" | "PMX"
    crossover_rate: float = 0.9
    mutation_rate: float = 0.3
    seed: int | None = None
    deadline: float | None = None  # instante time.monotonic() límite de toda la corrida


@dataclass
class FitnessParams:
    w1: float = 1.0  # merma
    w2: float = 0.5  # desplazamiento en la cola
    w3: float = 0.3  # bonificación de retazos
    w4: float = 1.0  # consumo de material (ver doc/DECISIONES.md)
    window: int = 2  # ventana de tolerancia (posiciones) de RN-04
    urgent_weight: float = 3.0  # P_i de una orden urgente (normal = 1)
    # Factor para aproximar el atraso GLOBAL a partir del atraso dentro del
    # material: (órdenes totales en la cola) / (órdenes de este material).
    disp_scale: float = 1.0
    mode: str = "normalizada"  # "normalizada" | "ers"
    unplaced_penalty: bool = True  # penalización por piezas sin colocar


@dataclass
class Evaluation:
    fitness: float
    layouts: list
    unplaced: list
    displacement: dict  # order_id -> dT_i
    terms: dict
    policy: str = ""  # política de apertura de hojas con la que se decodificó


@dataclass
class GAResult:
    best: Evaluation
    chromosome: tuple
    generations: int
    elapsed: float
    history: list = field(default_factory=list)
    stop_reason: str = ""


class GeneticOptimizer:
    def __init__(self, pieces: list[Piece], stock, pack: PackParams,
                 fit: FitnessParams, ga: GAParams, priorities: dict[int, float]):
        """`stock` es una lista ya ordenada de SheetUnit, o un dict
        {política: lista ordenada}. Con varias políticas, cada cromosoma se
        decodifica con todas y se conserva la de menor aptitud."""
        self.pieces = pieces
        self.stocks = stock if isinstance(stock, dict) else {"fija": stock}
        units = next(iter(self.stocks.values()), [])
        # La rotación es posible si existe al menos una hoja sin veta (RN-02 por hoja)
        self.rot_any = pack.allow_rotation and any(not u.directional for u in units)
        self.pack = pack
        self.fit = fit
        self.ga = ga
        self.priorities = priorities  # order_id -> P_i
        self.rng = random.Random(ga.seed)
        self.cache: dict[tuple, Evaluation] = {}
        # posición de cada orden dentro del subproblema
        ranks = sorted({(p.order_rank, p.order_id) for p in pieces})
        self.order_q = {oid: i for i, (_, oid) in enumerate(ranks)}
        self.total_piece_area = sum(p.w * p.h for p in pieces) or 1.0
        self.disp_norm = max(1.0, sum(priorities.get(o, 1.0) for o in self.order_q))

    # ------------------------------------------------------------------ aptitud
    def evaluate(self, chrom: tuple) -> Evaluation:
        ev = self.cache.get(chrom)
        if ev is not None:
            return ev
        best = None
        for policy, stock in self.stocks.items():
            layouts, unplaced = decode(chrom, self.pieces, stock, self.pack)
            ev = self._score(layouts, unplaced, policy)
            if best is None or ev.fitness < best.fitness - 1e-12:
                best = ev
        self.cache[chrom] = best
        return best

    def _score(self, layouts, unplaced, policy) -> Evaluation:
        fp = self.fit
        t1 = sum(l.scrap_area / l.area for l in layouts)
        total_area = sum(l.area for l in layouts)
        offcut_area = sum(l.offcut_area for l in layouts)
        disp = self._displacement(layouts, unplaced)
        weighted = sum(self.priorities.get(o, 1.0) * d for o, d in disp.items())
        miss = sum(self.pieces[i].w * self.pieces[i].h for i in unplaced) / self.total_piece_area
        penalty = UNPLACED_PENALTY * miss if fp.unplaced_penalty else 0.0
        if fp.mode == "ers":
            t2 = weighted
            t3 = offcut_area / 1e6  # m²
            t4 = 0.0
            f = fp.w1 * t1 + fp.w2 * t2 - fp.w3 * t3 + penalty
        else:
            t2 = weighted / self.disp_norm
            t3 = offcut_area / total_area if total_area else 0.0
            t4 = total_area / self.total_piece_area - 1.0 if layouts else 0.0
            f = fp.w1 * t1 + fp.w2 * t2 - fp.w3 * t3 + fp.w4 * t4 + penalty
        return Evaluation(f, layouts, unplaced, disp,
                          {"merma": t1, "cola": t2, "retazos": t3, "consumo": t4, "faltante": miss,
                           "penalizacion": penalty}, policy)

    def _displacement(self, layouts, unplaced) -> dict[int, int]:
        """dT_i: cuántas posiciones se atrasa la orden i respecto a la cola,
        más allá de la ventana de tolerancia. La "terminación" de una orden es
        el índice de la última hoja (en secuencia de corte) que la contiene."""
        done: dict[int, int] = {}
        for j, l in enumerate(layouts):
            for pl in l.placements:
                oid = self.pieces[pl.piece].order_id
                done[oid] = max(done.get(oid, -1), j)
        late = len(layouts)
        for i in unplaced:
            done[self.pieces[i].order_id] = late
        # Empates (varias órdenes terminan en la misma hoja): dentro de la
        # aptitud se resuelven de forma PESIMISTA (como si la orden más antigua
        # saliera al final). Así el AG no "esconde" una orden temprana repartida
        # hasta la última hoja. La métrica reportada usa el desempate por cola.
        seq = sorted(self.order_q, key=lambda o: (done.get(o, late), -self.order_q[o]))
        k = self.fit.disp_scale
        return {o: max(0.0, (r - self.order_q[o]) * k - self.fit.window) for r, o in enumerate(seq)}

    # --------------------------------------------------------------- población
    def _seed_population(self) -> list[tuple]:
        P = self.pieces
        idx = list(range(len(P)))
        rot_ok = self.rot_any

        def lay_long(i):  # rota para dejar el lado largo sobre X
            return rot_ok and P[i].h > P[i].w

        orders = [
            sorted(idx, key=lambda i: (P[i].order_rank, -P[i].w * P[i].h)),
            sorted(idx, key=lambda i: -P[i].w * P[i].h),
            sorted(idx, key=lambda i: -max(P[i].w, P[i].h)),
            sorted(idx, key=lambda i: (-P[i].h, -P[i].w)),
            sorted(idx, key=lambda i: (-P[i].w, -P[i].h)),
        ]
        pop = []
        for o in orders:
            pop.append(tuple((i, False) for i in o))
            if rot_ok:
                pop.append(tuple((i, lay_long(i)) for i in o))
        while len(pop) < self.ga.population:
            o = idx[:]
            self.rng.shuffle(o)
            pop.append(tuple((i, rot_ok and self.rng.random() < 0.5) for i in o))
        return pop[: self.ga.population]

    # -------------------------------------------------------------- operadores
    def _tournament(self, pop, fits):
        k = min(self.ga.tournament_k, len(pop))
        cand = self.rng.sample(range(len(pop)), k)
        return pop[min(cand, key=lambda c: fits[c])]

    def _crossover(self, a: tuple, b: tuple) -> tuple:
        n = len(a)
        if n < 2:
            return a
        i, j = sorted(self.rng.sample(range(n), 2))
        if self.ga.crossover.upper() == "PMX":
            return _pmx(a, b, i, j)
        return _ox(a, b, i, j)

    def _mutate(self, c: tuple) -> tuple:
        c = list(c)
        n = len(c)
        if n == 0:
            return tuple(c)
        ops = ["swap", "inversion"] + (["rotation"] if self.rot_any else [])
        op = self.rng.choice(ops)
        if op == "rotation":
            k = self.rng.randrange(n)
            c[k] = (c[k][0], not c[k][1])
        elif n >= 2:
            i, j = sorted(self.rng.sample(range(n), 2))
            if op == "swap":
                c[i], c[j] = c[j], c[i]
            else:
                c[i:j + 1] = reversed(c[i:j + 1])
        return tuple(c)

    # ------------------------------------------------------------------- ciclo
    def run(self) -> GAResult:
        t0 = time.monotonic()
        g = self.ga
        limit = t0 + g.time_limit
        if g.deadline is not None:
            limit = min(limit, g.deadline)
        pop = self._seed_population()
        # Las primeras soluciones (heurísticas) se evalúan siempre; las aleatorias
        # solo mientras quede tiempo, para no exceder el plazo global (RNF-01).
        fits = []
        for n, c in enumerate(pop):
            if n >= 2 and time.monotonic() >= limit:
                pop = pop[:n]
                break
            fits.append(self.evaluate(c).fitness)
        best_i = min(range(len(pop)), key=lambda i: fits[i])
        best, best_f = pop[best_i], fits[best_i]
        history = [best_f]
        stale = 0
        n_elite = max(1, math.ceil(g.elite_frac * len(pop)))
        gen = 0
        reason = "G_max alcanzado"
        if len(self.pieces) <= 1:
            reason = "Problema trivial"
        else:
            while gen < g.generations:
                if time.monotonic() >= limit:
                    reason = "T_max alcanzado"
                    break
                if stale >= g.stagnation:
                    reason = "Estancamiento"
                    break
                gen += 1
                order = sorted(range(len(pop)), key=lambda i: fits[i])
                new = [pop[i] for i in order[:n_elite]]
                while len(new) < len(pop):
                    a = self._tournament(pop, fits)
                    if self.rng.random() < g.crossover_rate:
                        b = self._tournament(pop, fits)
                        child = self._crossover(a, b)
                    else:
                        child = a
                    if self.rng.random() < g.mutation_rate:
                        child = self._mutate(child)
                    new.append(child)
                pop = new
                fits = [self.evaluate(c).fitness for c in pop]
                i = min(range(len(pop)), key=lambda i: fits[i])
                if fits[i] < best_f - 1e-12:
                    best, best_f, stale = pop[i], fits[i], 0
                else:
                    stale += 1
                history.append(best_f)
        return GAResult(self.evaluate(best), best, gen, time.monotonic() - t0, history, reason)


def _ox(a: tuple, b: tuple, i: int, j: int) -> tuple:
    """Order Crossover: conserva el segmento [i, j] de `a` y completa con el
    orden relativo de `b`. Cada gen arrastra su estado de rotación."""
    n = len(a)
    seg = a[i:j + 1]
    taken = {g[0] for g in seg}
    rest = [g for g in b[j + 1:] + b[:j + 1] if g[0] not in taken]
    child = [None] * n
    child[i:j + 1] = seg
    pos = (j + 1) % n
    for g in rest:
        child[pos] = g
        pos = (pos + 1) % n
    return tuple(child)


def _pmx(a: tuple, b: tuple, i: int, j: int) -> tuple:
    """Partially Mapped Crossover sobre los IDs de pieza."""
    n = len(a)
    child = [None] * n
    child[i:j + 1] = a[i:j + 1]
    in_seg = {a[k][0]: k for k in range(i, j + 1)}
    pos_b = {b[k][0]: k for k in range(n)}
    for k in range(i, j + 1):
        g = b[k]
        if g[0] in in_seg:
            continue
        p = k
        while i <= p <= j:
            p = pos_b[a[p][0]]
        child[p] = g
    for k in range(n):
        if child[k] is None:
            child[k] = b[k]
    return tuple(child)
