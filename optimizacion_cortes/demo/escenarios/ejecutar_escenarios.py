"""Escenarios de demostración repetibles (doc/PRUEBAS_DEMOSTRACION.md, b a i).

Cada escenario crea una base TEMPORAL nueva con el inventario del caso maestro,
aplica un cambio y compara el resultado con lo esperado. Nunca toca la base
real ni la base de demostración.

Uso (desde la raíz del repositorio, con el entorno del backend):
    python optimizacion_cortes/demo/escenarios/ejecutar_escenarios.py
    python optimizacion_cortes/demo/escenarios/ejecutar_escenarios.py b c     # solo algunos
"""
from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
DEMO = os.path.dirname(HERE)
BACKEND = os.path.join(os.path.dirname(DEMO), "backend")
sys.path.insert(0, BACKEND)
sys.path.insert(0, DEMO)

import app as app_module  # noqa: E402
import preparar_demo  # noqa: E402

PIN = {"X-Admin-Pin": os.environ.get("SPRINTWINDOW_ADMIN_PIN", "1234")}
RESULTS = []


def fresh(until="base"):
    d = tempfile.mkdtemp()
    c, runs = preparar_demo.build(os.path.join(d, "demo_escenario.db"), until)
    return c, runs


def expect(scenario, what, ok, got):
    RESULTS.append((scenario, what, ok))
    print(f"  [{'OK' if ok else 'FALLA'}] {what} -> {got}")


def post_order(c, **kw):
    b = dict(cliente="Escenario", tipo_persiana="Manual", espesor=1, prioridad="Normal")
    b.update(kw)
    return c.post("/api/ordenes", json=b)


def esc_b():
    print("b) Falta de stock, pieza que no cabe, material incorrecto y entrada inválida")
    c, _ = fresh()
    post_order(c, numero="OP-201", ancho_final=50, alto_final=50, cantidad=1, color="Rojo", textura="Liso")
    post_order(c, numero="OP-202", ancho_final=300, alto_final=200, cantidad=1, color="Blanco", textura="Liso")
    post_order(c, numero="OP-203", ancho_final=50, alto_final=50, cantidad=1, color="Blanco", textura="Liso", espesor=2)
    run = c.post("/api/corridas", json={}).json
    st = {o["numero"]: o for o in run["ordenes"]}
    expect("b", "OP-201 (Rojo, sin lotes) queda pendiente sin material", st["OP-201"]["estado_cobertura"] == "sin_material",
           st["OP-201"]["motivo"])
    expect("b", "OP-202 (300x200 > hoja 240x160) no se coloca", st["OP-202"]["colocadas"] == 0, st["OP-202"]["motivo"])
    expect("b", "OP-203 (espesor 2 mm, RN-01) no usa hojas de 1 mm", st["OP-203"]["colocadas"] == 0, st["OP-203"]["motivo"])
    expect("b", "El plan se marca parcial, no como éxito", run["metricas"]["estado_solucion"] == "parcial",
           run["metricas"]["aviso"])
    with open(os.path.join(HERE, "ordenes_invalidas.csv"), "rb") as f:
        r = c.post("/api/ordenes/importar", data={"archivo": (io.BytesIO(f.read()), "ordenes_invalidas.csv"),
                                                  "confirmar": "1"})
    expect("b", "Archivo inválido: 422 y errores por fila/campo", r.status_code == 422,
           [(e["fila"], e["campo"]) for e in r.json["errores"]])
    n = len(c.get("/api/ordenes").json)
    expect("b", "Nada del archivo inválido se cargó (atomicidad)", n == 6, f"{n} órdenes en cola")
    r = c.post("/api/lotes", json=dict(codigo="X", ancho="nan", alto=100, espesor=1, color="Blanco", textura="Liso",
                                       cantidad=1.5))
    expect("b", "Lote con NaN y cantidad 1.5: 400 sin truncar", r.status_code == 400,
           [e["mensaje"] for e in r.json["errores"]])
    c2, _ = fresh()
    post_order(c2, numero="OP-204", ancho_final=50, alto_final=50, cantidad=1, color="Rojo", textura="Liso")
    c2.delete(f"/api/ordenes/{[o for o in c2.get('/api/ordenes').json if o['numero'] != 'OP-204'][0]['id']}")
    for o in c2.get("/api/ordenes").json:
        if o["numero"] != "OP-204":
            c2.delete(f"/api/ordenes/{o['id']}")
    run = c2.post("/api/corridas", json={}).json
    m = run["metricas"]
    expect("b", "Solo órdenes sin material: 'sin solución' y porcentajes N/A",
           m["estado_solucion"] == "sin_solucion" and m["merma_neta"] is None and m["adherencia_cola"] is None,
           {k: m[k] for k in ("estado_solucion", "aprovechamiento", "merma_neta", "adherencia_cola")})
    expect("b", "No se puede confirmar ni exportar un plan vacío",
           c2.post(f"/api/corridas/{run['id']}/confirmar").status_code == 422
           and c2.get(f"/api/corridas/{run['id']}/planos.zip").status_code == 409, "422 / 409")


