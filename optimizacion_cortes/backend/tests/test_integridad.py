"""Pruebas de regresión de la auditoría estricta (REVISION_ESTRICTA_ERS.txt).

Cada prueba indica el hallazgo que cubre. Los valores esperados se calculan
aquí de forma independiente (no se copian de la salida del motor).
"""
import io
import math
import sqlite3

import pytest
from openpyxl import Workbook

import app as app_module
from app import create_app
from cortes.db import DEFAULT_PARAMS
from cortes.optimizer import compare_baseline, optimize, queue_adherence
from cortes.packing import PackParams, Piece, Rect, SheetLayout, SheetUnit, decode, order_stock
from cortes.validate import check_layout

PIN = {"X-Admin-Pin": "1234"}


@pytest.fixture()
def c(tmp_path):
    application = create_app(str(tmp_path / "t.db"))
    client = application.test_client()
    client.db_path = str(tmp_path / "t.db")
    r = client.put("/api/parametros", json={"tiempo_max": 3, "semilla": 1}, headers=PIN)
    assert r.status_code == 200
    return client


def lot(c, codigo, **kw):
    b = dict(codigo=codigo, ancho=2440, alto=1220, espesor=3, color="Blanco", textura="Liso",
             veta_direccional=False, cantidad=5, costo_unitario=800)
    b.update(kw)
    r = c.post("/api/lotes", json=b)
    assert r.status_code == 201, r.json
    return r.json


def order(c, numero, **kw):
    b = dict(numero=numero, tipo_persiana="Manual", ancho_final=300, alto_final=200, cantidad=2,
             color="Blanco", textura="Liso", espesor=3)
    b.update(kw)
    r = c.post("/api/ordenes", json=b)
    assert r.status_code == 201, r.json
    return r.json


def _lot(i, color, veta, w, h, n, retazo=0):
    return dict(id=i, codigo=f"L{i}", ancho=w, alto=h, espesor=3, color=color, textura="L",
                veta_direccional=veta, cantidad=n, costo_unitario=0, es_retazo=retazo)


def _order(i, color, piezas, pos=None, prioridad="Normal"):
    return dict(id=i, numero=f"OP-{i}", cliente="", tipo_persiana="Manual", color=color, textura="L", espesor=3,
                prioridad=prioridad, posicion=i if pos is None else pos,
                piezas=[dict(id=i * 100 + k, componente="P", ancho=a, alto=h, pendientes=n, veta=v)
                        for k, (a, h, n, v) in enumerate(piezas)])


P = dict(DEFAULT_PARAMS, tiempo_max=3, semilla=1)


# ------------------------------------------------ Hallazgo 1: resultados vacíos
def test_empty_solution_is_not_reported_as_success(c):
    order(c, "SIN-MATERIAL", color="Rojo")
    run = c.post("/api/corridas", json={}).json
    m = run["metricas"]
    assert m["estado_solucion"] == "sin_solucion" and m["aviso"]
    assert m["total_hojas"] == 0
    for k in ("aprovechamiento", "merma_neta", "pct_retazos", "adherencia_cola"):
        assert m[k] is None, k  # N/A, no 0 % ni 100 %
    assert m["ordenes_cubiertas"] == 0 and m["cobertura_ordenes"] == 0
    r = c.post(f"/api/corridas/{run['id']}/confirmar")
    assert r.status_code == 422
    assert c.get(f"/api/corridas/{run['id']}").json["estado"] == "simulada"
    assert c.get(f"/api/corridas/{run['id']}/planos.zip").status_code == 409
    assert c.get("/api/ordenes").json[0]["numero"] == "SIN-MATERIAL"  # la cola no cambió


