"""Orquestación del motor (RF-07, RF-08, RF-10).

1. Particiona órdenes e inventario por material (color, textura, espesor).
2. Corre un algoritmo genético independiente por cada subproblema, con un
   plazo global para toda la corrida (RNF-01).
3. Arma la secuencia global de corte y calcula sobre ELLA las métricas de
   simulación (RF-10), incluida la adherencia a la cola (RN-04, KPI 3).
4. Calcula un baseline independiente con las mismas entradas y reglas.

Convenciones de métricas (ver doc/MANUAL_USUARIO.md, sección "Cómo leer los números"):
- A_material = área bruta de las hojas y retazos usados (W x H completos).
- A_material = A_piezas + A_retazos + A_merma, por hoja y globalmente.
  La merma incluye el refilado, el kerf y los sobrantes menores que el mínimo
  de retazo; nada se cuenta dos veces porque la merma se obtiene por diferencia.
- Si no se usó ninguna hoja, los porcentajes son None (N/A): no hay denominador.
"""
from __future__ import annotations

import time
from collections import defaultdict

from .baseline import BASELINE_LABEL, shelf_pack
from .ga import FitnessParams, GAParams, GeneticOptimizer
from .packing import SHEET_POLICIES, PackParams, Piece, SheetUnit, order_stock
from .retazos import reclassify
from .validate import check_layout, check_solution


class OptimizationError(Exception):
    pass


# Parámetros nuevos con su valor por defecto (bases antiguas no los tienen)
PARAM_DEFAULTS = {
    "seleccion_hoja": "ambas",          # "mayor_area" | "menor_area" | "ambas"
    "modo_aptitud": "normalizada",      # "normalizada" | "ers"
    "penalizar_faltantes": True,
    "separacion_refilado": "adicional",  # "adicional" | "incluida"
}

KPI_ADHERENCIA = 95.0  # KPI 3: cumplimiento SUPERIOR al 95 %


def material_key(color: str, textura: str, espesor) -> tuple:
    return (str(color).strip().lower(), str(textura).strip().lower(), round(float(espesor), 3))


def material_label(sample: dict) -> str:
    return f"{sample['color']} / {sample['textura']} / {float(sample['espesor']):g} mm"


def pct(num: float, den: float):
    """Porcentaje o None (N/A) si no hay denominador."""
    return num / den * 100 if den > 0 else None


def pack_params(params: dict, allow_rotation: bool = True) -> PackParams:
    return PackParams(kerf=float(params["kerf"]), trim=float(params["refilado"]),
                      offcut_min_long=float(params["retazo_min_largo"]),
                      offcut_min_short=float(params["retazo_min_ancho"]),
                      guillotine=params["modo_corte"] == "guillotina",
                      allow_rotation=allow_rotation,
                      trim_kerf=params.get("separacion_refilado", "adicional") == "adicional")


def layout_areas(layout) -> dict:
    """Áreas (mm², sin redondear) y porcentajes de UNA hoja terminada.

    Se usa igual para el plan del AG y para el baseline: sólo depende de la
    hoja, de las piezas colocadas y de los retazos que asignó la clasificación
    común (retazos.classify_offcuts).
    A_material = A_piezas + A_retazos + A_merma.
    """
    area = layout.area
    return {"area": area, "area_piezas": layout.used_area, "area_retazos": layout.offcut_area,
            "area_merma": layout.scrap_area,
            "aprovechamiento": layout.used_area / area * 100,
            "merma": layout.scrap_area / area * 100,
            "pct_retazos": layout.offcut_area / area * 100}