def esc_c():
    print("c) La veta impide el giro; una hoja sin veta permite el giro necesario")
    c, _ = fresh()
    for o in c.get("/api/ordenes").json:
        c.delete(f"/api/ordenes/{o['id']}")
    # Pieza 200 x 100 con la veta a lo largo del ALTO: debe ir con sus 200 mm verticales.
    # Hoja de 240 x 160 con veta: zona de colocación 226 x 146 -> 200 > 146, no cabe y NO se gira.
    pieza = [{"componente": "Lama", "ancho": 200, "alto": 100, "cantidad": 1, "veta": "alto"}]
    post_order(c, numero="OP-301", color="Madera", textura="Veta", piezas=pieza)
    post_order(c, numero="OP-302", color="Blanco", textura="Liso", piezas=pieza)
    run = c.post("/api/corridas", json={}).json
    st = {o["numero"]: o for o in run["ordenes"]}
    expect("c", "Madera (veta): la pieza no se gira y queda pendiente", st["OP-301"]["colocadas"] == 0,
           st["OP-301"]["motivo"])
    pl = [p for s in run["hojas"] for p in s["piezas"] if p["orden"] == "OP-302"]
    expect("c", "Blanco (sin veta): se coloca girada ⟳90°", len(pl) == 1 and pl[0]["rotada"],
           pl[0] if pl else None)


def esc_d():
    print("d) Kerf, refilado, ausencia de solapes, límites y retazo mínimo")
    c, runs = fresh("corrida1")
    run = runs["C-0001"]
    k, e = run["parametros"]["kerf"], run["parametros"]["refilado"] + run["parametros"]["kerf"]
    worst_gap, worst_edge = 1e9, 1e9
    for s in run["hojas"]:
        rs = [(p["x"], p["y"], p["ancho"], p["alto"]) for p in s["piezas"]] + \
             [(r["x"], r["y"], r["ancho"], r["alto"]) for r in s["retazos"]]
        for i, a in enumerate(rs):
            worst_edge = min(worst_edge, a[0], a[1], s["ancho"] - a[0] - a[2], s["alto"] - a[1] - a[3])
            for b in rs[i + 1:]:
                g = max(b[0] - a[0] - a[2], a[0] - b[0] - b[2], b[1] - a[1] - a[3], a[1] - b[1] - b[3])
                worst_gap = min(worst_gap, g)
    expect("d", f"Separación mínima entre elementos >= kerf ({k:g} mm)", worst_gap >= k - 1e-9, f"{worst_gap:g} mm")
    expect("d", f"Distancia mínima al borde >= refilado + kerf ({e:g} mm)", worst_edge >= e - 1e-9, f"{worst_edge:g} mm")
    c.put("/api/parametros", json={"retazo_min_largo": 80}, headers=PIN)
    run2 = c.post("/api/corridas", json={}).json
    m = run2["metricas"]
    rets = [(r["ancho"], r["alto"]) for s in run2["hojas"] for r in s["retazos"]]
    expect("d", "Con L_min = 80: todo retazo mide >= 80 x 40 (el de 74 x 74 ya no califica)",
           all(max(r) >= 80 and min(r) >= 40 for r in rets) and (74.0, 74.0) not in rets, rets)
    expect("d", "Las áreas siguen cuadrando: A_material = A_piezas + A_retazos + A_merma",
           abs(m["area_material"] - m["area_piezas"] - m["area_retazos"] - m["area_merma"]) < 1e-6,
           f"{m['area_material']:g} = {m['area_piezas']:g} + {m['area_retazos']:g} + {m['area_merma']:g}")