# --------------------------------------- Hallazgo 2: cambios durante el cálculo
@pytest.mark.parametrize("change", ["lote", "orden", "parametro", "cola", "pieza"])
def test_changes_during_optimization_are_rejected(c, monkeypatch, change):
    l = lot(c, "BL")
    o1 = order(c, "OP1")
    o2 = order(c, "OP2")
    real = app_module.optimize

    def racing(lots, orders, params):
        res = real(lots, orders, params)
        if change == "lote":  # el ejemplo de la auditoría: Blanco -> Rojo y 50x50
            c.put(f"/api/lotes/{l['id']}", json={"color": "Rojo", "ancho": 50, "alto": 50})
        elif change == "orden":
            c.post("/api/ordenes", json=dict(numero="OP3", tipo_persiana="Manual", ancho_final=100, alto_final=100,
                                             cantidad=1, color="Blanco", textura="Liso", espesor=3))
        elif change == "parametro":
            c.put("/api/parametros", json={"kerf": 4}, headers=PIN)
        elif change == "cola":
            c.post("/api/ordenes/reordenar", json={"ids": [o2["id"], o1["id"]]})
        else:  # cambio directo en la base que no pasa por la API (sin revisión)
            con = sqlite3.connect(c.db_path)
            con.execute("UPDATE piezas SET ancho = 301 WHERE orden_id = ?", (o1["id"],))
            con.commit()
            con.close()
        return res

    monkeypatch.setattr(app_module, "optimize", racing)
    r = c.post("/api/corridas", json={})
    assert r.status_code == 409 and r.json["codigo"] == "datos_cambiaron"
    assert c.get("/api/corridas").json == []  # no se guardó un plan obsoleto


def test_stale_plan_and_double_confirmation_are_rejected(c):
    l = lot(c, "BL")
    order(c, "OP1")
    run = c.post("/api/corridas", json={}).json
    # Cambio directo en SQLite (sin pasar por la API): solo la huella lo detecta
    con = sqlite3.connect(c.db_path)
    con.execute("UPDATE lotes SET color='Rojo' WHERE id=?", (l["id"],))
    con.commit()
    r = c.post(f"/api/corridas/{run['id']}/confirmar")
    assert r.status_code == 409 and r.json["codigo"] == "plan_obsoleto"
    assert c.get(f"/api/corridas/{run['id']}").json["estado"] == "obsoleta"
    con.execute("UPDATE lotes SET color='Blanco' WHERE id=?", (l["id"],))
    con.commit()
    con.close()
    run = c.post("/api/corridas", json={}).json
    before = {x["codigo"]: x["cantidad"] for x in c.get("/api/lotes").json}
    assert c.post(f"/api/corridas/{run['id']}/confirmar").status_code == 200
    after1 = {x["codigo"]: x["cantidad"] for x in c.get("/api/lotes").json}
    assert c.post(f"/api/corridas/{run['id']}/confirmar").status_code == 409  # doble confirmación
    after2 = {x["codigo"]: x["cantidad"] for x in c.get("/api/lotes").json}
    assert after1 == after2 and after1["BL"] == before["BL"] - run["metricas"]["hojas_consumidas"]


# ------------------------------- Hallazgo 3: adherencia sobre la secuencia global
def _recompute_adherence(res, window):
    """Cálculo independiente de la definición documentada."""
    finish = {}
    for s in res["hojas"]:
        for p in s["piezas"]:
            finish[p["orden_id"]] = max(finish.get(p["orden_id"], 0), s["secuencia"])
    done = [o["id"] for o in sorted(res["ordenes"], key=lambda o: o["posicion"]) if o["cubierta"]]
    seq = sorted(done, key=lambda o: (finish[o], done.index(o)))
    ok = sum(1 for o in done if seq.index(o) - done.index(o) - window <= 0)
    return ok / len(done) * 100 if done else None


def test_adherence_uses_final_global_sequence_audit_case():
    """Caso reproducido en la auditoría: 6 órdenes alternadas X/Y, ventana 0."""
    params = dict(DEFAULT_PARAMS, ventana_tolerancia=0, poblacion=8, generaciones=2, estancamiento=2, semilla=3,
                  refilado=10, kerf=3)
    lots = [_lot(1, "X", False, 1000, 800, 12), _lot(2, "Y", False, 1000, 800, 12)]
    spec = [("X", 750, 650, 1), ("Y", 600, 650, 4), ("X", 600, 650, 3), ("Y", 400, 350, 3), ("X", 400, 200, 3),
            ("Y", 400, 500, 1)]
    orders = [_order(i, col, [(a, h, n, "ancho")]) for i, (col, a, h, n) in enumerate(spec)]
    res = optimize(lots, orders, params)
    assert res["metricas"]["adherencia_cola"] == pytest.approx(_recompute_adherence(res, 0))
    assert res["metricas"]["adherencia_denominador"] == 6


