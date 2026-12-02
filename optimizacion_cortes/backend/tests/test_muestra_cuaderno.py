"""Carga de la muestra del cuaderno (demostración frente al profesor).

Debe cargar SÓLO inventario, pedidos y parámetros: no crea corridas, no llama
al optimizador, no confirma ni descuenta inventario, y sólo funciona en la base
de demostración separada (demo_cuaderno*.db). Repetirla no duplica registros.
"""
import hashlib
import sqlite3

import pytest

import app as app_module
from app import create_app
from cortes import muestra

PIN = {"X-Admin-Pin": "1234"}


def _sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _counts(path):
    con = sqlite3.connect(path)
    try:
        return {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                for t in ("lotes", "ordenes", "piezas", "corridas")}
    finally:
        con.close()


@pytest.fixture()
def no_optimizer(monkeypatch):
    calls = []

    def boom(*a, **k):
        calls.append(1)
        raise AssertionError("cargar la muestra NO debe llamar al optimizador")

    monkeypatch.setattr(app_module, "optimize", boom)
    return calls


@pytest.fixture()
def real_db(tmp_path):
    """Una base 'real' con datos, que nunca debe cambiar."""
    path = str(tmp_path / "cortes.db")
    c = create_app(path).test_client()
    assert c.post("/api/lotes", json=dict(codigo="REAL-1", ancho=2440, alto=1220, espesor=3, color="Blanco",
                                          textura="Liso", cantidad=7)).status_code == 201
    assert c.post("/api/ordenes", json=dict(numero="OP-REAL", tipo_persiana="Manual", ancho_final=300,
                                            alto_final=200, cantidad=2, color="Blanco", textura="Liso",
                                            espesor=3)).status_code == 201
    return path


def test_sample_loads_only_inputs_and_never_optimizes(tmp_path, real_db, no_optimizer):
    before_real = _sha(real_db)
    demo = str(tmp_path / "demo_cuaderno.db")
    c = create_app(demo).test_client()
    assert c.get("/api/estado").json["demo_cuaderno"] is True

    r = c.post("/api/demo/muestra-cuaderno")
    assert r.status_code == 200, r.json
    assert r.json["mensaje"] == "Muestra cargada. Pulsa Optimizar"
    assert no_optimizer == []                                   # no se llamó al optimizador
    assert c.get("/api/corridas").json == []                    # no se creó ninguna corrida
    assert _counts(demo)["corridas"] == 0

    lotes = c.get("/api/lotes").json
    assert len(lotes) == 1
    l = lotes[0]
    assert (l["codigo"], l["ancho"], l["alto"], l["espesor"], l["color"], l["textura"],
            l["veta_direccional"], l["cantidad"], l["es_retazo"]) == \
           ("MUESTRA-CUADERNO", 240, 160, 1, "Blanco", "Liso", 0, 1, 0)   # inventario sin descontar

    ords = c.get("/api/ordenes").json
    assert [o["numero"] for o in ords] == ["MUESTRA-01", "MUESTRA-02"]  # MUESTRA-01 primero
    assert all(o["tipo_persiana"] == "Manual" and o["prioridad"] == "Normal" and o["estado"] == "pendiente"
               and (o["color"], o["textura"], o["espesor"]) == ("Blanco", "Liso", 1) for o in ords)
    piezas = [(p["ancho"], p["alto"], p["cantidad"], p["veta"], p["cortadas"]) for o in ords for p in o["piezas"]]
    assert piezas == [(110, 70, 2, "ancho", 0), (150, 60, 1, "ancho", 0)]

    p = c.get("/api/parametros").json
    exp = dict(kerf=2, refilado=5, separacion_refilado="adicional", retazo_min_largo=60, retazo_min_ancho=40,
               modo_corte="guillotina", seleccion_hoja="ambas", modo_aptitud="normalizada", w1=1, w2=0.5,
               w3=0.3, w4=1, ventana_tolerancia=2, semilla=7, poblacion=30, generaciones=60,
               estancamiento=25, tiempo_max=10)
    assert {k: p[k] for k in exp} == exp

    assert _sha(real_db) == before_real                          # la base real no cambió


def test_repeating_the_load_does_not_duplicate(tmp_path, no_optimizer):
    demo = str(tmp_path / "demo_cuaderno.db")
    c = create_app(demo).test_client()
    for _ in range(3):
        assert c.post("/api/demo/muestra-cuaderno").status_code == 200
    assert _counts(demo) == {"lotes": 1, "ordenes": 2, "piezas": 2, "corridas": 0}