def queue_adherence(orders: list[dict], sheets: list[dict], status: dict, window: int) -> dict:
    """Adherencia a la cola sobre la SECUENCIA GLOBAL FINAL de hojas.

    - Solo cuentan las órdenes COMPLETADAS en este plan (todas sus piezas
      pendientes quedaron colocadas). Las parciales y las que no tienen
      material se reportan en cobertura y no entran al denominador.
    - Terminación de una orden = número de secuencia de la última hoja que
      contiene una de sus piezas.
    - Las órdenes completadas se ordenan por terminación; los empates (dos
      órdenes que terminan en la misma hoja) se resuelven por su posición en la
      cola, que es como se entregan.
    - q_i = posición de la orden entre las completadas según la cola.
      r_i = posición obtenida. dT_i = max(0, r_i - q_i - ventana).
    - Adherencia = % de órdenes completadas con dT_i = 0. Sin órdenes
      completadas no hay denominador: N/A.
    """
    finish: dict[int, int] = {}
    for s in sheets:
        for p in s["piezas"]:
            finish[p["orden_id"]] = max(finish.get(p["orden_id"], 0), s["secuencia"])
    done = [o["id"] for o in orders if status.get(o["id"], {}).get("cubierta")
            and status[o["id"]]["requeridas"] > 0]
    q = {oid: i for i, oid in enumerate(done)}  # `orders` ya viene en orden de cola
    seq = sorted(done, key=lambda o: (finish.get(o, 0), q[o]))
    r = {oid: i for i, oid in enumerate(seq)}
    disp = {o: max(0, r[o] - q[o] - window) for o in done}
    strict = {o: max(0, r[o] - q[o]) for o in done}
    n = len(done)
    adh = pct(sum(1 for o in done if disp[o] == 0), n)
    adh0 = pct(sum(1 for o in done if strict[o] == 0), n)
    return {"desplazamiento": disp, "desplazamiento_estricto": strict, "terminacion": finish,
            "secuencia_terminacion": seq, "denominador": n, "adherencia": adh,
            "adherencia_estricta": adh0}