def test_adherence_excludes_partial_and_missing_orders_and_handles_ties():
    lots = [_lot(1, "X", False, 1000, 800, 2)]
    orders = [_order(0, "X", [(300, 300, 2, "ancho")]),           # completa
              _order(1, "Z", [(100, 100, 1, "ancho")]),           # sin material
              _order(2, "X", [(1200, 900, 1, "ancho")]),          # no cabe en ninguna hoja
              _order(3, "X", [(200, 200, 1, "ancho")]),           # completa
              _order(4, "X", [(600, 700, 3, "ancho")])]           # parcial: solo hay 2 hojas
    res = optimize(lots, orders, P)
    m = res["metricas"]
    st = {o["numero"]: o for o in res["ordenes"]}
    assert st["OP-1"]["estado_cobertura"] == "sin_material" and st["OP-1"]["desplazamiento"] is None
    assert st["OP-2"]["estado_cobertura"] == "sin_material" and st["OP-2"]["colocadas"] == 0
    assert st["OP-4"]["estado_cobertura"] == "parcial" and st["OP-4"]["colocadas"] == 2
    assert st["OP-0"]["cubierta"] and st["OP-3"]["cubierta"]
    assert m["adherencia_denominador"] == 2
    assert m["adherencia_cola"] == pytest.approx(_recompute_adherence(res, int(P["ventana_tolerancia"])))
    assert m["adherencia_cola"] == 100.0  # el empate se resuelve por la cola
    assert m["estado_solucion"] == "parcial"


def test_adherence_function_without_completed_orders_is_na():
    out = queue_adherence([{"id": 1}], [], {1: {"cubierta": False, "requeridas": 1}}, 2)
    assert out["adherencia"] is None and out["denominador"] == 0


def test_kpi_threshold_is_strictly_greater_than_95():
    orders = [{"id": i} for i in range(20)]
    sheets = [{"secuencia": i + 1, "piezas": [{"orden_id": i}]} for i in range(20)]
    sheets[0]["piezas"] = [{"orden_id": 1}]  # la orden 0 termina después que la 1
    sheets[1]["piezas"].append({"orden_id": 0})
    st = {i: {"cubierta": True, "requeridas": 1} for i in range(20)}
    out = queue_adherence(orders, sheets, st, 0)
    assert out["adherencia"] == pytest.approx(100.0)  # empate en hoja 2 -> se resuelve por cola


# ---------------------------------------- Hallazgo 4: veta evaluada por hoja
def test_mixed_grain_inventory_rotates_only_on_plain_sheets():
    lots = [_lot(1, "B", True, 200, 200, 1), _lot(2, "B", False, 500, 1000, 1)]
    res = optimize(lots, [_order(0, "B", [(800, 300, 1, "ancho")])], P)
    assert res["metricas"]["ordenes_cubiertas"] == 1
    s = res["hojas"][0]
    assert not s["veta_direccional"] and s["piezas"][0]["rotada"]
    assert res["grupos"][0]["veta_mixta"]


def test_grain_blocks_rotation_on_directional_sheet():
    pack = PackParams(kerf=3, trim=10)
    u = SheetUnit("V", 1, "V", 500, 1000, directional=True)
    layouts, unplaced = decode([(0, True)], [Piece(0, 800, 300, 1, 0)], [u], pack)
    assert unplaced == [0] and layouts == []
    u2 = SheetUnit("L", 1, "L", 500, 1000, directional=False)
    layouts, unplaced = decode([(0, True)], [Piece(0, 800, 300, 1, 0)], [u2], pack)
    assert not unplaced and layouts[0].placements[0].rotated
    lay = layouts[0]
    lay.unit = u  # misma colocación en una hoja con veta: el validador la rechaza
    assert any("direccional" in e for e in check_layout(lay, pack))


# --------------------------------------- Hallazgo 5: política de apertura de hojas
def test_sheet_policy_avoids_opening_largest_sheet_for_small_piece():
    lots = [_lot(1, "B", False, 500, 500, 1), _lot(2, "B", False, 3000, 2000, 1)]
    o = [_order(0, "B", [(100, 100, 1, "ancho")])]
    big = optimize(lots, o, dict(P, seleccion_hoja="mayor_area"))
    both = optimize(lots, o, dict(P, seleccion_hoja="ambas"))
    assert (big["hojas"][0]["ancho"], big["hojas"][0]["alto"]) == (3000, 2000)
    assert (both["hojas"][0]["ancho"], both["hojas"][0]["alto"]) == (500, 500)
    # cálculo a mano: 100*100 / (500*500) = 4 %
    assert both["metricas"]["aprovechamiento"] == pytest.approx(4.0)


