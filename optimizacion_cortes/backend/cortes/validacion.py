"""Validación estricta de números de entrada (formularios, API, archivos y
fórmulas).

Reglas comunes:
- Se rechazan NaN, infinitos y valores booleanos (``true`` no es "1").
- Un campo entero NO se trunca: 1.9 es un error, no 1.
- Se acepta coma decimal en texto ("2,5") porque así llegan muchos .csv.
"""
from __future__ import annotations

import math
from numbers import Real


class NumeroInvalido(ValueError):
    """Error con un mensaje listo para mostrarse al usuario."""


def numero(v, *, entero: bool = False, minimo: float | None = None, maximo: float | None = None,
           minimo_excluido: bool = False, campo: str = "valor") -> float | int:
    """Convierte `v` en número finito o lanza NumeroInvalido con un mensaje claro.

    - entero: exige un número entero exacto (2 o 2.0 valen; 2.5 no).
    - minimo / maximo: límites inclusivos; con minimo_excluido el mínimo es estricto.
    """
    if isinstance(v, bool) or v is None:
        raise NumeroInvalido(f"{campo}: se esperaba un número")
    if isinstance(v, Real):
        x = float(v)
    else:
        s = str(v).strip().replace(",", ".")
        if not s:
            raise NumeroInvalido(f"{campo}: campo obligatorio vacío")
        try:
            x = float(s)
        except ValueError:
            raise NumeroInvalido(f"{campo}: '{v}' no es un número") from None
    if not math.isfinite(x):
        raise NumeroInvalido(f"{campo}: el valor debe ser finito (no se aceptan NaN ni infinito)")
    if entero:
        if x != math.floor(x):
            raise NumeroInvalido(f"{campo}: debe ser un número entero (recibido {v}); no se redondea")
        x = int(x)
    if minimo is not None:
        if minimo_excluido and not x > minimo:
            raise NumeroInvalido(f"{campo}: debe ser mayor que {minimo:g}")
        if not minimo_excluido and not x >= minimo:
            raise NumeroInvalido(f"{campo}: debe ser mayor o igual que {minimo:g}")
    if maximo is not None and not x <= maximo:
        raise NumeroInvalido(f"{campo}: debe ser menor o igual que {maximo:g}")
    return x


def booleano(v, *, campo: str = "valor") -> bool:
    """Acepta true/false, 1/0 y sí/no; cualquier otra cosa es error."""
    if isinstance(v, bool):
        return v
    if isinstance(v, Real) and not isinstance(v, bool) and v in (0, 1):
        return bool(v)
    s = str(v if v is not None else "").strip().lower()
    if s in ("1", "true", "si", "sí", "s", "yes", "verdadero"):
        return True
    if s in ("0", "false", "no", "n", "falso"):
        return False
    raise NumeroInvalido(f"{campo}: use sí/no (recibido '{v}')")
