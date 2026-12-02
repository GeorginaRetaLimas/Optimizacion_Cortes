"""Regresión de la corrección del 1 de diciembre de 2026: el AG y el baseline
clasifican sus sobrantes (retazo o merma) con el MISMO criterio.

Defecto: el plan del AG consolidaba huecos cortables en retazos, mientras que
el baseline por franjas sólo miraba el hueco encima de cada pieza y a la
derecha de cada franja. En el caso conocido (hoja 1000 x 800; piezas 200 x 500,
200 x 200 y 200 x 200; kerf 3; refilado 10 adicional; retazo mínimo
300 x 150) el baseline dejaba como merma un hueco cortable de
403 x 297 = 119 691 mm². Eso exageraba la reducción de merma del AG.
"""
import random
from dataclasses import replace

import pytest

from cortes.baseline import shelf_pack
from cortes.optimizer import compare_baseline, layout_areas, optimize
from cortes.packing import PackParams, Piece, Placement, SheetLayout, SheetUnit, decode
from cortes.retazos import classify_offcuts, reclassify
from cortes.validate import check_layout
from tests.test_motor import _hueco_cortable_sin_marcar, random_instance

P = PackParams(kerf=3, trim=10, offcut_min_long=300, offcut_min_short=150, guillotine=True, trim_kerf=True)
ITEMS = [(0, 200, 500), (1, 200, 200), (2, 200, 200)]
PIECES = [Piece(i, w, h, 1, 0) for i, w, h in ITEMS]

# Valores del baseline ANTES de la corrección (clasificación propia por franjas)
MERMA_BASELINE_ANTES = 173546.0
HUECO_SIN_RECUPERAR = 403 * 297  # = 119 691 mm²


def _unit():
    return SheetUnit("S#1", 1, "S", 1000, 800)


def _rebuild(layout):
    """Mismo acomodo (mismas piezas en las mismas posiciones) sin retazos y
    sin rastro del método que lo produjo."""
    return SheetLayout(SheetUnit(layout.unit.uid, layout.unit.lot_id, layout.unit.code,
                                 layout.unit.w, layout.unit.h, layout.unit.is_offcut,
                                 layout.unit.cost, layout.unit.directional),
                       [Placement(q.piece, q.x, q.y, q.w, q.h, q.rotated) for q in layout.placements])


def _key(layout):
    return sorted((r.x, r.y, r.w, r.h) for r in layout.offcuts)


def test_known_case_baseline_now_recovers_the_cuttable_gap():
    assert HUECO_SIN_RECUPERAR == 119691
    layouts, unplaced = shelf_pack(ITEMS, [_unit()], P)
    assert unplaced == []
    l = layouts[0]
    # Las piezas siguen donde las puso el método de franjas (no se mueven)
    assert [(q.x, q.y, q.w, q.h) for q in l.placements] == [(13, 13, 200, 500), (216, 13, 200, 200),
                                                             (419, 13, 200, 200)]
    # El hueco encima de las dos piezas de 200 x 200 ahora es retazo
    assert (216.0, 216.0, 403.0, 297.0) in _key(l)
    assert check_layout(l, P, PIECES) == []
    assert _hueco_cortable_sin_marcar(l, P) is None
    assert l.scrap_area <= MERMA_BASELINE_ANTES - HUECO_SIN_RECUPERAR
    assert l.used_area + l.offcut_area + l.scrap_area == pytest.approx(l.area)


def test_same_layout_gives_same_areas_regardless_of_method():
    """El acomodo del baseline y el del decodificador del AG, reconstruidos sin
    retazos, se clasifican igual que en su método de origen: la clasificación
    sólo depende de la geometría."""
    b_layouts, _ = shelf_pack(ITEMS, [_unit()], P)
    g_layouts, _ = decode([(0, False), (1, False), (2, False)], PIECES, [_unit()],
                          replace(P, consolidate_offcuts=True))
    for produced in (b_layouts[0], g_layouts[0]):
        clone = _rebuild(produced)
        reclassify([clone], P)                      # ruta del plan final del AG
        assert _key(clone) == _key(produced)
        assert layout_areas(clone) == layout_areas(produced)
        # y la función directa da lo mismo que la ruta de reclasificación
        assert sorted((r.x, r.y, r.w, r.h) for r in classify_offcuts(clone, P)) == _key(clone)


