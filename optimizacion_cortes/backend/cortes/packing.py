"""Geometría y decodificadores constructivos (sección 4.1 de la ERS).

Convenciones (ver doc/DECISIONES.md):
- Unidades en milímetros. Origen en la esquina inferior izquierda de la hoja.
- Eje X = ancho (W) de la hoja. Si la textura es direccional, la veta corre
  paralela al eje X. Una pieza sin rotar coloca su ancho (W) sobre el eje X.
- Refilado r: banda perimetral que se descarta en cada lado.
- Kerf k (RN-03): se modela "inflando" cada pieza a (w+k, h+k).
- Separación respecto al borde de refilado (RN-03), parámetro
  `separacion_refilado`:
    * "adicional" (lectura literal de la ERS, valor por defecto): entre la línea
      de refilado y cualquier pieza o retazo queda al menos k. El área donde se
      colocan piezas es [r+k, W-r-k] x [r+k, H-r-k].
    * "incluida" (interpretación anterior): el kerf del corte de refilado cae
      dentro de la banda r, por lo que se exige r >= k y las piezas pueden tocar
      la línea de refilado. Área de colocación = [r, W-r] x [r, H-r].
  En ambos casos `edge` es la distancia del borde físico de la hoja al primer
  punto donde puede empezar una pieza, y la caja inflada mide
  (W-2*edge+k) x (H-2*edge+k).
- Veta (RN-02): la restricción se evalúa POR HOJA. En una hoja con veta
  direccional ninguna pieza se gira; en una hoja lisa del mismo material sí.
"""
from __future__ import annotations

from dataclasses import dataclass, field

EPS = 1e-6


@dataclass(frozen=True)
class Piece:
    idx: int
    w: float  # ancho de la pieza (va sobre X cuando no está rotada)
    h: float  # alto de la pieza
    order_id: int
    order_rank: int  # posición de la orden en la cola (0 = primero)
    label: str = ""


@dataclass
class SheetUnit:
    uid: str  # identificador único de la unidad física (lote#n)
    lot_id: int
    code: str
    w: float
    h: float
    is_offcut: bool = False
    cost: float = 0.0
    directional: bool = False  # veta direccional de ESTA hoja (RN-02)


@dataclass
class Placement:
    piece: int
    x: float  # coordenadas reales (mm) desde la esquina inferior izquierda
    y: float
    w: float
    h: float
    rotated: bool


@dataclass
class Rect:
    x: float
    y: float
    w: float
    h: float


@dataclass
class SheetLayout:
    unit: SheetUnit
    placements: list[Placement] = field(default_factory=list)
    offcuts: list[Rect] = field(default_factory=list)

    @property
    def area(self) -> float:
        return self.unit.w * self.unit.h

    @property
    def used_area(self) -> float:
        return sum(p.w * p.h for p in self.placements)

    @property
    def offcut_area(self) -> float:
        return sum(r.w * r.h for r in self.offcuts)

    @property
    def scrap_area(self) -> float:
        return max(0.0, self.area - self.used_area - self.offcut_area)


@dataclass
class PackParams:
    kerf: float = 3.0
    trim: float = 10.0
    offcut_min_long: float = 300.0
    offcut_min_short: float = 150.0
    guillotine: bool = True
    allow_rotation: bool = True  # False desactiva toda rotación (además de la veta por hoja)
    trim_kerf: bool = True  # True = "adicional": kerf extra respecto a la línea de refilado
    # RN-06 en guillotina: False = lectura directa de los rectángulos libres
    # (rápida, la usa el AG en cada evaluación); True = clasificación común
    # retazos.classify_offcuts (la misma del baseline; se aplica al plan final).
    consolidate_offcuts: bool = False

    @property
    def edge(self) -> float:
        """Distancia del borde físico al inicio del área de colocación."""
        return self.trim + (self.kerf if self.trim_kerf else 0.0)

    def can_rotate(self, unit: "SheetUnit") -> bool:
        return self.allow_rotation and not unit.directional


# --------------------------------------------------------------------------
# Bins (en coordenadas "infladas", relativas al área útil)
# --------------------------------------------------------------------------
class _MaxRectsBin:
    """Anidamiento libre: MaxRects con regla Bottom-Left (equivale a BLF)."""

    def __init__(self, W: float, H: float):
        self.W, self.H = W, H
        self.free: list[tuple[float, float, float, float]] = [(0.0, 0.0, W, H)]
        self.used: list[tuple[float, float, float, float]] = []

    def find(self, w: float, h: float):
        best = None
        for fx, fy, fw, fh in self.free:
            if w <= fw + EPS and h <= fh + EPS:
                score = (fy + h, fx)
                if best is None or score < best[0]:
                    best = (score, fx, fy)
        return None if best is None else (best[1], best[2])

    def place(self, x: float, y: float, w: float, h: float) -> None:
        r = (x, y, w, h)
        self.used.append(r)
        new_free = []
        for f in self.free:
            if _intersects(f, r):
                new_free.extend(_split_maxrect(f, r))
            else:
                new_free.append(f)
        self.free = _prune(new_free)