def optimize(lots: list[dict], orders: list[dict], params: dict) -> dict:
    t0 = time.monotonic()
    params = {**PARAM_DEFAULTS, **params}
    if params["separacion_refilado"] == "incluida" and params["refilado"] < params["kerf"]:
        raise OptimizationError("Con separación de refilado 'incluida', el margen de refilado debe ser "
                                "mayor o igual al kerf (RN-03).")
    policy = params["seleccion_hoja"]
    policies = list(SHEET_POLICIES) if policy == "ambas" else [policy]

    orders = sorted(orders, key=lambda o: (o["posicion"], o["id"]))
    queue_rank = {o["id"]: r for r, o in enumerate(orders)}

    # ---------------------------------------------------- RF-07: particionado
    groups: dict[tuple, dict] = defaultdict(lambda: {"orders": [], "lots": []})
    for o in orders:
        groups[material_key(o["color"], o["textura"], o["espesor"])]["orders"].append(o)
    for lot in sorted(lots, key=lambda l: l["id"]):
        if lot["cantidad"] > 0:
            groups[material_key(lot["color"], lot["textura"], lot["espesor"])]["lots"].append(lot)
    groups = {k: g for k, g in groups.items() if g["orders"]}

    t_budget = float(params["tiempo_max"])
    deadline = t0 + t_budget
    remaining_pieces = sum(int(pc["pendientes"]) for o in orders for pc in o["piezas"])

    sheets_out: list[dict] = []
    order_status: dict[int, dict] = {}
    group_summaries = []
    baseline_sheets: list[dict] = []
    # Identidad de las piezas sin colocar: (material, índice de la pieza dentro
    # del subproblema). Ambos métodos reciben la MISMA lista de piezas, así que
    # el mismo identificador es la misma pieza física de la misma orden.
    baseline_unplaced: list[tuple] = []
    ga_unplaced: list[tuple] = []

    for key, g in groups.items():
        # Piezas del subproblema (una por unidad pendiente de cortar)
        pieces: list[Piece] = []
        meta: list[dict] = []
        for o in g["orders"]:
            for pc in o["piezas"]:
                # Orientación canónica: la dimensión que debe seguir la veta va
                # sobre el eje X de la hoja (RN-02). veta = "ancho" | "alto".
                swap = pc.get("veta", "ancho") == "alto"
                w, h = float(pc["ancho"]), float(pc["alto"])
                if swap:
                    w, h = h, w
                for n in range(int(pc["pendientes"])):
                    pieces.append(Piece(len(pieces), w, h, o["id"], queue_rank[o["id"]]))
                    meta.append({"order": o, "piece": pc, "swap": swap})
        if not pieces:
            continue
        # Inventario del subproblema (una unidad por hoja física); la veta se
        # guarda POR HOJA (RN-02): una hoja lisa del mismo material sí permite girar.
        units = []
        for lot in g["lots"]:
            for n in range(int(lot["cantidad"])):
                units.append(SheetUnit(f"{lot['codigo']}#{n + 1}", lot["id"], lot["codigo"],
                                       float(lot["ancho"]), float(lot["alto"]),
                                       bool(lot.get("es_retazo")),
                                       float(lot.get("costo_unitario") or 0),
                                       directional=bool(lot["veta_direccional"])))
        n_dir = sum(1 for u in units if u.directional)
        pack = pack_params(params)
        fit = FitnessParams(w1=float(params["w1"]), w2=float(params["w2"]), w3=float(params["w3"]),
                            w4=float(params["w4"]),
                            window=int(params["ventana_tolerancia"]),
                            urgent_weight=float(params["peso_urgente"]),
                            disp_scale=len(orders) / max(1, len(g["orders"])),
                            mode=params["modo_aptitud"],
                            unplaced_penalty=bool(params["penalizar_faltantes"]))
        # Reparto del tiempo: proporcional a las piezas que faltan, dentro del
        # plazo global (ningún mínimo fijo puede hacer que la corrida se pase).
        left = max(0.0, deadline - time.monotonic())
        share = left * len(pieces) / max(1, remaining_pieces)
        remaining_pieces -= len(pieces)
        ga = GAParams(population=int(params["poblacion"]), generations=int(params["generaciones"]),
                      stagnation=int(params["estancamiento"]), time_limit=share,
                      crossover=params["cruce"], crossover_rate=float(params["prob_cruce"]),
                      mutation_rate=float(params["prob_mutacion"]),
                      seed=params.get("semilla"), deadline=deadline)
        prio = {o["id"]: (fit.urgent_weight if o["prioridad"] == "Urgente" else 1.0)
                for o in g["orders"]}
        if not units:  # sin inventario del material: nada que optimizar
            ga.generations = 0
        stocks = {pol: order_stock(units, pol) for pol in policies}
        result = GeneticOptimizer(pieces, stocks, pack, fit, ga, prio).run()
        best = result.best
        # RN-06: el plan final se reclasifica con la función COMÚN
        # (retazos.classify_offcuts), la misma que usa el baseline. Sólo lee la
        # geometría final: las piezas no se mueven y la búsqueda del AG no cambia.
        before = [[(q.piece, q.x, q.y, q.w, q.h, q.rotated) for q in l.placements] for l in best.layouts]
        reclassify(best.layouts, pack)
        if before != [[(q.piece, q.x, q.y, q.w, q.h, q.rotated) for q in l.placements]
                      for l in best.layouts]:
            raise OptimizationError("La clasificación de retazos alteró las piezas del plan")

        errors = [e for l in best.layouts for e in check_layout(l, pack, pieces)]
        errors += check_solution(best.layouts, best.unplaced, len(pieces))
        if errors:  # RNF-04: nunca se entrega un plano inválido
            raise OptimizationError("Validación geométrica fallida: " + "; ".join(errors[:5]))

        label = material_label(g["orders"][0])
        lot_by_id = {l["id"]: l for l in g["lots"]}

        def sheet_dict(layout, j, lot_by_id=lot_by_id, meta=meta, label=label, pack=pack):
            lot = lot_by_id[layout.unit.lot_id]
            pls = []
            for pl in layout.placements:
                m = meta[pl.piece]
                pls.append({
                    # "rotada": girada 90° respecto a su orientación de veta
                    # (la dimensión indicada en `veta` va paralela al eje X).
                    # En hojas con veta direccional nunca ocurre (RN-02).
                    "x": pl.x, "y": pl.y, "ancho": pl.w, "alto": pl.h,
                    "rotada": pl.rotated, "veta": "alto" if m["swap"] else "ancho",
                    "orden_id": m["order"]["id"], "orden": m["order"]["numero"],
                    "cliente": m["order"].get("cliente", ""),
                    "tipo": m["order"]["tipo_persiana"], "componente": m["piece"].get("componente", ""),
                    "pieza_id": m["piece"].get("id"),
                    "ancho_pieza": float(m["piece"]["ancho"]), "alto_pieza": float(m["piece"]["alto"]),
                })
            e = pack.edge
            return {
                "lote_id": lot["id"], "codigo": lot["codigo"], "unidad": layout.unit.uid,
                "es_retazo": bool(lot.get("es_retazo")),
                "ancho": layout.unit.w, "alto": layout.unit.h,
                "color": lot["color"], "textura": lot["textura"], "espesor": float(lot["espesor"]),
                "veta_direccional": bool(lot["veta_direccional"]),
                "material": label, "orden_en_grupo": j,
                "piezas": pls,
                "retazos": [{"x": r.x, "y": r.y, "ancho": r.w, "alto": r.h} for r in layout.offcuts],
                # Áreas en mm², sin redondear. area = A_material (bruta)
                **layout_areas(layout),
                "area_colocacion": max(0.0, layout.unit.w - 2 * e) * max(0.0, layout.unit.h - 2 * e),
                "costo_unitario": float(lot.get("costo_unitario") or 0),
                "kerf": pack.kerf, "refilado": pack.trim, "borde_colocacion": e,
                "separacion_refilado": "adicional" if pack.trim_kerf else "incluida",
                "modo_corte": params["modo_corte"],
            }

        for j, layout in enumerate(best.layouts):
            sheets_out.append(sheet_dict(layout, j))

        placed_per_order: dict[int, int] = defaultdict(int)
        for l in best.layouts:
            for pl in l.placements:
                placed_per_order[pieces[pl.piece].order_id] += 1
        req_per_order: dict[int, int] = defaultdict(int)
        for p in pieces:
            req_per_order[p.order_id] += 1
        for o in g["orders"]:
            req, got = req_per_order[o["id"]], placed_per_order[o["id"]]
            if got == req:
                estado, motivo = "completa", ""
            elif not g["lots"]:
                estado, motivo = "sin_material", "Sin inventario del material"
            elif got == 0:
                estado, motivo = "sin_material", "Inventario insuficiente o piezas que no caben"
            else:
                estado, motivo = "parcial", "Inventario insuficiente"
            order_status[o["id"]] = {"requeridas": req, "colocadas": got, "cubierta": got == req,
                                     "estado_cobertura": estado, "motivo": motivo}

        # Baseline independiente con las mismas piezas, hojas y reglas
        items = [(p.idx, p.w, p.h) for p in pieces]  # ya en orden de cola y de captura
        b_layouts, b_unplaced = shelf_pack(items, units, pack)
        b_errors = [e for l in b_layouts for e in check_layout(l, pack, pieces)]
        b_errors += check_solution(b_layouts, b_unplaced, len(pieces))
        if b_errors:
            raise OptimizationError("Validación del baseline fallida: " + "; ".join(b_errors[:5]))
        baseline_unplaced += [(label, i) for i in b_unplaced]
        ga_unplaced += [(label, i) for i in best.unplaced]
        for j, l in enumerate(b_layouts):
            baseline_sheets.append({**layout_areas(l), "es_retazo": l.unit.is_offcut,
                                    "codigo": l.unit.code, "piezas": len(l.placements),
                                    "retazos": len(l.offcuts)})

        group_summaries.append({
            "material": label, "piezas": len(pieces), "hojas": len(best.layouts),
            "rotacion_permitida": any(not u.directional for u in units) if units else True,
            "hojas_con_veta": n_dir, "hojas_sin_veta": len(units) - n_dir,
            "veta_mixta": 0 < n_dir < len(units),
            "politica_hoja": best.policy if best.layouts else "",
            "generaciones": result.generations, "segundos": round(result.elapsed, 2),
            "criterio_parada": result.stop_reason, "aptitud": round(best.fitness, 6),
            "terminos": {k: round(v, 6) for k, v in best.terms.items()},
            "historial": [round(h, 6) for h in result.history],
        })

    # ------------------------------------------- secuencia global de corte
    # Las hojas se ordenan por la orden más prioritaria que contienen; dentro de
    # un mismo material se conserva el orden de apertura del decodificador.
    for s in sheets_out:
        s["prioridad_cola"] = min(queue_rank[p["orden_id"]] for p in s["piezas"])
    sheets_out.sort(key=lambda s: (s["prioridad_cola"], s["material"], s["orden_en_grupo"]))
    for n, s in enumerate(sheets_out, start=1):
        s["hoja_id"] = f"H{n:03d}"
        s["secuencia"] = n

    # ------------------------------------------------- métricas (RF-10)
    for o in orders:
        order_status.setdefault(o["id"], {"requeridas": 0, "colocadas": 0, "cubierta": False,
                                          "estado_cobertura": "sin_piezas",
                                          "motivo": "La orden no tiene piezas pendientes"})
    adh = queue_adherence(orders, sheets_out, order_status, int(params["ventana_tolerancia"]))
    area_tot = sum(s["area"] for s in sheets_out)
    used = sum(s["area_piezas"] for s in sheets_out)
    off = sum(s["area_retazos"] for s in sheets_out)
    scrap = sum(s["area_merma"] for s in sheets_out)
    covered = [oid for oid, st in order_status.items() if st["cubierta"]]
    partial = [oid for oid, st in order_status.items() if st["estado_cobertura"] == "parcial"]
    req_total = sum(st["requeridas"] for st in order_status.values())
    placed_total = sum(st["colocadas"] for st in order_status.values())
    if not sheets_out:
        estado = "sin_solucion"
        aviso = ("No se colocó ninguna pieza: no hay inventario del material requerido o las piezas no "
                 "caben en las hojas disponibles. No hay plan que confirmar ni planos que exportar.")
    elif len(covered) < len(orders):
        estado = "parcial"
        aviso = (f"Plan parcial: {len(orders) - len(covered)} orden(es) quedan pendientes por falta de "
                 f"material; se cortarán {placed_total} de {req_total} piezas.")
    else:
        estado = "completa"
        aviso = ""
    metrics = {
        "estado_solucion": estado, "aviso": aviso,
        "hojas_consumidas": sum(1 for s in sheets_out if not s["es_retazo"]),
        "retazos_consumidos": sum(1 for s in sheets_out if s["es_retazo"]),
        "total_hojas": len(sheets_out),
        # Áreas globales en mm², sin redondear
        "area_material": area_tot, "area_piezas": used, "area_retazos": off, "area_merma": scrap,
        "aprovechamiento": pct(used, area_tot),
        "merma_neta": pct(scrap, area_tot),
        "pct_retazos": pct(off, area_tot),
        "retazos_generados": sum(len(s["retazos"]) for s in sheets_out),
        "piezas_requeridas": req_total, "piezas_colocadas": placed_total,
        "piezas_pendientes": req_total - placed_total,
        "ordenes_total": len(orders),
        "ordenes_cubiertas": len(covered),
        "ordenes_parciales": len(partial),
        "ordenes_pendientes": len(orders) - len(covered),
        "cobertura_ordenes": pct(len(covered), len(orders)),
        "adherencia_cola": adh["adherencia"],
        "adherencia_estricta": adh["adherencia_estricta"],
        "adherencia_denominador": adh["denominador"],
        "adherencia_cumple_kpi": (adh["adherencia"] > KPI_ADHERENCIA) if adh["adherencia"] is not None else None,
        "ventana_tolerancia": int(params["ventana_tolerancia"]),
        "costo_merma": sum(s["area_merma"] / s["area"] * s["costo_unitario"] for s in sheets_out),
        "segundos": round(time.monotonic() - t0, 2),
    }
    by_seq = {s["secuencia"]: s["hoja_id"] for s in sheets_out}
    ordenes = []
    for o in orders:
        st = order_status[o["id"]]
        fin = adh["terminacion"].get(o["id"])
        ordenes.append({"id": o["id"], "numero": o["numero"], "posicion": queue_rank[o["id"]] + 1,
                        "prioridad": o["prioridad"],
                        "terminacion_hoja": by_seq.get(fin) if fin else None,
                        "desplazamiento": adh["desplazamiento"].get(o["id"]),
                        "desplazamiento_estricto": adh["desplazamiento_estricto"].get(o["id"]),
                        **st})
    comparativa = compare_baseline(metrics, baseline_sheets, baseline_unplaced, ga_unplaced)
    return {"metricas": metrics, "hojas": sheets_out, "ordenes": ordenes, "grupos": group_summaries,
            "baseline": comparativa}


