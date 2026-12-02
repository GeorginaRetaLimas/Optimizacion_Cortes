import { useCallback, useEffect, useState } from "react";
import { api, errorList } from "./api.js";
import { OrderForm, Queue } from "./Ordenes.jsx";
import { Errors, Importer, Modal, Sparkline, fitsLetter, fmt, pct, raw } from "./ui.jsx";

const QUICK_SECONDS = 5; // simulación rápida tras reordenar la cola (RF-05)

/** Demostración: carga la muestra del cuaderno SIN optimizar. "Optimizar" se
 *  pulsa después, a mano, durante la exposición. */
function MuestraCuaderno({ estado, busy, onLoaded }) {
  const [loading, setLoading] = useState(false);
  const [msg, setMsg] = useState(null);
  const [errs, setErrs] = useState(null);
  const demo = !!(estado && estado.demo_cuaderno);
  const cargar = async () => {
    setLoading(true); setMsg(null); setErrs(null);
    try {
      const r = await api.cargarMuestra();
      setMsg(r.mensaje || "Muestra cargada. Pulsa Optimizar");
      onLoaded && onLoaded();
    } catch (e) { setErrs(errorList(e)); } finally { setLoading(false); }
  };
  return (
    <div className="card demo-card">
      <div className="row">
        <h2 style={{ margin: 0 }}>Demostración</h2>
        <span className={`badge ${demo ? "ok" : "off"}`}>{demo ? `Base de demostración: ${estado.base}` : `Base: ${estado ? estado.base : "…"}`}</span>
        <span className="spacer" />
        <button className="btn primary big" disabled={!demo || loading || busy} onClick={cargar}>
          {loading ? <span className="loader" /> : null}Cargar muestra del cuaderno</button>
      </div>
      <p className="muted" style={{ marginBottom: 0 }}>
        Carga sólo el inventario (hoja MUESTRA-CUADERNO de 240 × 160 mm), los pedidos MUESTRA-01 y MUESTRA-02 y los parámetros
        de la muestra. <strong>No optimiza, no confirma y no descuenta inventario.</strong> Después pulse “Optimizar”.
        {!demo && <> Disponible sólo en la base de demostración separada: detenga el servidor e inícielo con <code>python app.py --demo</code>.</>}
      </p>
      {msg && <div className="alert ok"><strong>{msg}</strong></div>}
      <Errors list={errs} />
    </div>);
}

function Delta({ now, before, better = "up", unit = " pts" }) {
  if (before === undefined || before === null || now === undefined || now === null) return null;
  const d = now - before;
  if (Math.abs(d) < 0.05) return <div className="d">sin cambio</div>;
  const good = better === "up" ? d > 0 : d < 0;
  return <div className={`d ${good ? "up" : "down"}`}>{d > 0 ? "+" : ""}{fmt(d, 1)}{unit} vs. antes</div>;
}

const pct4 = (v) => (v === null || v === undefined ? "N/A"
  : `${Number(v).toLocaleString("es-MX", { minimumFractionDigits: 4, maximumFractionDigits: 4 })} %`);

const cm2 = (v) => (v === null || v === undefined ? "N/A"
  : (v / 100).toLocaleString("es-MX", { minimumFractionDigits: 4, maximumFractionDigits: 4 }));