@pytest.mark.parametrize("guillotine", [True, False])
@pytest.mark.parametrize("seed", range(5))
def test_method_independence_on_random_instances(seed, guillotine):
    p = replace(P, guillotine=guillotine)
    pieces, stock = random_instance(seed, 50)
    rng = random.Random(seed)
    chrom = [(i, rng.random() < 0.5) for i in rng.sample(range(len(pieces)), len(pieces))]
    g_layouts, _ = decode(chrom, pieces, stock, replace(p, consolidate_offcuts=True))
    if not guillotine:
        reclassify(g_layouts, p)
    b_layouts, _ = shelf_pack([(q.idx, q.w, q.h) for q in pieces], stock, p)
    for produced in g_layouts + b_layouts:
        assert check_layout(produced, p, pieces) == []
        clone = _rebuild(produced)
        reclassify([clone], p)
        assert _key(clone) == _key(produced)
        assert layout_areas(clone) == layout_areas(produced)


def test_end_to_end_identical_layout_gives_zero_difference():
    """Un caso donde los dos métodos sólo pueden producir el mismo acomodo (una
    pieza, hoja con veta: no se gira): mismas áreas, mismos porcentajes y
    diferencia de merma exactamente cero."""
    lots = [dict(id=1, codigo="H", ancho=1000, alto=800, espesor=3, color="Blanco", textura="Liso",
                 veta_direccional=True, cantidad=1, costo_unitario=0, es_retazo=0)]
    orders = [dict(id=1, numero="OP-1", cliente="", tipo_persiana="Manual", color="Blanco", textura="Liso",
                   espesor=3, prioridad="Normal", posicion=0,
                   piezas=[dict(id=1, componente="P", ancho=200, alto=500, pendientes=1, veta="ancho")])]
    params = dict(kerf=3, refilado=10, retazo_min_largo=300, retazo_min_ancho=150, modo_corte="guillotina",
                  w1=1, w2=0.5, w3=0.3, w4=1, ventana_tolerancia=2, peso_urgente=3, poblacion=10,
                  generaciones=5, estancamiento=5, tiempo_max=3, cruce="OX", prob_cruce=0.9,
                  prob_mutacion=0.3, semilla=1)
    res = optimize(lots, orders, params)
    m, c = res["metricas"], res["baseline"]
    b = c["baseline"]
    assert c["comparable"] and c["mismas_piezas"]
    for k in ("area_material", "area_piezas", "area_retazos", "area_merma"):
        assert m[k] == b[k], k
    assert m["aprovechamiento"] == b["aprovechamiento"]
    assert m["pct_retazos"] == b["pct_retazos"]
    assert m["merma_neta"] == b["merma_neta"]
    assert c["diferencia_pp"] == 0


def test_partial_comparison_requires_the_same_pieces():
    m = {"merma_neta": 10.0, "area_merma": 100.0, "total_hojas": 1, "piezas_pendientes": 1}
    sheets = [{"area": 1000.0, "area_piezas": 800.0, "area_retazos": 100.0, "area_merma": 100.0,
               "es_retazo": False}]
    same = compare_baseline(m, sheets, [("Blanco", 3)], [("Blanco", 3)])
    assert same["comparable"] and same["mismas_piezas"]
    other = compare_baseline(m, sheets, [("Blanco", 3)], [("Blanco", 4)])  # mismo número, otra pieza
    assert not other["comparable"] and not other["mismas_piezas"]
    assert "no las mismas piezas" in other["motivo_no_comparable"]
    assert other["diferencia_pp"] is None and other["reduccion_relativa"] is None
    fewer = compare_baseline(m, sheets, [], [("Blanco", 4)])
    assert not fewer["comparable"] and "número" in fewer["motivo_no_comparable"]


def test_end_to_end_partial_plan_compares_identities():
    """Una pieza que no cabe en ninguna hoja queda sin colocar en ambos planes:
    la comparación es válida porque es la MISMA pieza."""
    lots = [dict(id=1, codigo="H", ancho=1000, alto=800, espesor=3, color="Blanco", textura="Liso",
                 veta_direccional=False, cantidad=2, costo_unitario=0, es_retazo=0)]
    orders = [dict(id=1, numero="OP-1", cliente="", tipo_persiana="Manual", color="Blanco", textura="Liso",
                   espesor=3, prioridad="Normal", posicion=0,
                   piezas=[dict(id=1, componente="P", ancho=300, alto=200, pendientes=2, veta="ancho"),
                           dict(id=2, componente="G", ancho=2000, alto=2000, pendientes=1, veta="ancho")])]
    params = dict(kerf=3, refilado=10, retazo_min_largo=300, retazo_min_ancho=150, modo_corte="guillotina",
                  w1=1, w2=0.5, w3=0.3, w4=1, ventana_tolerancia=2, peso_urgente=3, poblacion=10,
                  generaciones=5, estancamiento=5, tiempo_max=3, cruce="OX", prob_cruce=0.9,
                  prob_mutacion=0.3, semilla=1)
    res = optimize(lots, orders, params)
    assert res["metricas"]["piezas_pendientes"] == 1
    assert res["baseline"]["baseline"]["piezas_sin_colocar"] == 1
    assert res["baseline"]["comparable"] and res["baseline"]["mismas_piezas"]