def test_order_stock_policies():
    units = [SheetUnit("a", 1, "a", 100, 100), SheetUnit("b", 2, "b", 300, 300),
             SheetUnit("r", 3, "r", 200, 200, is_offcut=True)]
    assert [u.uid for u in order_stock(units, "mayor_area")] == ["r", "b", "a"]
    assert [u.uid for u in order_stock(units, "menor_area")] == ["r", "a", "b"]


# ----------------------------------- Hallazgo 6: entradas inválidas sin truncar
@pytest.mark.parametrize("payload,campo", [
    (dict(piezas=[{"ancho": 100, "alto": 100, "cantidad": 1.9}]), "cantidad"),
    (dict(piezas=[{"ancho": "nan", "alto": 100, "cantidad": 1}]), "finito"),
    (dict(piezas=[{"ancho": 1e309, "alto": 100, "cantidad": 1}]), "finito"),
    (dict(piezas=[{"ancho": True, "alto": 100, "cantidad": 1}]), "número"),
    (dict(ancho_final=100, alto_final=100, cantidad=1.5), "cantidad"),
    (dict(ancho_final="inf", alto_final=100, cantidad=1), "ancho_final"),
])
def test_manual_orders_reject_fractions_and_non_finite(c, payload, campo):
    b = dict(numero="F1", tipo_persiana="Manual", color="B", textura="L", espesor=3, **payload)
    r = c.post("/api/ordenes", json=b)
    assert r.status_code == 400, r.json
    assert campo in str(r.json)
    assert c.get("/api/ordenes").json == []  # nada se guardó


@pytest.mark.parametrize("body", [{"cantidad": 2.5}, {"ancho": "nan"}, {"alto": "-inf"}, {"cantidad": "1e400"},
                                  {"veta_direccional": "quizá"}])
def test_lots_reject_invalid_numbers(c, body):
    b = dict(codigo="X", ancho=100, alto=100, espesor=3, color="B", textura="L", cantidad=1)
    b.update(body)
    assert c.post("/api/lotes", json=b).status_code == 400
    assert c.get("/api/lotes").json == []


@pytest.mark.parametrize("params", [{"semilla": "abc"}, {"semilla": 1.5}, {"semilla": -1}, {"kerf": "nan"},
                                    {"kerf": True}, {"poblacion": 10.5}, {"tiempo_max": "inf"},
                                    {"seleccion_hoja": "x"}, {"modo_aptitud": "y"}, {"penalizar_faltantes": "tal vez"}])
def test_invalid_parameters_return_400_without_partial_changes(c, params):
    before = c.get("/api/parametros").json
    r = c.put("/api/parametros", json={**params, "w1": 7}, headers=PIN)
    assert r.status_code == 400
    assert c.get("/api/parametros").json == before  # atomicidad: w1 tampoco cambió


def test_invalid_time_limit_and_despiece_inputs(c):
    order(c, "OP1")
    assert c.post("/api/corridas", json={"tiempo_max": "abc"}).status_code == 400
    r = c.post("/api/despiece", json={"tipo_persiana": "Vertical", "ancho_final": 1500, "alto_final": 1800,
                                      "cantidad": 1.5})
    assert r.status_code == 400
    r = c.put("/api/tipos/Malo", headers=PIN, json={"holguras": {"h": "abc"},
                                                    "componentes": [{"nombre": "A", "ancho": "W", "alto": "H"}]})
    assert r.status_code == 400
    r = c.put("/api/tipos/Inf", headers=PIN, json={"componentes": [{"nombre": "A", "ancho": "1e308*1e308",
                                                                     "alto": "H", "cantidad": "1"}]})
    assert r.status_code == 400