/** Paso 4: cuentas verificables por hoja y globales (mm², sin redondear). */
function Cuentas({ run }) {
  const [open, setOpen] = useState(false);
  const hs = run.hojas;
  if (!hs.length) return null;
  const tot = (k) => hs.reduce((a, s) => a + s[k], 0);
  const T = { area: tot("area"), area_piezas: tot("area_piezas"), area_retazos: tot("area_retazos"), area_merma: tot("area_merma") };
  const check = (x) => x.area - x.area_piezas - x.area_retazos - x.area_merma;
  return (
    <div className="card">
      <div className="row">
        <h2 style={{ margin: 0 }}>Cuentas verificables</h2>
        <span className="spacer" />
        <a className="btn sm" href={`/api/corridas/${run.id}/reporte.csv`}>Descargar reporte (.csv)</a>
        <button className="btn sm" onClick={() => setOpen(!open)}>{open ? "Ocultar valores exactos" : "Ver valores exactos"}</button>
      </div>
      <p className="muted">
        A<sub>material</sub> = área bruta (ancho × alto completos) de las hojas y retazos usados.
        Se cumple A<sub>material</sub> = A<sub>piezas</sub> + A<sub>retazos</sub> + A<sub>merma</sub>;
        aprovechamiento = 100·A<sub>piezas</sub>/A<sub>material</sub>, retazos = 100·A<sub>retazos</sub>/A<sub>material</sub>,
        merma = 100·A<sub>merma</sub>/A<sub>material</sub>. La merma incluye refilado, kerf y sobrantes menores que el mínimo de retazo;
        el retazo recuperable NO es merma. Área de colocación = zona interior donde pueden ir piezas (descuenta refilado
        {run.hojas[0].separacion_refilado === "adicional" ? " y kerf" : ""} en cada lado).
      </p>
      <div className="table-wrap">
        <table>
          <thead><tr><th>Hoja</th><th>Lote</th><th className="num">Medidas (mm)</th><th className="num">A material</th>
            <th className="num">A colocación</th><th className="num">A piezas</th><th className="num">A retazos</th>
            <th className="num">A merma</th><th className="num">Aprov.</th><th className="num">Retazos</th><th className="num">Merma</th>
            <th className="num">Piezas</th><th className="num">Comprobación</th></tr></thead>
          <tbody>
            {hs.map((s) => (
              <tr key={s.hoja_id}>
                <td><strong>{s.hoja_id}</strong></td><td>{s.codigo}</td>
                <td className="num">{fmt(s.ancho, 1)} × {fmt(s.alto, 1)}</td>
                <td className="num">{open ? raw(s.area) : cm2(s.area)}</td>
                <td className="num">{s.area_colocacion === undefined ? "—" : open ? raw(s.area_colocacion) : cm2(s.area_colocacion)}</td>
                <td className="num">{open ? raw(s.area_piezas) : cm2(s.area_piezas)}</td>
                <td className="num">{open ? raw(s.area_retazos) : cm2(s.area_retazos)}</td>
                <td className="num">{open ? raw(s.area_merma) : cm2(s.area_merma)}</td>
                <td className="num">{open ? raw(s.aprovechamiento) : pct4(s.aprovechamiento)}</td>
                <td className="num">{open ? raw(s.pct_retazos) : pct4(s.pct_retazos)}</td>
                <td className="num">{open ? raw(s.merma) : pct4(s.merma)}</td>
                <td className="num">{s.piezas.length}</td>
                <td className="num">{Math.abs(check(s)) < 1e-6 ? "✔ cuadra" : `✘ ${raw(check(s))}`}</td>
              </tr>))}
            <tr style={{ fontWeight: 700 }}>
              <td>Total</td><td /><td />
              <td className="num">{open ? raw(T.area) : cm2(T.area)}</td><td />
              <td className="num">{open ? raw(T.area_piezas) : cm2(T.area_piezas)}</td>
              <td className="num">{open ? raw(T.area_retazos) : cm2(T.area_retazos)}</td>
              <td className="num">{open ? raw(T.area_merma) : cm2(T.area_merma)}</td>
              <td className="num">{open ? raw(run.metricas.aprovechamiento) : pct4(run.metricas.aprovechamiento)}</td>
              <td className="num">{open ? raw(run.metricas.pct_retazos) : pct4(run.metricas.pct_retazos)}</td>
              <td className="num">{open ? raw(run.metricas.merma_neta) : pct4(run.metricas.merma_neta)}</td>
              <td className="num">{hs.reduce((a, s) => a + s.piezas.length, 0)}</td>
              <td className="num">{Math.abs(check(T)) < 1e-6 ? "✔ cuadra" : `✘ ${raw(check(T))}`}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p className="muted" style={{ marginBottom: 0 }}>Áreas en {open ? "mm² sin redondear" : "cm² con 4 decimales (1 cm² = 100 mm²)"}.</p>
    </div>);
}