class _GuillotineBin:
    """Corte guillotina: partición recursiva, rectángulos libres disjuntos."""

    def __init__(self, W: float, H: float):
        self.W, self.H = W, H
        self.free: list[tuple[float, float, float, float]] = [(0.0, 0.0, W, H)]
        self.used: list[tuple[float, float, float, float]] = []

    def find(self, w: float, h: float):
        best = None
        for i, (fx, fy, fw, fh) in enumerate(self.free):
            if w <= fw + EPS and h <= fh + EPS:
                score = (fw * fh - w * h, fy, fx)  # Best Area Fit
                if best is None or score < best[0]:
                    best = (score, i)
        if best is None:
            return None
        fx, fy, _, _ = self.free[best[1]]
        return (fx, fy, best[1])

    def place(self, x: float, y: float, w: float, h: float, i: int) -> None:
        fx, fy, fw, fh = self.free.pop(i)
        self.used.append((x, y, w, h))
        rw, th = fw - w, fh - h
        # Regla "Max Area": elige el corte que deja el sobrante más grande
        # (favorece retazos reutilizables, término w3 de la aptitud).
        horiz = [(fx + w, fy, rw, h), (fx, fy + h, fw, th)]
        vert = [(fx + w, fy, rw, fh), (fx, fy + h, w, th)]
        a_h = max(r[2] * r[3] for r in horiz)
        a_v = max(r[2] * r[3] for r in vert)
        for r in (horiz if a_h >= a_v else vert):
            if r[2] > EPS and r[3] > EPS:
                self.free.append(r)


def _intersects(a, b) -> bool:
    return (a[0] < b[0] + b[2] - EPS and b[0] < a[0] + a[2] - EPS
            and a[1] < b[1] + b[3] - EPS and b[1] < a[1] + a[3] - EPS)


def _split_maxrect(f, r):
    fx, fy, fw, fh = f
    rx, ry, rw, rh = r
    out = []
    if rx > fx + EPS:
        out.append((fx, fy, rx - fx, fh))
    if rx + rw < fx + fw - EPS:
        out.append((rx + rw, fy, fx + fw - (rx + rw), fh))
    if ry > fy + EPS:
        out.append((fx, fy, fw, ry - fy))
    if ry + rh < fy + fh - EPS:
        out.append((fx, ry + rh, fw, fy + fh - (ry + rh)))
    return out


def _contains(a, b) -> bool:
    return (b[0] >= a[0] - EPS and b[1] >= a[1] - EPS
            and b[0] + b[2] <= a[0] + a[2] + EPS
            and b[1] + b[3] <= a[1] + a[3] + EPS)


def _prune(rects):
    rects = sorted(set(rects), key=lambda r: -r[2] * r[3])
    kept = []
    for r in rects:
        if not any(_contains(k, r) for k in kept):
            kept.append(r)
    return kept


# --------------------------------------------------------------------------
# Decodificador: cromosoma -> distribución de piezas en hojas
# --------------------------------------------------------------------------
class _OpenSheet:
    def __init__(self, unit: SheetUnit, p: PackParams):
        self.unit = unit
        W = unit.w - 2 * p.edge + p.kerf
        H = unit.h - 2 * p.edge + p.kerf
        self.bin = _GuillotineBin(W, H) if p.guillotine else _MaxRectsBin(W, H)
        self.layout = SheetLayout(unit)


def usable_fits(unit: SheetUnit, w: float, h: float, p: PackParams) -> bool:
    return (w + p.kerf <= unit.w - 2 * p.edge + p.kerf + EPS
            and h + p.kerf <= unit.h - 2 * p.edge + p.kerf + EPS)


def _orientations(piece: Piece, rot_gene: bool, allow: bool):
    base = [(piece.w, piece.h, False)]
    if not allow or abs(piece.w - piece.h) < EPS:
        return base
    rot = (piece.h, piece.w, True)
    return [rot, base[0]] if rot_gene else [base[0], rot]


def _try_place(sheet: _OpenSheet, piece: Piece, rot_gene: bool, p: PackParams) -> bool:
    k = p.kerf
    for w, h, rotated in _orientations(piece, rot_gene, p.can_rotate(sheet.unit)):
        found = sheet.bin.find(w + k, h + k)
        if found is None:
            continue
        if p.guillotine:
            x, y, i = found
            sheet.bin.place(x, y, w + k, h + k, i)
        else:
            x, y = found
            sheet.bin.place(x, y, w + k, h + k)
        sheet.layout.placements.append(
            Placement(piece.idx, x + p.edge, y + p.edge, w, h, rotated))
        return True
    return False


SHEET_POLICIES = ("mayor_area", "menor_area")