def test_imports_reject_fractional_and_non_finite_atomically(c):
    csv = ("numero,tipo_persiana,ancho_final,alto_final,cantidad,color,textura,espesor\n"
           "A,Manual,300,200,2,Blanco,Liso,3\nB,Manual,300,200,2.5,Blanco,Liso,3\n")
    r = c.post("/api/ordenes/importar", data={"archivo": (io.BytesIO(csv.encode()), "o.csv"), "confirmar": "1"})
    assert r.status_code == 422 and not r.json["cargado"]
    assert {(e["fila"], e["campo"]) for e in r.json["errores"]} == {(3, "cantidad")}
    assert c.get("/api/ordenes").json == []
    wb = Workbook()
    ws = wb.active
    ws.append(["codigo", "ancho", "alto", "espesor", "color", "textura", "cantidad"])
    ws.append(["OK", 100, 100, 3, "B", "L", 1])
    ws.append(["NAN", float("nan"), 100, 3, "B", "L", 1])
    ws.append(["INF", 100, float("inf"), 3, "B", "L", 1])
    buf = io.BytesIO()
    wb.save(buf)
    r = c.post("/api/lotes/importar", data={"archivo": (io.BytesIO(buf.getvalue()), "l.xlsx"), "confirmar": "1"})
    assert r.status_code == 422 and not r.json["cargado"]
    assert {e["campo"] for e in r.json["errores"]} == {"ancho", "alto"}
    assert c.get("/api/lotes").json == []


# ------------------------------- Hallazgo 8: despiece no cambia órdenes en silencio
def test_editing_order_keeps_pieces_when_rules_change(c):
    r = c.post("/api/ordenes", json=dict(numero="V1", tipo_persiana="Vertical", ancho_final=1500, alto_final=1800,
                                         cantidad=1, color="Blanco", textura="Liso", espesor=3))
    oid = r.json["id"]
    before = [(p["ancho"], p["alto"], p["cantidad"]) for p in r.json["piezas"]]
    t = next(x for x in c.get("/api/tipos").json if x["nombre"] == "Vertical")
    t["holguras"]["holgura_alto"] = 100
    assert c.put("/api/tipos/Vertical", json=t, headers=PIN).status_code == 200
    r = c.put(f"/api/ordenes/{oid}", json={"cliente": "Nuevo cliente"})
    assert [(p["ancho"], p["alto"], p["cantidad"]) for p in r.json["piezas"]] == before
    r = c.put(f"/api/ordenes/{oid}", json={"alto_final": 1900})  # cambio explícito de medida
    assert r.json["piezas"][0]["alto"] == 1800  # 1900 - 100 con la regla nueva


# ------------------------- Hallazgo 10: refilado, retazos dentro del área útil
@pytest.mark.parametrize("modo,edge", [("adicional", 13), ("incluida", 10)])
def test_trim_separation_modes(modo, edge):
    lots = [_lot(1, "B", False, 1000, 800, 1)]
    res = optimize(lots, [_order(0, "B", [(400, 300, 3, "ancho")])],
                   dict(P, kerf=3, refilado=10, separacion_refilado=modo))
    s = res["hojas"][0]
    for e in s["piezas"] + s["retazos"]:
        assert e["x"] >= edge - 1e-9 and e["y"] >= edge - 1e-9
        assert e["x"] + e["ancho"] <= 1000 - edge + 1e-9 and e["y"] + e["alto"] <= 800 - edge + 1e-9
    assert min(p["x"] for p in s["piezas"]) == pytest.approx(edge)


def test_validator_checks_offcut_bounds_and_minimums():
    p = PackParams(kerf=3, trim=10, offcut_min_long=300, offcut_min_short=150)
    unit = SheetUnit("A", 1, "A", 1000, 800)
    lay = SheetLayout(unit, [], [Rect(5, 13, 400, 200)])
    assert any("retazo 0 sale" in e for e in check_layout(lay, p))
    lay = SheetLayout(unit, [], [Rect(20, 20, 200, 100)])
    assert any("menor que el mínimo" in e for e in check_layout(lay, p))