/** Comparación justa AG vs. baseline con las mismas entradas y reglas. */
function Comparativa({ run }) {
  const c = run.baseline;
  if (!c) return null;
  const b = c.baseline, m = run.metricas;
  return (
    <div className="card">
      <h2>Comparación con un acomodo de referencia (baseline)</h2>
      <div className="alert warn">{b.descripcion} El KPI de la ERS (12–18 %) se mide contra el promedio histórico real de SprintWindow durante el piloto; esta comparación no lo sustituye.</div>
      <div className="table-wrap">
        <table>
          <thead><tr><th /><th className="num">Hojas</th><th className="num">A material (cm²)</th><th className="num">Aprovechamiento</th>
            <th className="num">Retazos</th><th className="num">Merma</th><th className="num">Piezas sin colocar</th></tr></thead>
          <tbody>
            <tr><td>Baseline por franjas</td><td className="num">{b.total_hojas}</td><td className="num">{cm2(b.area_material)}</td>
              <td className="num">{pct4(b.aprovechamiento)}</td><td className="num">{pct4(b.pct_retazos)}</td>
              <td className="num">{pct4(b.merma_neta)}</td><td className="num">{b.piezas_sin_colocar}</td></tr>
            <tr><td>Algoritmo genético (AG)</td><td className="num">{m.total_hojas}</td><td className="num">{cm2(m.area_material)}</td>
              <td className="num">{pct4(m.aprovechamiento)}</td><td className="num">{pct4(m.pct_retazos)}</td>
              <td className="num">{pct4(m.merma_neta)}</td><td className="num">{m.piezas_pendientes}</td></tr>
          </tbody>
        </table>
      </div>
      {c.comparable ? (
        <p>Diferencia de merma: <strong>{fmt(c.diferencia_pp, 2)} puntos porcentuales</strong> (merma<sub>base</sub> − merma<sub>AG</sub>).
          Reducción relativa = 100·(merma<sub>base</sub> − merma<sub>AG</sub>)/merma<sub>base</sub> = <strong>{pct(c.reduccion_relativa, 2)}</strong>
          {c.reduccion_relativa === null && " (la merma del baseline es cero: no se puede dividir)"}.
          Sobre área absoluta de merma: {pct(c.reduccion_relativa_area, 2)}.
          {c.diferencia_aprovechamiento_pp !== undefined && c.diferencia_aprovechamiento_pp !== null && <> Aprovechamiento: AG − baseline
          = <strong>{fmt(c.diferencia_aprovechamiento_pp, 2)} pp</strong>; material que el AG deja de usar: {cm2(c.diferencia_area_material)} cm².
          Compare merma, retazos y material juntos: abrir más hojas puede bajar la merma pero dejar más retazos.</>}</p>
      ) : <p className="muted">No comparable: {c.motivo_no_comparable}.</p>}
      <p className="muted" style={{ marginBottom: 0 }}>
        Los dos planes se acomodan con métodos independientes, pero sus sobrantes se clasifican con el <strong>mismo criterio</strong>
        (mismo kerf, refilado, retazo mínimo y corte de borde a borde): un mismo acomodo da las mismas áreas con cualquiera de los dos.
        La diferencia sólo se calcula si ambos colocan exactamente las mismas piezas. Pueden empatar; el genético no siempre gana.
      </p>
    </div>);
}