def compare_baseline(m: dict, b_sheets: list[dict], b_unplaced, ga_unplaced=None) -> dict:
    """Comparación justa AG vs. baseline con las mismas entradas y reglas.

    reducción relativa = 100 * (merma_base - merma_AG) / merma_base   (N/A si merma_base = 0)
    diferencia en puntos porcentuales = merma_base - merma_AG

    Las dos áreas de merma salen de la MISMA clasificación de sobrantes
    (retazos.classify_offcuts), así que un mismo acomodo da la misma merma sin
    importar el método que lo produjo.

    Sólo es comparable si ambos planes colocan EXACTAMENTE las mismas piezas.
    `b_unplaced` y `ga_unplaced` son los identificadores de las piezas sin
    colocar de cada plan; si sólo se conoce el número (`b_unplaced` entero, uso
    antiguo) se compara el conteo.
    """
    if isinstance(b_unplaced, int):
        n_b, ids_b = b_unplaced, None
    else:
        ids_b = {tuple(x) if isinstance(x, list) else x for x in b_unplaced}
        n_b = len(ids_b)
    ids_a = None if ga_unplaced is None else {tuple(x) if isinstance(x, list) else x for x in ga_unplaced}
    a = sum(s["area"] for s in b_sheets)
    scrap = sum(s["area_merma"] for s in b_sheets)
    base = {
        "descripcion": BASELINE_LABEL, "tipo": "didactico",
        "total_hojas": len(b_sheets),
        "hojas_consumidas": sum(1 for s in b_sheets if not s["es_retazo"]),
        "area_material": a, "area_piezas": sum(s["area_piezas"] for s in b_sheets),
        "area_retazos": sum(s["area_retazos"] for s in b_sheets), "area_merma": scrap,
        "aprovechamiento": pct(sum(s["area_piezas"] for s in b_sheets), a),
        "merma_neta": pct(scrap, a),
        "pct_retazos": pct(sum(s["area_retazos"] for s in b_sheets), a),
        "piezas_sin_colocar": n_b,
    }
    same_count = n_b == m["piezas_pendientes"]
    same_pieces = same_count if (ids_a is None or ids_b is None) else ids_a == ids_b
    has_sheets = bool(m["total_hojas"] > 0 and len(b_sheets) > 0)
    comparable = same_pieces and has_sheets
    if not has_sheets:
        motivo = "Sin hojas en alguno de los dos planes"
    elif not same_count:
        motivo = "El baseline y el AG no colocan el mismo número de piezas"
    elif not same_pieces:
        motivo = ("El baseline y el AG colocan el mismo número de piezas, pero no las mismas piezas "
                  "(quedan sin colocar piezas distintas)")
    else:
        motivo = ""
    out = {"baseline": base, "comparable": comparable, "mismas_piezas": same_pieces,
           "criterio_retazos": "comun",
           "motivo_no_comparable": motivo,
           "diferencia_pp": None, "reduccion_relativa": None,
           "reduccion_relativa_area": None,
           # Material: la merma neta sola no basta (un plan que abre más hojas
           # puede tener poca merma y muchos retazos). Se reportan también.
           "diferencia_aprovechamiento_pp": None, "diferencia_area_material": None}
    if comparable:
        if m.get("aprovechamiento") is not None and base["aprovechamiento"] is not None:
            out["diferencia_aprovechamiento_pp"] = m["aprovechamiento"] - base["aprovechamiento"]
        if m.get("area_material") is not None:
            out["diferencia_area_material"] = a - m["area_material"]
        mb, ma = base["merma_neta"], m["merma_neta"]
        out["diferencia_pp"] = mb - ma
        out["reduccion_relativa"] = (mb - ma) / mb * 100 if mb > 0 else None
        out["reduccion_relativa_area"] = ((scrap - m["area_merma"]) / scrap * 100) if scrap > 0 else None
    return out