# --------------------------------------- Paso 4: cuentas verificables y baseline
def test_area_identity_per_sheet_and_global(c):
    lot(c, "BL", cantidad=3)
    c.post("/api/ordenes", json=dict(numero="OP1", tipo_persiana="Manual", color="Blanco", textura="Liso", espesor=3,
                                     piezas=[{"ancho": 500, "alto": 400, "cantidad": 5},
                                             {"ancho": 1200, "alto": 600, "cantidad": 2}]))
    run = c.post("/api/corridas", json={}).json
    m = run["metricas"]
    for s in run["hojas"]:
        assert s["area"] == pytest.approx(s["ancho"] * s["alto"])
        assert s["area"] == pytest.approx(s["area_piezas"] + s["area_retazos"] + s["area_merma"])
        assert s["area_piezas"] == pytest.approx(sum(p["ancho"] * p["alto"] for p in s["piezas"]))
        assert s["area_retazos"] == pytest.approx(sum(r["ancho"] * r["alto"] for r in s["retazos"]))
    assert m["area_piezas"] == pytest.approx(5 * 500 * 400 + 2 * 1200 * 600)
    assert m["area_material"] == pytest.approx(m["area_piezas"] + m["area_retazos"] + m["area_merma"])
    assert m["aprovechamiento"] + m["pct_retazos"] + m["merma_neta"] == pytest.approx(100)
    assert m["aprovechamiento"] == pytest.approx(100 * m["area_piezas"] / m["area_material"])
    rep = c.get(f"/api/corridas/{run['id']}/reporte.csv").data.decode("utf-8-sig").splitlines()
    assert rep[0].startswith("hoja,lote") and rep[-1].startswith("TOTAL")
    for line in rep[1:-1]:
        assert abs(float(line.split(",")[-1])) < 1e-6  # comprobación A_mat - piezas - retazos - merma
    b = run["baseline"]
    assert b["comparable"]
    exp = (b["baseline"]["merma_neta"] - m["merma_neta"]) / b["baseline"]["merma_neta"] * 100
    assert b["reduccion_relativa"] == pytest.approx(exp)
    assert b["diferencia_pp"] == pytest.approx(b["baseline"]["merma_neta"] - m["merma_neta"])


def test_baseline_relative_reduction_examples():
    m = {"merma_neta": 8.5, "area_merma": 85.0, "total_hojas": 1, "piezas_pendientes": 0}
    sheets = [{"area": 1000.0, "area_piezas": 800.0, "area_retazos": 100.0, "area_merma": 100.0, "es_retazo": False}]
    out = compare_baseline(m, sheets, 0)
    assert out["diferencia_pp"] == pytest.approx(1.5)          # 10 % -> 8.5 %: 1.5 puntos
    assert out["reduccion_relativa"] == pytest.approx(15.0)    # y 15 % de reducción relativa
    sheets[0].update(area_piezas=900.0, area_merma=0.0)
    m["merma_neta"] = 0.0
    out = compare_baseline(m, sheets, 0)
    assert out["reduccion_relativa"] is None                   # base cero: N/A


# -------------------------- Paso 6 g: retazo dado de alta y reutilizado después
def test_offcut_from_first_run_is_reused_in_second_run(c):
    lot(c, "BL", ancho=1000, alto=800, cantidad=1)
    order(c, "OP1", ancho_final=600, alto_final=700, cantidad=1)
    run1 = c.post("/api/corridas", json={}).json
    assert run1["metricas"]["retazos_generados"] >= 1
    assert c.post(f"/api/corridas/{run1['id']}/confirmar").status_code == 200
    rz = [x for x in c.get("/api/lotes?retazos=1").json if x["codigo"].startswith("RZ-C-")]
    assert rz and all(x["cantidad"] == 1 for x in rz)
    order(c, "OP2", ancho_final=200, alto_final=150, cantidad=1)
    run2 = c.post("/api/corridas", json={}).json
    assert run2["metricas"]["retazos_consumidos"] == 1 and run2["metricas"]["hojas_consumidas"] == 0
    assert run2["hojas"][0]["codigo"].startswith("RZ-C-")
    assert c.post(f"/api/corridas/{run2['id']}/confirmar").status_code == 200


def test_partial_order_keeps_remaining_pieces(c):
    lot(c, "BL", ancho=1000, alto=800, cantidad=1)
    order(c, "OP1", ancho_final=600, alto_final=700, cantidad=3)
    run = c.post("/api/corridas", json={}).json
    assert run["metricas"]["estado_solucion"] == "parcial"
    assert c.post(f"/api/corridas/{run['id']}/confirmar").status_code == 200
    o = c.get("/api/ordenes").json[0]
    assert o["numero"] == "OP1" and o["piezas_pendientes"] == 2 and o["total_piezas"] == 3