/** RF-10: métricas, planos y confirmación de una corrida. */
export function RunView({ run, previous, onConfirmed }) {
  const [view, setView] = useState(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState(null);
  const [errs, setErrs] = useState(null);
  const m = run.metricas, p = previous || {};
  const empty = !run.hojas.length;
  const estado = m.estado_solucion || (empty ? "sin_solucion" : m.ordenes_pendientes ? "parcial" : "completa");
  const confirm = async () => {
    if (!window.confirm(`¿Confirmar la orden de corte ${run.etiqueta}? Se descontarán ${m.total_hojas} hoja(s) del inventario y se darán de alta ${m.retazos_generados} retazo(s).`)) return;
    setBusy(true); setErrs(null);
    try {
      const r = await api.confirmar(run.id);
      setMsg(`Corte confirmado: ${r.hojas_descontadas} hoja(s) descontadas y ${r.retazos_dados_de_alta} retazo(s) dados de alta en inventario.`);
      onConfirmed && onConfirmed(r.corrida);
    } catch (e) { setErrs(errorList(e)); } finally { setBusy(false); }
  };
  const pend = run.ordenes.filter((o) => !o.cubierta);
  const denom = m.adherencia_denominador;
  return (
    <>
      <div className="card">
        <div className="row">
          <h2 style={{ margin: 0 }}>Corrida {run.etiqueta}</h2>
          <span className={`badge ${run.estado === "simulada" ? "warn" : run.estado === "confirmada" ? "ok" : "off"}`}>
            {run.estado === "simulada" ? "Simulación (sin confirmar)" : run.estado}</span>
          <span className="muted">{run.creado} UTC · {fmt(m.segundos, 1)} s de cómputo</span>
          <span className="spacer" />
          {!empty && <a className="btn primary big" href={`/api/corridas/${run.id}/planos.zip`}>
            <span className="step">3</span> Descargar planos (.zip)</a>}
          {run.estado === "simulada" && !empty && (
            <button className="btn ok big" disabled={busy} onClick={confirm}>Confirmar orden de corte</button>)}
        </div>
        {estado === "sin_solucion" && <div className="alert err"><strong>Sin solución material.</strong> {m.aviso || "No se colocó ninguna pieza."} Los porcentajes se muestran como N/A porque no hay área de material que sirva de denominador.</div>}
        {estado === "parcial" && <div className="alert warn"><strong>Plan parcial.</strong> {m.aviso}</div>}
        {run.estado === "obsoleta" && <div className="alert warn">Los datos cambiaron después de esta corrida. Vuelva a optimizar antes de confirmar.</div>}
        {msg && <div className="alert ok">{msg}</div>}
        <Errors list={errs} />
        <h3>Métricas proyectadas</h3>
        <div className="metrics">
          <div className="metric"><div className="v">{m.hojas_consumidas}</div><div className="l">Hojas nuevas consumidas</div>
            <Delta now={m.hojas_consumidas} before={p.hojas_consumidas} better="down" unit="" /></div>
          <div className="metric"><div className="v">{m.retazos_consumidos}</div><div className="l">Retazos reutilizados</div></div>
          <div className="metric"><div className="v">{pct4(m.aprovechamiento)}</div><div className="l">Aprovechamiento global</div>
            <Delta now={m.aprovechamiento} before={p.aprovechamiento} /></div>
          <div className="metric"><div className="v">{pct4(m.merma_neta)}</div><div className="l">Merma neta</div>
            <Delta now={m.merma_neta} before={p.merma_neta} better="down" /></div>
          <div className="metric"><div className="v">{pct4(m.pct_retazos)}</div><div className="l">Área en retazos recuperables ({m.retazos_generados})</div></div>
          <div className="metric"><div className="v">{m.ordenes_cubiertas} / {m.ordenes_total}</div><div className="l">Órdenes cubiertas (cobertura {pct(m.cobertura_ordenes, 0)})</div></div>
          {m.piezas_requeridas !== undefined && <div className="metric"><div className="v">{m.piezas_colocadas} / {m.piezas_requeridas}</div><div className="l">Piezas colocadas</div></div>}
          <div className="metric"><div className="v" style={{ color: m.ordenes_pendientes ? "var(--err)" : undefined }}>{m.ordenes_pendientes}</div>
            <div className="l">Pendientes por falta de stock{m.ordenes_parciales ? ` (${m.ordenes_parciales} parcial)` : ""}</div></div>
          <div className="metric"><div className="v">{pct(m.adherencia_cola)}</div>
            <div className="l">Adherencia a la cola{denom !== undefined ? ` (sobre ${denom} orden(es) completadas, ventana ${m.ventana_tolerancia})` : ""}
              {m.adherencia_cumple_kpi === true && <> · <span className="badge ok">&gt; 95 %</span></>}
              {m.adherencia_cumple_kpi === false && <> · <span className="badge warn">≤ 95 %</span></>}</div>
            <Delta now={m.adherencia_cola} before={p.adherencia_cola} /></div>
          {m.adherencia_estricta !== undefined && <div className="metric"><div className="v">{pct(m.adherencia_estricta)}</div><div className="l">Adherencia estricta (ventana 0)</div></div>}
          {m.costo_merma > 0 && <div className="metric"><div className="v">${fmt(m.costo_merma, 0)}</div><div className="l">Costo estimado de merma</div></div>}
        </div>
        <p className="muted" style={{ marginBottom: 0 }}>
          Adherencia: se recalcula sobre la secuencia final de hojas (H001, H002…). Una orden termina en la última hoja que contiene una de sus piezas;
          cuenta como “a tiempo” si no la rebasan más órdenes posteriores que la ventana de tolerancia. Las órdenes parciales o sin material no entran al denominador:
          se reportan en cobertura. El KPI 3 exige más de 95 %.
        </p>
        {pend.length > 0 && (
          <div className="alert warn">Órdenes sin cubrir: {pend.map((o) => `${o.numero} (${o.colocadas}/${o.requeridas} piezas, ${o.motivo.toLowerCase()})`).join("; ")}.</div>)}
      </div>

      {!empty && <div className="card">
        <h2>Planos de corte ({run.hojas.length} hojas, en secuencia de corte)</h2>
        <div className="sheets">
          {run.hojas.map((s) => (
            <div className="sheet" key={s.hoja_id}>
              <img loading="lazy" alt={`Plano ${s.hoja_id}`} src={`/api/corridas/${run.id}/hojas/${s.hoja_id}.png?miniatura=1`}
                onClick={() => setView(s)} />
              <div className="info">
                <strong>{s.hoja_id}</strong>
                <span>{s.codigo}</span>
                {s.es_retazo && <span className="badge ok">retazo</span>}
                {s.veta_direccional && <span className="badge veta">veta</span>}
                <span className="spacer" />
                <span>{pct4(s.aprovechamiento)}</span>
                <a className="btn sm" href={`/api/corridas/${run.id}/hojas/${s.hoja_id}.png?descargar=1`}>PNG</a>
                {fitsLetter(s.ancho, s.alto) && <a className="btn sm" title="Plantilla a tamaño real para la maqueta"
                  href={`/api/corridas/${run.id}/hojas/${s.hoja_id}.png?plantilla=1`}>1:1</a>}
              </div>
            </div>))}
        </div>
      </div>}

      <Cuentas run={run} />
      {!empty && <Comparativa run={run} />}

      <div className="card">
        <h2>Detalle por material y por orden</h2>
        <div className="table-wrap">
          <table>
            <thead><tr><th>Material</th><th className="num">Piezas</th><th className="num">Hojas</th><th>Rotación</th>
              <th>Apertura de hojas</th><th className="num">Generaciones</th><th>Parada</th><th>Convergencia (aptitud)</th></tr></thead>
            <tbody>{run.grupos.map((g) => (
              <tr key={g.material}>
                <td>{g.material}</td><td className="num">{g.piezas}</td><td className="num">{g.hojas}</td>
                <td>{g.veta_mixta ? <span className="badge veta">Por hoja: {g.hojas_con_veta} con veta, {g.hojas_sin_veta} sin veta</span>
                  : g.rotacion_permitida ? "Permitida" : <span className="badge veta">Bloqueada (veta)</span>}</td>
                <td>{g.politica_hoja === "menor_area" ? "Hoja más pequeña que sirve" : g.politica_hoja === "mayor_area" ? "Hoja más grande" : "—"}</td>
                <td className="num">{g.generaciones}</td><td>{g.criterio_parada} ({fmt(g.segundos, 1)} s)</td>
                <td><Sparkline values={g.historial} /></td>
              </tr>))}</tbody>
          </table>
        </div>
        <div className="table-wrap" style={{ marginTop: 12 }}>
          <table>
            <thead><tr><th className="num">Pos.</th><th>Orden</th><th>Prioridad</th><th className="num">Piezas</th>
              <th>Estado</th><th>Termina en</th><th className="num">Atraso en cola</th></tr></thead>
            <tbody>{run.ordenes.map((o) => (
              <tr key={o.id}>
                <td className="num">{o.posicion}</td><td>{o.numero}</td>
                <td>{o.prioridad === "Urgente" ? <span className="badge urg">Urgente</span> : "Normal"}</td>
                <td className="num">{o.colocadas} / {o.requeridas}</td>
                <td>{o.cubierta ? <span className="badge ok">Cubierta</span> : <span className="badge warn">{o.motivo}</span>}</td>
                <td>{o.terminacion_hoja || "—"}</td>
                <td className="num">{o.desplazamiento === null || o.desplazamiento === undefined ? (o.cubierta ? "—" : "N/A (no completada)")
                  : o.desplazamiento ? `${o.desplazamiento} pos.` : "0"}</td>
              </tr>))}</tbody>
          </table>
        </div>
      </div>

      {view && (
        <Modal title={`Plano ${view.hoja_id} · ${view.codigo}`} onClose={() => setView(null)} wide>
          <img alt={`Plano ${view.hoja_id}`} src={`/api/corridas/${run.id}/hojas/${view.hoja_id}.png`} style={{ width: "100%" }} />
          <div className="row" style={{ marginTop: 10 }}>
            <span className="spacer" />
            <a className="btn primary" href={`/api/corridas/${run.id}/hojas/${view.hoja_id}.png?descargar=1`}>Descargar PNG</a>
          </div>
        </Modal>)}
    </>
  );
}

export default function Planeacion({ onStockChanged }) {
  const [orders, setOrders] = useState([]);
  const [tipos, setTipos] = useState([]);
  const [lotes, setLotes] = useState([]);
  const [run, setRun] = useState(null);
  const [prev, setPrev] = useState(null);
  const [form, setForm] = useState(null); // null | "new" | orden
  const [busy, setBusy] = useState(false);
  const [errs, setErrs] = useState(null);
  const [auto, setAuto] = useState(true);
  const [estado, setEstado] = useState(null);

  const load = useCallback(async () => {
    const [o, t, l, runs, e] = await Promise.all([api.ordenes(), api.tipos(), api.lotes(), api.corridas(),
      api.estado()]);
    setOrders(o); setTipos(t); setLotes(l); setEstado(e);
    setRun(runs.length ? await api.corrida(runs[0].id) : null);
  }, []);
  useEffect(() => { load().catch((e) => setErrs(errorList(e))); }, [load]);

  const optimize = async (quick = false) => {
    setBusy(true); setErrs(null);
    try {
      const r = await api.optimizar(quick ? { tiempo_max: QUICK_SECONDS } : {});
      setPrev(run ? run.metricas : null);
      setRun(r);
    } catch (e) { setErrs(errorList(e)); } finally { setBusy(false); }
  };
  const reorder = async (ids) => {
    setOrders(ids.map((id) => orders.find((o) => o.id === id)));
    try {
      setOrders(await api.reordenar(ids));
      setRun((r) => (r ? { ...r, estado: "obsoleta" } : r));
      if (auto) await optimize(true);
    } catch (e) { setErrs(errorList(e)); load(); }
  };
  const remove = async (o) => {
    if (!window.confirm(`¿Eliminar la orden ${o.numero} de la cola?`)) return;
    await api.borrarOrden(o.id);
    load();
  };

  return (
    <div className="grid2">
      <div>
        <MuestraCuaderno estado={estado} busy={busy}
          onLoaded={() => { setPrev(null); setErrs(null); load(); onStockChanged && onStockChanged(); }} />
        <div className="card">
          <h2>Cola de producción <span className="badge">{orders.length}</span></h2>
          <div className="toolbar">
            <Importer kind="ordenes" label={<><span className="step">1</span> Importar órdenes</>} autoLoad
              onDone={() => { load(); }} />
            <button className="btn" onClick={() => setForm("new")}>+ Nueva orden</button>
          </div>
          <label className="row muted" style={{ marginBottom: 10 }}>
            <input type="checkbox" checked={auto} onChange={(e) => setAuto(e.target.checked)} />
            Recalcular el impacto automáticamente al reordenar ({QUICK_SECONDS} s)
          </label>
          <Queue orders={orders} busy={busy} onReorder={reorder} onEdit={setForm} onDelete={remove} />
        </div>
      </div>
      <div>
        <div className="card">
          <div className="row">
            <h2 style={{ margin: 0 }}>Optimización de corte</h2>
            <span className="spacer" />
            <button className="btn go big" disabled={busy || !orders.length} onClick={() => optimize(false)}>
              {busy ? <span className="loader" /> : <span className="step">2</span>}
              {busy ? "Optimizando…" : "Optimizar"}
            </button>
          </div>
          <p className="muted" style={{ marginBottom: 0 }}>
            Agrupa por color, textura y espesor y ejecuta el algoritmo genético con los parámetros vigentes.
            Flujo rápido: <strong>1</strong> importar órdenes → <strong>2</strong> optimizar → <strong>3</strong> descargar planos.
          </p>
          <Errors list={errs} />
          {!run && !busy && <div className="empty">Aún no hay una simulación. Pulse “Optimizar”.</div>}
        </div>
        {run && <div style={{ marginTop: 16 }}>
          <RunView key={run.id} run={run} previous={prev}
            onConfirmed={(r) => { setRun(r); setPrev(null); load(); onStockChanged && onStockChanged(); }} />
        </div>}
      </div>
      {form && (
        <OrderForm initial={form === "new" ? null : form} tipos={tipos} lotes={lotes}
          onClose={() => setForm(null)}
          onSaved={() => { setForm(null); load(); }} />)}
    </div>
  );
}