def esc_e():
    print("e) Cambiar la cola: nuevo plan y métricas globales coherentes")
    c, runs = fresh("corrida1")
    q = c.get("/api/ordenes").json
    ids = [o["id"] for o in q]
    nums = [o["numero"] for o in q]
    expect("e", "Cola inicial (urgente primero)", nums == ["OP-102", "OP-101", "OP-103"], nums)
    new = [ids[2], ids[1], ids[0]]  # OP-103, OP-101, OP-102
    c.post("/api/ordenes/reordenar", json={"ids": new})
    old = c.get(f"/api/corridas/{runs['C-0001']['id']}").json
    expect("e", "La simulación anterior queda obsoleta", old["estado"] == "obsoleta", old["estado"])
    run = c.post("/api/corridas", json={}).json
    seq = [s["codigo"] for s in run["hojas"]]
    expect("e", "Ahora se corta primero la hoja Blanca (contiene OP-103)", seq[0] == "MQ-BL-240", seq)
    m = run["metricas"]
    expect("e", "Áreas globales iguales (mismas piezas y hojas) y adherencia recalculada",
           m["area_piezas"] == 48400 and m["area_material"] == 76800 and m["adherencia_denominador"] == 3,
           {k: m[k] for k in ("aprovechamiento", "merma_neta", "adherencia_cola", "adherencia_estricta")})


def esc_f():
    print("f) Cambio durante el cálculo, plan obsoleto y doble confirmación")
    c, _ = fresh()
    real = app_module.optimize
    lote = next(x for x in c.get("/api/lotes").json if x["codigo"] == "MQ-BL-240")

    def racing(lots, orders, params):
        res = real(lots, orders, params)
        c.put(f"/api/lotes/{lote['id']}", json={"color": "Rojo", "ancho": 50, "alto": 50})
        return res

    app_module.optimize = racing
    try:
        r = c.post("/api/corridas", json={})
    finally:
        app_module.optimize = real
    expect("f", "Edición del lote mientras optimiza: 409 y no se guarda el plan",
           r.status_code == 409 and c.get("/api/corridas").json == [], r.json.get("error"))
    c, runs = fresh("corrida1")
    rid = runs["C-0001"]["id"]
    lote = next(x for x in c.get("/api/lotes").json if x["codigo"] == "MQ-BL-240")
    c.put(f"/api/lotes/{lote['id']}", json={"costo_unitario": 11})
    r = c.post(f"/api/corridas/{rid}/confirmar")
    expect("f", "Cambio después de simular: confirmar devuelve 409", r.status_code == 409, r.json.get("error"))
    run = c.post("/api/corridas", json={}).json
    r1 = c.post(f"/api/corridas/{run['id']}/confirmar")
    r2 = c.post(f"/api/corridas/{run['id']}/confirmar")
    expect("f", "Doble confirmación: la segunda se rechaza", r1.status_code == 200 and r2.status_code == 409,
           (r1.status_code, r2.status_code))