# ------------------------------------------- RF-12: planos con datos completos
def test_png_labels_and_table_never_drop_data():
    from cortes.render import _wrap, font, piece_rows, render_sheet, template_fits
    long_num = "OP-2026-CLIENTE-MUY-LARGO-0001"
    pieces = [dict(orden_id=1, orden=long_num, tipo="Panel japonés con nombre extenso", componente="Panel",
                   ancho_pieza=89, alto_pieza=1785, rotada=False, x=13 + i * 92, y=13, ancho=89, alto=1785,
                   veta="alto") for i in range(20)]
    pieces.append(dict(orden_id=2, orden="OP-2", tipo="Manual", componente="Tapa", ancho_pieza=40, alto_pieza=30,
                       rotada=True, x=1900, y=13, ancho=30, alto=40, veta="ancho"))
    rows = piece_rows(pieces)
    assert len(rows) == 2 and "#1–#20 (×20)" in rows[0][1] and "⟳90°" in rows[1][1]
    for _, txt in rows:
        lines = _wrap(txt, font(20), 200)
        assert "".join(lines).replace(" ", "") == txt.replace(" ", "")  # nada se pierde al partir
    sheet = dict(hoja_id="H001", secuencia=1, codigo="L1", es_retazo=False, ancho=2440, alto=1830, color="Blanco",
                 textura="Liso", espesor=3, veta_direccional=False, modo_corte="guillotina", kerf=3, refilado=10,
                 piezas=pieces, retazos=[], area=2440 * 1830, area_piezas=1, area_retazos=0, area_merma=1,
                 aprovechamiento=1, merma=1, pct_retazos=0)
    png = render_sheet("C-TEST", sheet, 1, {1: ("#8ecae6", None), 2: ("#ffb703", None)})
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert template_fits(250, 170) == "horizontal" and template_fits(190, 240) == "vertical"
    assert template_fits(2440, 1220) is None


def test_template_1to1_scale(c):
    from PIL import Image
    lot(c, "MQ", ancho=240, alto=160, espesor=1, cantidad=1)
    order(c, "OP1", ancho_final=100, alto_final=60, cantidad=1, espesor=1)
    run = c.post("/api/corridas", json={}).json
    r = c.get(f"/api/corridas/{run['id']}/hojas/H001.png?plantilla=1")
    assert r.status_code == 200
    im = Image.open(io.BytesIO(r.data))
    assert im.size == (3300, 2550) and round(im.info["dpi"][0]) == 300
    # 300 DPI = 11.811 px/mm: una hoja de 240 mm ocupa 2834.6 px
    assert math.isclose(240 * 300 / 25.4, 2834.6, abs_tol=0.1)
    lot(c, "BIG", ancho=2440, alto=1220, espesor=3, cantidad=1)
    order(c, "OP2")
    run = c.post("/api/corridas", json={}).json
    big = next(s for s in run["hojas"] if s["codigo"] == "BIG")
    assert c.get(f"/api/corridas/{run['id']}/hojas/{big['hoja_id']}.png?plantilla=1").status_code == 422


# ------------------------------------------- RNF-01 con varios materiales
@pytest.mark.slow
def test_performance_200_pieces_50_sheets_four_materials():
    import random
    import time
    rng = random.Random(2)
    colors = ["Blanco", "Gris", "Nogal", "Beige"]
    lots, orders = [], []
    for k, col in enumerate(colors):
        lots.append(_lot(2 * k + 1, col, col == "Nogal", 2440, 1220, 7))
        lots.append(_lot(2 * k + 2, col, col == "Nogal", 3050, 1220, 6 if k < 3 else 4))  # 28 + 22 = 50
    for i in range(20):
        orders.append(_order(i, colors[i % 4], [(rng.choice([300, 450, 600, 800, 1200]),
                                                 rng.choice([150, 200, 400, 600]), 5, "ancho") for _ in range(2)]))
    assert sum(l["cantidad"] for l in lots) == 50
    t0 = time.monotonic()
    res = optimize(lots, orders, dict(DEFAULT_PARAMS))
    assert time.monotonic() - t0 <= 30
    assert res["metricas"]["piezas_colocadas"] == 200
