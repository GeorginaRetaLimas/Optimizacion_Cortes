"""Prepara o reinicia la BASE DE DEMOSTRACIÓN con el caso maestro.

NO toca la base real (backend/data/cortes.db): solo trabaja con archivos cuyo
nombre empieza con "demo" y se niega a usar la base por defecto.

Uso (desde la raíz del repositorio):
    python optimizacion_cortes/demo/preparar_demo.py                      # base lista, sin optimizar
    python optimizacion_cortes/demo/preparar_demo.py --hasta corrida1     # + optimiza C-0001
    python optimizacion_cortes/demo/preparar_demo.py --hasta confirmada   # + confirma C-0001 y carga OP-104
    python optimizacion_cortes/demo/preparar_demo.py --hasta corrida2     # + optimiza C-0002 (reutiliza el retazo)
    python optimizacion_cortes/demo/preparar_demo.py --congelar           # todo lo anterior y guarda la evidencia
    python optimizacion_cortes/demo/preparar_demo.py --verificar          # compara contra la corrida congelada

Opciones: --db RUTA (por defecto optimizacion_cortes/backend/data/demo.db).
Después se arranca la aplicación sobre esa base:
    python optimizacion_cortes/backend/app.py --db optimizacion_cortes/backend/data/demo.db
"""
from __future__ import annotations

import argparse
import io
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                       # optimizacion_cortes/
BACKEND = os.path.join(ROOT, "backend")
REPO = os.path.dirname(ROOT)
DATA = os.path.join(HERE, "caso_maestro")
FROZEN = os.path.join(REPO, "doc", "evidencia", "caso_maestro")
REAL_DB = os.path.join(BACKEND, "data", "cortes.db")
sys.path.insert(0, BACKEND)

STEPS = ["base", "corrida1", "confirmada", "corrida2"]


def safe_db_path(path: str) -> str:
    path = os.path.abspath(path)
    name = os.path.basename(path)
    if os.path.normcase(path) == os.path.normcase(os.path.abspath(REAL_DB)):
        sys.exit("ERROR: esa es la base real (cortes.db). Este script solo reinicia bases de demostración.")
    env = os.environ.get("SPRINTWINDOW_DB")
    if env and os.path.normcase(path) == os.path.normcase(os.path.abspath(env)):
        sys.exit("ERROR: esa ruta es la base configurada en SPRINTWINDOW_DB. Use otra ruta para la demo.")
    if not name.lower().startswith("demo") or not name.lower().endswith(".db"):
        sys.exit("ERROR: por seguridad el archivo de la demo debe llamarse demo*.db (ej. demo.db).")
    return path


def signature(run: dict) -> dict:
    """Lo que la maqueta debe reproducir: hojas, IDs, coordenadas, rotaciones,
    retazos y secuencia; más las métricas globales."""
    return {
        "hojas": [{"hoja": s["hoja_id"], "lote": s["codigo"], "secuencia": s["secuencia"],
                   "piezas": [[p["orden"], p["componente"], p["x"], p["y"], p["ancho"], p["alto"], p["rotada"]]
                              for p in s["piezas"]],
                   "retazos": [[r["x"], r["y"], r["ancho"], r["alto"]] for r in s["retazos"]]}
                  for s in run["hojas"]],
        "metricas": {k: run["metricas"][k] for k in ("total_hojas", "area_material", "area_piezas", "area_retazos",
                                                     "area_merma", "aprovechamiento", "merma_neta", "pct_retazos",
                                                     "ordenes_cubiertas", "adherencia_cola")},
    }


def check(client, rv, what):
    if rv.status_code >= 300:
        sys.exit(f"ERROR en {what}: HTTP {rv.status_code} {rv.json}")
    return rv.json


