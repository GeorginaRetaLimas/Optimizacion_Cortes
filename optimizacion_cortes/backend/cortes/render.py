"""RF-11 / RF-12 / RNF-02: planos de corte en PNG.

Lienzo de 3300 x 2550 px con metadatos de 300 DPI: carta horizontal a 300 DPI
(supera el mínimo de 1920 x 1080 y se imprime a tamaño completo).

El dibujo de la hoja se AJUSTA al recuadro disponible: es una escala gráfica
(se imprime la escala aproximada en el pie), no una plantilla 1:1. Para la
maqueta física existe render_template_1to1, que sí dibuja a tamaño real
cuando la hoja cabe en una carta.
"""
from __future__ import annotations

import io
import os
import zipfile

from PIL import Image, ImageDraw, ImageFont

W_PX, H_PX, DPI = 3300, 2550, 300


def _font_files():
    """DejaVu de Matplotlib si está instalado; si no, fuentes del sistema
    (Linux: DejaVu; Windows: Segoe UI o Arial)."""
    cands = []
    try:
        import matplotlib
        d = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
        cands.append((os.path.join(d, "DejaVuSans.ttf"), os.path.join(d, "DejaVuSans-Bold.ttf")))
    except ImportError:
        pass
    win = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    cands += [("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
               "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
              (os.path.join(win, "segoeui.ttf"), os.path.join(win, "segoeuib.ttf")),
              (os.path.join(win, "arial.ttf"), os.path.join(win, "arialbd.ttf"))]
    for reg, bold in cands:
        if os.path.isfile(reg):
            return reg, (bold if os.path.isfile(bold) else reg)
    return None, None


_FONT, _FONT_B = _font_files()

# Colores claros (texto negro legible) + tramas para distinguir > 12 órdenes
PALETTE = ["#8ecae6", "#ffb703", "#90be6d", "#f4a6a6", "#cdb4db", "#f9c74f",
           "#a3c4f3", "#ffcfd2", "#b9fbc0", "#fde4cf", "#98f5e1", "#e9c46a"]
PATTERNS = [None, "diag", "cross", "dots"]
SCRAP_BG, SCRAP_LINE = "#d9d9d9", "#9a9a9a"
OFFCUT_BG, OFFCUT_LINE = "#d8f3dc", "#2d6a4f"

_font_cache: dict = {}


def font(size: int, bold: bool = False):
    key = (size, bold)
    if key not in _font_cache:
        path = _FONT_B if bold else _FONT
        _font_cache[key] = (ImageFont.truetype(path, size) if path
                            else ImageFont.load_default(size=size))
    return _font_cache[key]


def order_styles(orders: list) -> dict:
    """Asigna a cada orden un color y una trama estables para toda la corrida."""
    styles = {}
    for i, oid in enumerate(orders):
        styles[oid] = (PALETTE[i % len(PALETTE)], PATTERNS[(i // len(PALETTE)) % len(PATTERNS)])
    return styles


def _hatch(img: Image.Image, box, color, kind="diag", step=18, width=2):
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    if x1 - x0 < 2 or y1 - y0 < 2:
        return
    tile = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    w, h = tile.size
    if kind in ("diag", "cross"):
        for k in range(-h, w, step):
            d.line([(k, h), (k + h, 0)], fill=color, width=width)
    if kind == "cross":
        for k in range(0, w + h, step):
            d.line([(k, h), (k - h, 0)], fill=color, width=width)
    if kind == "dots":
        for yy in range(step // 2, h, step):
            for xx in range(step // 2, w, step):
                d.ellipse([xx - 3, yy - 3, xx + 3, yy + 3], fill=color)
    img.paste(tile, (x0, y0), tile)


def _fmt(v: float) -> str:
    return f"{v:g}" if abs(v - round(v)) > 1e-9 else f"{int(round(v))}"


def _fit_label(lines: list[str], max_w: float, max_h: float, sizes=(40, 34, 30, 26, 22, 19, 16)):
    """Busca el mayor tamaño de letra con el que caben las líneas."""
    for size in sizes:
        f = font(size)
        widths = [f.getbbox(t)[2] for t in lines]
        lh = size + 6
        if max(widths) <= max_w - 10 and lh * len(lines) <= max_h - 8:
            return f, lh
    return None, 0


def _draw_label(img: Image.Image, box, lines_options: list[list[str]], sizes=(40, 34, 30, 26, 22, 19, 16)):
    """Dibuja la primera opción de etiqueta que quepa (horizontal o vertical).
    Devuelve el índice de la opción usada, o None si ninguna cupo."""
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    for k, lines in enumerate(lines_options):
        for vertical in ((False, True) if bh > bw else (False,)):
            mw, mh = (bh, bw) if vertical else (bw, bh)
            f, lh = _fit_label(lines, mw, mh, sizes)
            if f is None:
                continue
            tw = int(max(f.getbbox(t)[2] for t in lines)) + 4
            th = lh * len(lines)
            tile = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
            d = ImageDraw.Draw(tile)
            for i, t in enumerate(lines):
                lw = f.getbbox(t)[2]
                d.text(((tw - lw) / 2, i * lh), t, fill="black", font=f)
            if vertical:
                tile = tile.rotate(90, expand=True)
            img.paste(tile, (int(x0 + (bw - tile.width) / 2), int(y0 + (bh - tile.height) / 2)), tile)
            return k
    return None


def _wrap(text: str, f, max_w: float) -> list[str]:
    """Parte el texto en renglones que quepan en max_w, sin perder caracteres."""
    words = text.split(" ")
    lines, cur = [], ""
    for w in words:
        cand = w if not cur else cur + " " + w
        if f.getbbox(cand)[2] <= max_w:
            cur = cand
            continue
        if cur:
            lines.append(cur)
        # una palabra más larga que el renglón se corta por caracteres
        while f.getbbox(w)[2] > max_w and len(w) > 1:
            k = len(w)
            while k > 1 and f.getbbox(w[:k])[2] > max_w:
                k -= 1
            lines.append(w[:k])
            w = w[k:]
        cur = w
    if cur:
        lines.append(cur)
    return lines


def _ranges(nums: list[int]) -> str:
    out, a, b = [], nums[0], nums[0]
    for n in nums[1:]:
        if n == b + 1:
            b = n
            continue
        out.append(f"#{a}" if a == b else f"#{a}–#{b}")
        a = b = n
    out.append(f"#{a}" if a == b else f"#{a}–#{b}")
    return ", ".join(out)


def piece_rows(pieces: list[dict]) -> list[tuple]:
    """Filas de la tabla lateral: piezas idénticas (misma orden, tipo,
    componente, medidas y rotación) se agrupan; ningún dato se omite."""
    groups: dict[tuple, list[int]] = {}
    for n, p in enumerate(pieces, start=1):
        k = (p["orden_id"], p["orden"], p["tipo"], p["componente"] or "", p["ancho_pieza"], p["alto_pieza"],
             bool(p["rotada"]))
        groups.setdefault(k, []).append(n)
    rows = []
    for k, nums in groups.items():
        _, orden, tipo, comp, a, h, rot = k
        qty = f" (×{len(nums)})" if len(nums) > 1 else ""
        txt = (f"{_ranges(nums)}{qty} · {orden} · {tipo}{' · ' + comp if comp else ''} · "
               f"{_fmt(a)}×{_fmt(h)} mm{' ⟳90°' if rot else ''}")
        rows.append((k[0], txt))
    return rows


def print_scale(px_per_mm: float) -> float:
    """Denominador n de la escala 1:n del dibujo al imprimir el PNG a 300 DPI."""
    return (DPI / 25.4) / px_per_mm


def render_sheet(run_label: str, sheet: dict, total: int, styles: dict) -> bytes:
    img = Image.new("RGB", (W_PX, H_PX), "white")
    d = ImageDraw.Draw(img)
    M = 70
    FOOT = 300  # alto del pie

    # ------------------------------------------------------------ encabezado
    d.rectangle([0, 0, W_PX, 300], fill="#1d3557")
    d.text((M, 28), "SprintWindow · Plano de corte", fill="white", font=font(56, True))
    tag = "  (RETAZO)" if sheet["es_retazo"] else ""
    d.text((M, 108), f"Corrida {run_label}   ·   Hoja {sheet['hoja_id']} ({sheet['secuencia']} de {total})"
                     f"   ·   Lote {sheet['codigo']}{tag}", fill="white", font=font(42, True))
    d.text((M, 172), f"{_fmt(sheet['ancho'])} × {_fmt(sheet['alto'])} mm   ·   Color: {sheet['color']}"
                     f"   ·   Textura: {sheet['textura']}   ·   Espesor: {_fmt(sheet['espesor'])} mm",
           fill="white", font=font(38))
    mode = "Guillotina" if sheet["modo_corte"] == "guillotina" else "Anidamiento libre (CNC)"
    sep = sheet.get("separacion_refilado", "incluida")
    d.text((M, 228), f"Corte: {mode}   ·   Kerf: {_fmt(sheet['kerf'])} mm   ·   "
                     f"Refilado: {_fmt(sheet['refilado'])} mm por lado"
                     f"{' + kerf' if sep == 'adicional' else ''}", fill="#cfe0f5", font=font(34))
    # Indicador de veta
    vx = W_PX - 820
    if sheet["veta_direccional"]:
        d.rounded_rectangle([vx, 60, W_PX - M, 240], 18, fill="#e63946")
        d.text((vx + 30, 75), "VETA DIRECCIONAL", fill="white", font=font(38, True))
        ay = 185
        d.line([(vx + 40, ay), (W_PX - M - 80, ay)], fill="white", width=12)
        d.polygon([(W_PX - M - 40, ay), (W_PX - M - 95, ay - 32), (W_PX - M - 95, ay + 32)], fill="white")
    else:
        d.rounded_rectangle([vx, 60, W_PX - M, 240], 18, fill="#457b9d")
        d.text((vx + 30, 85), "SIN VETA", fill="white", font=font(40, True))
        d.text((vx + 30, 150), "Rotación 90° permitida", fill="white", font=font(34))

    # ---------------------------------------------------------- zona de dibujo
    table_w = 860
    area = (M + 60, 380, W_PX - table_w - M - 40, H_PX - FOOT - 90)
    aw, ah = area[2] - area[0], area[3] - area[1]
    s = min(aw / sheet["ancho"], ah / sheet["alto"])
    sw, sh = sheet["ancho"] * s, sheet["alto"] * s
    ox, oy = area[0] + (aw - sw) / 2, area[1] + (ah - sh) / 2

    def box(x, y, w, h):  # mm -> px (origen abajo-izquierda)
        return (ox + x * s, oy + sh - (y + h) * s, ox + (x + w) * s, oy + sh - y * s)

    sheet_box = (ox, oy, ox + sw, oy + sh)
    d.rectangle(sheet_box, fill=SCRAP_BG)
    _hatch(img, sheet_box, SCRAP_LINE, "diag", step=22, width=2)
    # Línea de refilado
    t = sheet["refilado"]
    tb = box(t, t, sheet["ancho"] - 2 * t, sheet["alto"] - 2 * t)
    for i in range(int(tb[0]), int(tb[2]), 24):
        d.line([(i, tb[1]), (min(i + 12, tb[2]), tb[1])], fill="#555", width=2)
        d.line([(i, tb[3]), (min(i + 12, tb[2]), tb[3])], fill="#555", width=2)
    for i in range(int(tb[1]), int(tb[3]), 24):
        d.line([(tb[0], i), (tb[0], min(i + 12, tb[3]))], fill="#555", width=2)
        d.line([(tb[2], i), (tb[2], min(i + 12, tb[3]))], fill="#555", width=2)

    # Retazos recuperables
    for r in sheet["retazos"]:
        b = box(r["x"], r["y"], r["ancho"], r["alto"])
        d.rectangle(b, fill=OFFCUT_BG)
        _hatch(img, b, "#52b788", "diag", step=26, width=3)
        d.rectangle(b, outline=OFFCUT_LINE, width=4)
        _draw_label(img, b, [["RETAZO RECUPERABLE", f"{_fmt(r['ancho'])} × {_fmt(r['alto'])} mm"],
                             ["RETAZO", f"{_fmt(r['ancho'])}×{_fmt(r['alto'])}"], ["R"]])

    # Piezas. RF-12 exige en la etiqueta: ID de orden, tipo de persiana,
    # medidas exactas y marca de rotación. Las cuatro primeras opciones los
    # contienen todos; solo si la pieza es demasiado pequeña para el texto
    # legible se usa "#n" y se avisa en el plano (detalle completo en la tabla).
    abbreviated = []
    for n, p in enumerate(sheet["piezas"], start=1):
        b = box(p["x"], p["y"], p["ancho"], p["alto"])
        color, pattern = styles.get(p["orden_id"], (PALETTE[0], None))
        d.rectangle(b, fill=color)
        if pattern:
            _hatch(img, b, "#00000040", pattern, step=20, width=2)
        d.rectangle(b, outline="black", width=3)
        dims = f"{_fmt(p['ancho_pieza'])} × {_fmt(p['alto_pieza'])}"
        rot = " ⟳90°" if p["rotada"] else ""
        used = _draw_label(img, b, [
            [f"#{n}  {p['orden']}", f"{p['tipo']} · {p['componente']}" if p["componente"] else p["tipo"],
             dims + rot],
            [f"#{n}  {p['orden']}", p["tipo"], dims + rot],
            [f"#{n} {p['orden']} · {p['tipo']}", dims + rot],
            [f"{p['orden']} · {p['tipo']} · {dims}{rot}"],
        ])
        if used is None:
            abbreviated.append(n)
            _draw_label(img, b, [[f"#{n}" + ("⟳" if p["rotada"] else "")], [f"{n}"]],
                        sizes=(30, 24, 19, 16, 13, 11))

    # Cotas generales
    d.text((ox + sw / 2 - 120, oy - 62), f"{_fmt(sheet['ancho'])} mm", fill="black", font=font(40, True))
    tl = Image.new("RGBA", (420, 60), (0, 0, 0, 0))
    ImageDraw.Draw(tl).text((0, 0), f"{_fmt(sheet['alto'])} mm", fill="black", font=font(40, True))
    tl = tl.rotate(90, expand=True)
    img.paste(tl, (int(ox - 75), int(oy + sh / 2 - 200)), tl)
    d.rectangle(sheet_box, outline="black", width=5)
    if abbreviated:
        d.text((area[0], H_PX - FOOT - 70),
               f"Etiqueta abreviada por tamaño en {_ranges(abbreviated)}: datos completos en la tabla de la derecha.",
               fill="#b42318", font=font(32, True))

    # ------------------------------------------------------ tabla de piezas
    tx0 = W_PX - table_w - M
    d.text((tx0, 330), "Piezas en la hoja", fill="black", font=font(40, True))
    rows = piece_rows(sheet["piezas"])
    top, bottom = 390, H_PX - FOOT - 20
    layout = None
    for cols in (1, 2, 3):
        cw = table_w // cols
        for fs in (28, 25, 22, 20, 18, 16, 14):
            f = font(fs)
            lh = fs + 6
            wrapped = [(oid, _wrap(txt, f, cw - lh - 14)) for oid, txt in rows]
            need = sum(len(w) * lh + 8 for _, w in wrapped)
            if need <= (bottom - top) * cols:
                layout = (cols, cw, f, fs, lh, wrapped)
                break
        if layout:
            break
    if layout is None:  # caso extremo: se usa el tamaño mínimo y se avisa si algo no cupo
        cols, cw = 3, table_w // 3
        f, fs = font(14), 14
        lh = fs + 6
        layout = (cols, cw, f, fs, lh, [(oid, _wrap(txt, f, cw - lh - 14)) for oid, txt in rows])
    cols, cw, f, fs, lh, wrapped = layout
    c, y = 0, top
    omitted = 0
    for oid, lines in wrapped:
        hrow = len(lines) * lh + 8
        if y + hrow > bottom:
            c, y = c + 1, top
        if c >= cols:
            omitted += 1
            continue
        x = tx0 + c * cw
        color, _ = styles.get(oid, (PALETTE[0], None))
        d.rectangle([x, y + 4, x + lh - 8, y + lh - 4], fill=color, outline="black")
        for i, line in enumerate(lines):
            d.text((x + lh, y + i * lh), line, fill="black", font=f)
        y += hrow
    if omitted:
        d.text((tx0, bottom - 4), f"{omitted} fila(s) más: ver reporte.csv de la corrida",
               fill="#b42318", font=font(24, True))

    # ------------------------------------------------------------------ pie
    y0 = H_PX - FOOT
    d.rectangle([0, y0, W_PX, H_PX], fill="#f1f3f5")
    d.line([(0, y0), (W_PX, y0)], fill="#adb5bd", width=3)
    stats = (f"Aprovechamiento: {sheet['aprovechamiento']:.4f} %     Merma: {sheet['merma']:.4f} %     "
             f"Retazos recuperables: {sheet['pct_retazos']:.4f} %     Total de piezas: {len(sheet['piezas'])}")
    d.text((M, y0 + 18), stats, fill="black", font=font(48, True))
    cm2 = lambda v: f"{v / 100:.4f}"  # noqa: E731  (1 cm² = 100 mm²)
    areas = (f"Áreas (cm²): hoja {cm2(sheet['area'])} = piezas {cm2(sheet['area_piezas'])} + retazos "
             f"{cm2(sheet['area_retazos'])} + merma {cm2(sheet['area_merma'])}     ·     Escala del dibujo ≈ 1:"
             f"{print_scale(s):.1f} al imprimir en carta al 100 % (no es plantilla 1:1)")
    d.text((M, y0 + 92), areas, fill="black", font=font(32))
    ly = y0 + 170
    d.rectangle([M, ly, M + 60, ly + 50], fill=SCRAP_BG)
    _hatch(img, (M, ly, M + 60, ly + 50), SCRAP_LINE, "diag", 14, 2)
    d.rectangle([M, ly, M + 60, ly + 50], outline="black", width=2)
    d.text((M + 80, ly + 6), "Merma", fill="black", font=font(34))
    lx = M + 260
    d.rectangle([lx, ly, lx + 60, ly + 50], fill=OFFCUT_BG)
    _hatch(img, (lx, ly, lx + 60, ly + 50), "#52b788", "diag", 14, 3)
    d.rectangle([lx, ly, lx + 60, ly + 50], outline=OFFCUT_LINE, width=3)
    d.text((lx + 80, ly + 6), "Retazo recuperable (reingresa al inventario)", fill="black", font=font(34))
    d.text((lx + 900, ly + 6), "⟳90° = pieza girada respecto a su sentido de veta   ·   "
                               "- - - refilado   ·   cotas en mm", fill="black", font=font(34))

    buf = io.BytesIO()
    img.save(buf, "PNG", dpi=(DPI, DPI), optimize=True)
    return buf.getvalue()


class TemplateError(ValueError):
    pass


PX_MM = DPI / 25.4  # píxeles por milímetro a 300 DPI
MARGIN_MM = 6.0     # margen que casi todas las impresoras pueden imprimir


def template_fits(w_mm: float, h_mm: float):
    """Devuelve 'horizontal' o 'vertical' si la hoja cabe 1:1 en carta, o None."""
    for name, (cw, ch) in (("horizontal", (279.4, 215.9)), ("vertical", (215.9, 279.4))):
        if w_mm <= cw - 2 * MARGIN_MM and h_mm <= ch - 2 * MARGIN_MM - 23:
            return name
    return None


def render_template_1to1(run_label: str, sheet: dict, styles: dict) -> bytes:
    """Plantilla a ESCALA REAL 1:1 (1 mm del plano = 1 mm en papel) para la
    maqueta. Solo para hojas que caben en carta; incluye barra de control de
    100 mm para verificar que la impresora no escaló la imagen."""
    orient = template_fits(sheet["ancho"], sheet["alto"])
    if orient is None:
        raise TemplateError(f"La hoja {sheet['hoja_id']} ({_fmt(sheet['ancho'])} × {_fmt(sheet['alto'])} mm) no "
                            "cabe a escala 1:1 en una hoja carta; use el plano normal (escala gráfica).")
    W, H = (W_PX, H_PX) if orient == "horizontal" else (H_PX, W_PX)
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    mpx = lambda v: v * PX_MM  # noqa: E731
    m = mpx(MARGIN_MM)
    head_h = mpx(11)
    d.text((m, m), f"PLANTILLA 1:1 · {run_label} · {sheet['hoja_id']} · {sheet['codigo']} · "
                   f"{_fmt(sheet['ancho'])}×{_fmt(sheet['alto'])} mm · kerf {_fmt(sheet['kerf'])} · refilado "
                   f"{_fmt(sheet['refilado'])}", fill="black", font=font(34, True))
    d.text((m, m + 46), "Imprimir al 100 % (sin 'ajustar a página'). Verifique con regla la barra de 100 mm.",
           fill="#b42318", font=font(28))
    ox, oy = m, m + head_h
    sh = mpx(sheet["alto"])

    def box(x, y, w, h):
        return (ox + mpx(x), oy + sh - mpx(y + h), ox + mpx(x + w), oy + sh - mpx(y))

    d.rectangle(box(0, 0, sheet["ancho"], sheet["alto"]), outline="black", width=3)
    t = sheet["refilado"]
    tb = box(t, t, sheet["ancho"] - 2 * t, sheet["alto"] - 2 * t)
    for i in range(int(tb[0]), int(tb[2]), 20):
        d.line([(i, tb[1]), (min(i + 10, tb[2]), tb[1])], fill="#777", width=1)
        d.line([(i, tb[3]), (min(i + 10, tb[2]), tb[3])], fill="#777", width=1)
    for i in range(int(tb[1]), int(tb[3]), 20):
        d.line([(tb[0], i), (tb[0], min(i + 10, tb[3]))], fill="#777", width=1)
        d.line([(tb[2], i), (tb[2], min(i + 10, tb[3]))], fill="#777", width=1)
    for r in sheet["retazos"]:
        b = box(r["x"], r["y"], r["ancho"], r["alto"])
        _hatch(img, b, "#52b788", "diag", step=40, width=2)
        d.rectangle(b, outline=OFFCUT_LINE, width=2)
        _draw_label(img, b, [[f"RETAZO {_fmt(r['ancho'])}×{_fmt(r['alto'])}"], ["R"]], sizes=(28, 22, 18))
    for n, p in enumerate(sheet["piezas"], start=1):
        b = box(p["x"], p["y"], p["ancho"], p["alto"])
        color, _ = styles.get(p["orden_id"], (PALETTE[0], None))
        d.rectangle(b, fill=color, outline="black", width=2)
        rot = " ⟳90°" if p["rotada"] else ""
        _draw_label(img, b, [[f"#{n} {p['orden']}", p["tipo"], f"{_fmt(p['ancho_pieza'])}×{_fmt(p['alto_pieza'])}{rot}"],
                             [f"#{n} {p['orden']}", f"{_fmt(p['ancho_pieza'])}×{_fmt(p['alto_pieza'])}{rot}"],
                             [f"#{n}"]], sizes=(30, 26, 22, 18))
    if sheet["veta_direccional"]:
        d.text((ox + mpx(sheet["ancho"]) - 600, oy - 40), "VETA →→→ (paralela al ancho)", fill="#e63946",
               font=font(30, True))
    # Barra de control de 100 mm
    by = H - m - mpx(7)
    d.line([(m, by), (m + mpx(100), by)], fill="black", width=4)
    for k in range(11):
        x = m + mpx(10 * k)
        d.line([(x, by - (24 if k % 5 == 0 else 12)), (x, by)], fill="black", width=3)
    d.text((m + mpx(100) + 30, by - 34), "100 mm (control de escala)", fill="black", font=font(30))
    buf = io.BytesIO()
    img.save(buf, "PNG", dpi=(DPI, DPI), optimize=True)
    return buf.getvalue()


def render_zip(run_label: str, sheets: list[dict], styles: dict) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for s in sheets:
            png = render_sheet(run_label, s, len(sheets), styles)
            z.writestr(f"{run_label}_{s['hoja_id']}_{s['codigo']}.png", png)
    return buf.getvalue()
