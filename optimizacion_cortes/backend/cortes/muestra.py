"""Muestra del cuaderno: datos de la demostración frente al profesor.

Carga ÚNICAMENTE inventario, pedidos y parámetros. NO optimiza, NO confirma
cortes y NO descuenta inventario: la optimización la ejecuta el equipo durante
la exposición con el botón "Optimizar".

Seguridad de los datos reales:
- Sólo trabaja sobre una base de demostración SEPARADA cuyo archivo se llama
  `demo_cuaderno*.db` (por defecto backend/data/demo_cuaderno.db, que crea
  `python app.py --demo`). En cualquier otra base (cortes.db, demo.db del caso
  maestro, etc.) se niega y no escribe nada.
- Dentro de esa base dedicada, cargar la muestra la deja EXACTAMENTE en el
  estado inicial de la demostración: reemplaza inventario, cola y corridas de
  ensayos anteriores por los datos de la muestra. Por eso repetir la carga no
  duplica registros, aunque antes se haya optimizado o confirmado un ensayo.
- No toca los tipos de persiana (despiece).

Todas las medidas están en MILÍMETROS.
"""
from __future__ import annotations

import os

from . import db

DEMO_PREFIX = "demo_cuaderno"
DEMO_FILENAME = "demo_cuaderno.db"
MENSAJE_OK = "Muestra cargada. Pulsa Optimizar"

INVENTARIO = [
    {"codigo": "MUESTRA-CUADERNO", "ancho": 240.0, "alto": 160.0, "espesor": 1.0, "color": "Blanco",
     "textura": "Liso", "veta_direccional": 0, "cantidad": 1, "costo_unitario": None},
]

# En la cola, MUESTRA-01 va primero. Tipo Manual: las medidas son las de la
# pieza. Veta canónica de cada pieza: "ancho" (como la hoja no tiene veta
# direccional, el motor puede girarlas).
PEDIDOS = [
    {"numero": "MUESTRA-01", "cliente": "Muestra del cuaderno", "tipo_persiana": "Manual",
     "ancho_final": 110.0, "alto_final": 70.0, "cantidad": 2, "color": "Blanco", "textura": "Liso",
     "espesor": 1.0, "prioridad": "Normal",
     "piezas": [{"componente": "Pieza", "ancho": 110.0, "alto": 70.0, "cantidad": 2, "veta": "ancho"}]},
    {"numero": "MUESTRA-02", "cliente": "Muestra del cuaderno", "tipo_persiana": "Manual",
     "ancho_final": 150.0, "alto_final": 60.0, "cantidad": 1, "color": "Blanco", "textura": "Liso",
     "espesor": 1.0, "prioridad": "Normal",
     "piezas": [{"componente": "Pieza", "ancho": 150.0, "alto": 60.0, "cantidad": 1, "veta": "ancho"}]},
]

PARAMETROS = {
    "kerf": 2.0,
    "refilado": 5.0,
    "separacion_refilado": "adicional",
    "retazo_min_largo": 60.0,
    "retazo_min_ancho": 40.0,
    "modo_corte": "guillotina",
    "seleccion_hoja": "ambas",
    "modo_aptitud": "normalizada",
    "w1": 1.0, "w2": 0.5, "w3": 0.3, "w4": 1.0,
    "ventana_tolerancia": 2,
    "semilla": 7,
    "poblacion": 30,
    "generaciones": 60,
    "estancamiento": 25,
    "tiempo_max": 10.0,
    # No los fija la muestra: se dejan explícitamente en su valor por defecto
    # para que la corrida sea reproducible aunque alguien los haya cambiado.
    "peso_urgente": db.DEFAULT_PARAMS["peso_urgente"],
    "cruce": db.DEFAULT_PARAMS["cruce"],
    "prob_cruce": db.DEFAULT_PARAMS["prob_cruce"],
    "prob_mutacion": db.DEFAULT_PARAMS["prob_mutacion"],
    "penalizar_faltantes": db.DEFAULT_PARAMS["penalizar_faltantes"],
}


class BaseNoPermitida(Exception):
    pass


def es_base_demo(path: str | None) -> bool:
    """True sólo para archivos demo_cuaderno*.db."""
    if not path:
        return False
    name = os.path.basename(os.path.abspath(path)).lower()
    return name.startswith(DEMO_PREFIX) and name.endswith(".db")


def cargar(con, path: str) -> dict:
    """Deja la base de demostración con la muestra. Devuelve un resumen.

    No llama al optimizador ni crea corridas. Todo ocurre en una transacción.
    """
    if not es_base_demo(path):
        raise BaseNoPermitida(
            "La muestra sólo se carga en la base de demostración separada (archivo demo_cuaderno.db); "
            "esta base no se modificó. Detenga el servidor e inícielo con: python app.py --demo")
    with db.tx(con):
        # Estado inicial de la demostración (sólo en esta base dedicada)
        con.execute("DELETE FROM piezas")
        con.execute("DELETE FROM ordenes")
        con.execute("DELETE FROM lotes")
        con.execute("DELETE FROM corridas")
        # Que la primera corrida de la exposición vuelva a ser C-0001
        con.execute("DELETE FROM sqlite_sequence WHERE name IN ('corridas', 'lotes', 'ordenes', 'piezas')")
        for l in INVENTARIO:
            con.execute("INSERT INTO lotes(codigo, ancho, alto, espesor, color, textura, veta_direccional,"
                        " cantidad, costo_unitario, es_retazo, origen) VALUES (?,?,?,?,?,?,?,?,?,0,?)",
                        (l["codigo"], l["ancho"], l["alto"], l["espesor"], l["color"], l["textura"],
                         l["veta_direccional"], l["cantidad"], l["costo_unitario"], "muestra del cuaderno"))
        for pos, o in enumerate(PEDIDOS):
            cur = con.execute("INSERT INTO ordenes(numero, cliente, tipo_persiana, ancho_final, alto_final,"
                              " cantidad, color, textura, espesor, prioridad, posicion)"
                              " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                              (o["numero"], o["cliente"], o["tipo_persiana"], o["ancho_final"],
                               o["alto_final"], o["cantidad"], o["color"], o["textura"], o["espesor"],
                               o["prioridad"], pos))
            for p in o["piezas"]:
                con.execute("INSERT INTO piezas(orden_id, componente, ancho, alto, cantidad, veta)"
                            " VALUES (?,?,?,?,?,?)",
                            (cur.lastrowid, p["componente"], p["ancho"], p["alto"], p["cantidad"], p["veta"]))
        db.set_params(con, PARAMETROS)
        db.bump_revision(con)
    return {"ok": True, "mensaje": MENSAJE_OK,
            "lotes": len(INVENTARIO), "ordenes": len(PEDIDOS),
            "piezas": sum(p["cantidad"] for o in PEDIDOS for p in o["piezas"]),
            "corridas": 0}
