"""RNF-01: mide el tiempo con 200 piezas y 50 hojas, y compara la calidad de
las políticas de hoja y de los modos de aptitud.

Uso (desde optimizacion_cortes/backend):
    python scripts/medir_rendimiento.py            # todo (varios minutos)
    python scripts/medir_rendimiento.py --rapido   # solo tiempos con parámetros por defecto

Registra el hardware y la versión de Python para que el resultado se pueda
contrastar en otro equipo. No toca la base de datos real: la prueba extremo a
extremo usa una base temporal.
"""
from __future__ import annotations

import io
import os
import platform
import random
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cortes.db import DEFAULT_PARAMS  # noqa: E402
from cortes.optimizer import optimize  # noqa: E402


def hardware() -> str:
    cpu = platform.processor() or ""
    try:
        with open("/proc/cpuinfo") as f:
            for line in f:
                if line.startswith("model name"):
                    cpu = line.split(":", 1)[1].strip()
                    break
    except OSError:
        pass
    return f"{cpu} · {os.cpu_count()} hilos · {platform.system()} {platform.release()} · Python {platform.python_version()}"


def instance(n_materials: int, seed: int = 2):
    """200 piezas y 50 hojas repartidas entre `n_materials` materiales."""
    rng = random.Random(seed)
    colors = ["Blanco", "Gris", "Nogal", "Beige"][:n_materials]
    lots, orders = [], []
    per = 50 // n_materials
    for k, c in enumerate(colors):
        veta = c == "Nogal"
        n1 = per - per // 2
        lots.append(dict(id=2 * k + 1, codigo=f"{c}-2440", ancho=2440, alto=1220, espesor=3, color=c, textura="T",
                         veta_direccional=veta, cantidad=n1, costo_unitario=0, es_retazo=0))
        lots.append(dict(id=2 * k + 2, codigo=f"{c}-3050", ancho=3050, alto=1220, espesor=3, color=c, textura="T",
                         veta_direccional=veta, cantidad=per - n1 + (50 - per * n_materials if k == 0 else 0),
                         costo_unitario=0, es_retazo=0))
    for i in range(20):
        c = colors[i % n_materials]
        orders.append(dict(id=i, numero=f"OP-{i}", cliente="", tipo_persiana="Manual", color=c, textura="T",
                           espesor=3, prioridad="Urgente" if i % 7 == 3 else "Normal", posicion=i,
                           piezas=[dict(id=i * 10 + j, componente="P",
                                        ancho=rng.choice([300, 450, 600, 800, 1200]),
                                        alto=rng.choice([150, 200, 400, 600]), pendientes=5, veta="ancho")
                                   for j in range(2)]))
    assert sum(l["cantidad"] for l in lots) == 50
    assert sum(p["pendientes"] for o in orders for p in o["piezas"]) == 200
    return lots, orders


def fmt(v, d=2):
    return "N/A" if v is None else f"{v:.{d}f}"


def timing():
    print("## Tiempos con parámetros por defecto (T_max = 25 s)\n")
    print(f"Equipo: {hardware()}\n")
    print("| Caso | Materiales | Segundos | Hojas | Aprov. % | Merma % | Retazos % | Adherencia % | Piezas colocadas |")
    print("|---|---|---|---|---|---|---|---|---|")
    for nm in (1, 2, 4):
        lots, orders = instance(nm)
        t0 = time.monotonic()
        r = optimize(lots, orders, dict(DEFAULT_PARAMS, semilla=1))
        dt = time.monotonic() - t0
        m = r["metricas"]
        print(f"| 200 piezas / 50 hojas | {nm} | {dt:.2f} | {m['total_hojas']} | {fmt(m['aprovechamiento'])} | "
              f"{fmt(m['merma_neta'])} | {fmt(m['pct_retazos'])} | {fmt(m['adherencia_cola'])} | "
              f"{m['piezas_colocadas']}/200 |")
    # Extremo a extremo por la API: importar inventario y órdenes, optimizar, descargar ZIP
    from app import create_app
    d = tempfile.mkdtemp()
    app = create_app(os.path.join(d, "rnf01.db"))
    c = app.test_client()
    lots, orders = instance(4)
    inv = "codigo,ancho,alto,espesor,color,textura,veta_direccional,cantidad\n" + "".join(
        f"{l['codigo']},{l['ancho']},{l['alto']},3,{l['color']},T,{'si' if l['veta_direccional'] else 'no'},"
        f"{l['cantidad']}\n" for l in lots)
    c.post("/api/lotes/importar", data={"archivo": (io.BytesIO(inv.encode()), "inv.csv"), "confirmar": "1"})
    ords = "numero,tipo_persiana,ancho_final,alto_final,cantidad,color,textura,espesor,prioridad\n"
    for o in orders:
        for j, p in enumerate(o["piezas"]):
            ords += f"{o['numero']}-{j},Manual,{p['ancho']},{p['alto']},{p['pendientes']},{o['color']},T,3,{o['prioridad']}\n"
    t0 = time.monotonic()
    r1 = c.post("/api/ordenes/importar", data={"archivo": (io.BytesIO(ords.encode()), "ord.csv"), "confirmar": "1"})
    t1 = time.monotonic()
    run = c.post("/api/corridas", json={})
    t2 = time.monotonic()
    z = c.get(f"/api/corridas/{run.json['id']}/planos.zip")
    t3 = time.monotonic()
    print(f"\nExtremo a extremo por la API (4 materiales, 40 órdenes): importar {t1 - t0:.2f} s "
          f"(HTTP {r1.status_code}) · optimizar {t2 - t1:.2f} s (HTTP {run.status_code}) · "
          f"generar ZIP de {run.json['metricas']['total_hojas']} planos {t3 - t2:.2f} s "
          f"({len(z.data) / 1e6:.1f} MB). El requisito RNF-01 aplica al motor (optimizar).")


def quality():
    print("\n## Calidad por política de hoja y modo de aptitud (1 material, 200 piezas, 50 hojas, T_max 25 s)\n")
    print("| Política | Aptitud | Hojas | Área material m² | Aprov. % | Merma % | Retazos % | Adherencia % | Seg. |")
    print("|---|---|---|---|---|---|---|---|---|")
    lots, orders = instance(1)
    for pol in ("mayor_area", "menor_area", "ambas"):
        for modo in ("normalizada", "ers"):
            t0 = time.monotonic()
            r = optimize(lots, orders, dict(DEFAULT_PARAMS, semilla=1, seleccion_hoja=pol, modo_aptitud=modo))
            m = r["metricas"]
            print(f"| {pol} | {modo} | {m['total_hojas']} | {m['area_material'] / 1e6:.3f} | "
                  f"{fmt(m['aprovechamiento'])} | {fmt(m['merma_neta'])} | {fmt(m['pct_retazos'])} | "
                  f"{fmt(m['adherencia_cola'])} | {time.monotonic() - t0:.1f} |")
    b = r["baseline"]
    print(f"\nBaseline didáctico por franjas (mismas entradas): {b['baseline']['total_hojas']} hojas, "
          f"merma {fmt(b['baseline']['merma_neta'])} %, aprovechamiento {fmt(b['baseline']['aprovechamiento'])} %.")


if __name__ == "__main__":
    timing()
    if "--rapido" not in sys.argv:
        quality()