def build(db: str, until: str):
    for suf in ("", "-wal", "-shm", "-journal"):
        if os.path.exists(db + suf):
            os.remove(db + suf)
    from app import create_app
    app = create_app(db)
    c = app.test_client()
    pin = {"X-Admin-Pin": os.environ.get("SPRINTWINDOW_ADMIN_PIN", "1234")}
    with open(os.path.join(DATA, "parametros.json"), encoding="utf-8") as f:
        check(c, c.put("/api/parametros", json=json.load(f), headers=pin), "parámetros")
    with open(os.path.join(DATA, "tipo_didactico.json"), encoding="utf-8") as f:
        t = json.load(f)
    check(c, c.put(f"/api/tipos/{t['nombre']}", json=t, headers=pin), "tipo didáctico")

    def imp(kind, fname):
        with open(os.path.join(DATA, fname), "rb") as f:
            data = f.read()
        return check(c, c.post(f"/api/{kind}/importar", data={"archivo": (io.BytesIO(data), fname), "confirmar": "1"}),
                     f"importar {fname}")

    imp("lotes", "inventario.csv")
    imp("ordenes", "ordenes.csv")
    runs = {}
    if STEPS.index(until) >= 1:
        runs["C-0001"] = check(c, c.post("/api/corridas", json={}), "optimizar C-0001")
    if STEPS.index(until) >= 2:
        check(c, c.post(f"/api/corridas/{runs['C-0001']['id']}/confirmar"), "confirmar C-0001")
        imp("ordenes", "ordenes_segunda_corrida.csv")
    if STEPS.index(until) >= 3:
        runs["C-0002"] = check(c, c.post("/api/corridas", json={}), "optimizar C-0002")
    return c, runs


def freeze(c, runs):
    os.makedirs(FROZEN, exist_ok=True)
    for label, run in runs.items():
        run = c.get(f"/api/corridas/{run['id']}").json
        with open(os.path.join(FROZEN, f"{label}.json"), "w", encoding="utf-8") as f:
            json.dump(run, f, ensure_ascii=False, indent=1)
        with open(os.path.join(FROZEN, f"{label}_firma.json"), "w", encoding="utf-8") as f:
            json.dump(signature(run), f, ensure_ascii=False, indent=1)
        with open(os.path.join(FROZEN, f"reporte_{label}.csv"), "wb") as f:
            f.write(c.get(f"/api/corridas/{run['id']}/reporte.csv").data)
        for s in run["hojas"]:
            base = os.path.join(FROZEN, f"{label}_{s['hoja_id']}_{s['codigo']}")
            with open(base + ".png", "wb") as f:
                f.write(c.get(f"/api/corridas/{run['id']}/hojas/{s['hoja_id']}.png").data)
            r = c.get(f"/api/corridas/{run['id']}/hojas/{s['hoja_id']}.png?plantilla=1")
            if r.status_code == 200:
                with open(base + "_plantilla_1a1.png", "wb") as f:
                    f.write(r.data)
    for fname in os.listdir(DATA):  # copia de las entradas usadas
        shutil.copy(os.path.join(DATA, fname), os.path.join(FROZEN, "entrada_" + fname))
    print(f"Evidencia congelada en {FROZEN}")


def verify(runs) -> bool:
    ok = True
    for label, run in runs.items():
        path = os.path.join(FROZEN, f"{label}_firma.json")
        if not os.path.exists(path):
            print(f"{label}: no hay corrida congelada ({path}); ejecute --congelar")
            ok = False
            continue
        with open(path, encoding="utf-8") as f:
            frozen = json.load(f)
        now = json.loads(json.dumps(signature(run)))
        same = now == frozen
        print(f"{label}: {'IGUAL a la corrida congelada' if same else 'DIFERENTE a la corrida congelada'}")
        ok &= same
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(BACKEND, "data", "demo.db"))
    ap.add_argument("--hasta", choices=STEPS, default="base")
    ap.add_argument("--congelar", action="store_true", help="recorre todo y guarda JSON, PNG y plantillas")
    ap.add_argument("--verificar", action="store_true", help="recorre todo y compara con lo congelado")
    a = ap.parse_args()
    db = safe_db_path(a.db)
    os.makedirs(os.path.dirname(db), exist_ok=True)
    until = "corrida2" if (a.congelar or a.verificar) else a.hasta
    c, runs = build(db, until)
    for label, run in runs.items():
        m = run["metricas"]
        print(f"{label}: {m['total_hojas']} hoja(s), aprovechamiento {m['aprovechamiento']:.4f} %, "
              f"retazos {m['pct_retazos']:.4f} %, merma {m['merma_neta']:.4f} %, "
              f"órdenes {m['ordenes_cubiertas']}/{m['ordenes_total']}")
    if a.congelar:
        freeze(c, runs)
    if a.verificar and not verify(runs):
        sys.exit(1)
    if a.congelar or a.verificar:
        # deja la base lista para empezar la presentación desde cero
        build(db, a.hasta)
    print(f"Base de demostración lista: {db} (etapa: {a.hasta})")
    print(f"Arranque: python {os.path.relpath(os.path.join(BACKEND, 'app.py'))} --db {os.path.relpath(db)}")


if __name__ == "__main__":
    main()