def order_stock(units: list[SheetUnit], policy: str = "mayor_area") -> list[SheetUnit]:
    """Orden en que el decodificador intenta abrir hojas (RF-03).

    Siempre primero los retazos, del más pequeño al más grande (se abre el
    retazo más pequeño que aloje la pieza). Después las hojas nuevas:
    - "mayor_area": de mayor a menor área (empate: menor costo).
    - "menor_area": de menor a mayor área (se abre la hoja más pequeña que
      aloje la pieza; empate: menor costo).
    El decodificador abre la PRIMERA hoja de esta lista donde cabe la pieza.
    """
    if policy not in SHEET_POLICIES:
        raise ValueError(f"Política de hoja desconocida: {policy}")
    offcuts = sorted((u for u in units if u.is_offcut), key=lambda u: (u.w * u.h, u.uid))
    sign = -1 if policy == "mayor_area" else 1
    sheets = sorted((u for u in units if not u.is_offcut),
                    key=lambda u: (sign * (u.w * u.h), u.cost, u.uid))
    return offcuts + sheets


def decode(chromosome, pieces: list[Piece], stock: list[SheetUnit], p: PackParams,
           with_offcuts: bool = True):
    """Decodificador constructivo. `chromosome` = secuencia de (idx_pieza, rot).

    `stock` debe venir ya ordenado con `order_stock`. Devuelve
    (lista de SheetLayout en orden de apertura, lista de piezas no colocadas).
    """
    open_sheets: list[_OpenSheet] = []
    remaining = list(stock)
    unplaced: list[int] = []
    for idx, rot in chromosome:
        piece = pieces[idx]
        if any(_try_place(s, piece, rot, p) for s in open_sheets):
            continue
        placed = False
        for j, unit in enumerate(remaining):
            fits = usable_fits(unit, piece.w, piece.h, p) or (
                p.can_rotate(unit) and usable_fits(unit, piece.h, piece.w, p))
            if not fits:
                continue
            sheet = _OpenSheet(unit, p)
            if _try_place(sheet, piece, rot, p):
                open_sheets.append(sheet)
                remaining.pop(j)
                placed = True
                break
        if not placed:
            unplaced.append(idx)
    layouts = [s.layout for s in open_sheets]
    if with_offcuts:
        for s in open_sheets:
            s.layout.offcuts = extract_offcuts(s, p)
    return layouts, unplaced


# --------------------------------------------------------------------------
# RN-06: clasificación de sobrantes
# --------------------------------------------------------------------------
def _qualifies(w: float, h: float, p: PackParams) -> bool:
    long_min = max(p.offcut_min_long, p.offcut_min_short)
    short_min = min(p.offcut_min_long, p.offcut_min_short)
    return max(w, h) + EPS >= long_min and min(w, h) + EPS >= short_min


def extract_offcuts(sheet: _OpenSheet, p: PackParams) -> list[Rect]:
    """Devuelve retazos recuperables disjuntos (en coordenadas reales).

    Un rectángulo libre (inflado) de w x h corresponde a un sobrante real de
    (w-k) x (h-k): el kerf del corte que lo separa de la pieza vecina.
    """
    k = p.kerf
    if p.guillotine:
        return _guillotine_offcuts(sheet, p)
    # Anidamiento libre: los rectángulos libres se traslapan; se extraen de
    # forma voraz el mayor que califique, se marca como ocupado y se repite.
    out: list[Rect] = []
    b = _MaxRectsBin(sheet.bin.W, sheet.bin.H)
    b.free = list(sheet.bin.free)
    while True:
        cands = [f for f in b.free if f[2] - k > EPS and f[3] - k > EPS
                 and _qualifies(f[2] - k, f[3] - k, p)]
        if not cands:
            break
        fx, fy, fw, fh = max(cands, key=lambda r: r[2] * r[3])
        out.append(Rect(fx + p.edge, fy + p.edge, fw - k, fh - k))
        b.place(fx, fy, fw, fh)
    return out


def _guillotine_offcuts(sheet: _OpenSheet, p: PackParams) -> list[Rect]:
    """RN-06 en modo guillotina.

    - Durante la búsqueda del AG (`consolidate_offcuts=False`): lectura directa
      de los rectángulos libres del árbol de cortes que califican. Es barata y
      siempre cortable en guillotina; sólo sirve para evaluar la aptitud.
    - Con `consolidate_offcuts=True` se usa la clasificación COMÚN
      (retazos.classify_offcuts), que depende sólo de la geometría final y es
      la misma que se aplica al baseline. El plan que se entrega siempre se
      reclasifica con ella (optimizer.optimize).
    """
    if p.consolidate_offcuts:
        from .retazos import classify_offcuts  # import local: retazos importa packing
        return classify_offcuts(sheet.layout, p)
    k = p.kerf
    direct = [f for f in sorted(sheet.bin.free, key=lambda r: -r[2] * r[3])
              if f[2] - k > EPS and f[3] - k > EPS and _qualifies(f[2] - k, f[3] - k, p)]
    return [Rect(fx + p.edge, fy + p.edge, fw - k, fh - k) for fx, fy, fw, fh in direct]