def test_reload_after_a_rehearsal_restores_the_initial_state(tmp_path):
    """Si en un ensayo se optimizó y confirmó (inventario descontado, retazo
    dado de alta), volver a cargar la muestra regresa al estado inicial."""
    demo = str(tmp_path / "demo_cuaderno.db")
    c = create_app(demo).test_client()
    assert c.post("/api/demo/muestra-cuaderno").status_code == 200
    c.put("/api/parametros", json={"tiempo_max": 2}, headers=PIN)  # ensayo corto
    run = c.post("/api/corridas", json={}).json
    assert c.post(f"/api/corridas/{run['id']}/confirmar").status_code == 200
    assert c.get("/api/ordenes").json == []                        # el ensayo consumió la muestra

    r = c.post("/api/demo/muestra-cuaderno")
    assert r.status_code == 200
    assert _counts(demo) == {"lotes": 1, "ordenes": 2, "piezas": 2, "corridas": 0}
    l = c.get("/api/lotes").json
    assert [(x["codigo"], x["cantidad"]) for x in l] == [("MUESTRA-CUADERNO", 1)]
    assert c.get("/api/parametros").json["tiempo_max"] == 10
    assert c.get("/api/corridas").json == []
    # la siguiente corrida de la exposición vuelve a ser C-0001
    assert c.post("/api/corridas", json={}).json["etiqueta"] == "C-0001"


@pytest.mark.parametrize("name", ["cortes.db", "demo.db", "produccion.db", "t.db"])
def test_refuses_any_base_that_is_not_the_separate_demo(tmp_path, name, no_optimizer):
    path = str(tmp_path / name)
    c = create_app(path).test_client()
    c.post("/api/lotes", json=dict(codigo="REAL-1", ancho=2440, alto=1220, espesor=3, color="Blanco",
                                   textura="Liso", cantidad=7))
    before = _sha(path)
    r = c.post("/api/demo/muestra-cuaderno")
    assert r.status_code == 403
    assert "demo" in r.json["error"]
    assert c.get("/api/estado").json["demo_cuaderno"] is False
    assert _sha(path) == before
    assert [x["codigo"] for x in c.get("/api/lotes").json] == ["REAL-1"]


def test_sample_data_is_in_millimetres_and_matches_the_notebook_drawing():
    """Los datos de la muestra son los del dibujo (cm x 10 = mm)."""
    (h,) = muestra.INVENTARIO
    assert (h["ancho"], h["alto"]) == (24 * 10, 16 * 10)
    piezas = [(p["ancho"], p["alto"], p["cantidad"]) for o in muestra.PEDIDOS for p in o["piezas"]]
    assert piezas == [(110, 70, 2), (150, 60, 1)]
    assert muestra.es_base_demo("x/demo_cuaderno.db") and not muestra.es_base_demo("x/cortes.db")
    assert not muestra.es_base_demo("x/demo.db")


def test_manual_layout_reference_values():
    """Cálculo independiente del acomodo MANUAL del cuaderno (referencia, no
    resultado del programa): P1, P2, P3 y R1 en mm."""
    from cortes.packing import PackParams, Placement, Rect, SheetLayout, SheetUnit
    from cortes.retazos import classify_offcuts
    from cortes.validate import check_layout
    p = PackParams(kerf=2, trim=5, offcut_min_long=60, offcut_min_short=40, guillotine=True, trim_kerf=True)
    assert p.edge == 7  # 0.7 cm: refilado 0.5 + separación 0.2
    l = SheetLayout(SheetUnit("MUESTRA#1", 1, "MUESTRA-CUADERNO", 240, 160),
                    [Placement(0, 7, 7, 110, 70, False), Placement(1, 119, 7, 110, 70, False),
                     Placement(2, 7, 79, 150, 60, False)],
                    [Rect(159, 79, 74, 74)])
    assert check_layout(l, p) == []
    assert (l.area, l.used_area, l.offcut_area, l.scrap_area) == (38400, 24400, 5476, 8524)
    assert l.used_area / l.area * 100 == pytest.approx(63.5416667, abs=1e-7)
    assert l.offcut_area / l.area * 100 == pytest.approx(14.2604167, abs=1e-7)
    assert l.scrap_area / l.area * 100 == pytest.approx(22.1979167, abs=1e-7)
    # La clasificación común asigna exactamente R1 a ese acomodo
    assert [(r.x, r.y, r.w, r.h) for r in classify_offcuts(l, p)] == [(159, 79, 74, 74)]