def esc_g():
    print("g) Confirmar: descuenta inventario, pendientes parciales, alta y reutilización de retazos")
    c, runs = fresh("corrida2")
    lots = {x["codigo"]: x for x in c.get("/api/lotes").json}
    expect("g", "Se descontaron 1 hoja Blanca y 1 de Madera", lots["MQ-BL-240"]["cantidad"] == 1
           and "MQ-MA-240" in lots and lots["MQ-MA-240"]["cantidad"] == 0,
           {k: v["cantidad"] for k, v in lots.items()})
    rz = runs["C-0002"]["hojas"][0]
    expect("g", "La segunda corrida usa el retazo RZ-C-0001-001 (74 x 74 mm)",
           rz["codigo"] == "RZ-C-0001-001" and rz["es_retazo"] and (rz["ancho"], rz["alto"]) == (74, 74),
           (rz["codigo"], rz["ancho"], rz["alto"]))
    c2, _ = fresh()
    for o in c2.get("/api/ordenes").json:
        c2.delete(f"/api/ordenes/{o['id']}")
    post_order(c2, numero="OP-206", ancho_final=200, alto_final=130, cantidad=4, color="Blanco", textura="Liso")
    run = c2.post("/api/corridas", json={}).json
    c2.post(f"/api/corridas/{run['id']}/confirmar")
    o = c2.get("/api/ordenes").json[0]
    expect("g", "Orden parcial: se cortan 2 de 4 y quedan 2 pendientes en la cola",
           o["numero"] == "OP-206" and o["piezas_pendientes"] == 2, f"{o['piezas_pendientes']} pendientes")


def esc_h():
    print("h) OX/PMX, elitismo y criterios de parada (el tiempo de 200/50 se mide con scripts/medir_rendimiento.py)")
    from cortes.ga import _ox, _pmx
    a = tuple((i, False) for i in range(8))
    b = tuple((i, True) for i in (3, 7, 5, 1, 6, 0, 2, 4))
    for name, f in (("OX", _ox), ("PMX", _pmx)):
        child = f(a, b, 2, 5)
        expect("h", f"{name}: hijo sin repetir ni perder piezas", sorted(g[0] for g in child) == list(range(8)), child)
    for cruce, extra, reason in (("OX", {"generaciones": 3, "estancamiento": 100}, "G_max"),
                                 ("PMX", {"generaciones": 500, "estancamiento": 2}, "Estancamiento")):
        c, _ = fresh()
        c.put("/api/parametros", json={"cruce": cruce, **extra}, headers=PIN)
        run = c.post("/api/corridas", json={}).json
        g = run["grupos"][0]
        mono = all(y <= x + 1e-12 for x, y in zip(g["historial"], g["historial"][1:]))
        expect("h", f"{cruce}: parada por {reason}; la mejor aptitud nunca empeora (elitismo)",
               reason in g["criterio_parada"] and mono, (g["criterio_parada"], g["generaciones"]))


def esc_i():
    print("i) PNG y ZIP: resolución, DPI y número de planos")
    from PIL import Image
    c, runs = fresh("corrida1")
    rid = runs["C-0001"]["id"]
    for s in runs["C-0001"]["hojas"]:
        im = Image.open(io.BytesIO(c.get(f"/api/corridas/{rid}/hojas/{s['hoja_id']}.png").data))
        expect("i", f"{s['hoja_id']}: >= 1920x1080 y 150-300 DPI",
               im.size[0] >= 1920 and im.size[1] >= 1080 and 150 <= round(im.info["dpi"][0]) <= 300,
               (im.size, im.info["dpi"]))
    z = zipfile.ZipFile(io.BytesIO(c.get(f"/api/corridas/{rid}/planos.zip").data))
    expect("i", "ZIP con un PNG por hoja", len(z.namelist()) == len(runs["C-0001"]["hojas"]), z.namelist())


ALL = {"b": esc_b, "c": esc_c, "d": esc_d, "e": esc_e, "f": esc_f, "g": esc_g, "h": esc_h, "i": esc_i}

if __name__ == "__main__":
    pick = [x for x in sys.argv[1:] if x in ALL] or list(ALL)
    for k in pick:
        ALL[k]()
    bad = [r for r in RESULTS if not r[2]]
    print(f"\n{len(RESULTS) - len(bad)} de {len(RESULTS)} comprobaciones correctas.")
    if bad:
        print(json.dumps(bad, ensure_ascii=False))
        sys.exit(1)
