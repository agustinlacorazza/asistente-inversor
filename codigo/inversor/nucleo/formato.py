"""Formato argentino (es-AR) de números, montos, variaciones y fechas."""

from __future__ import annotations

import math
from datetime import date, datetime
from decimal import Decimal

Numero = int | float | Decimal

_MENOS_UNICODE = "\u2212"

_MESES_CORTOS = (
    "ene",
    "feb",
    "mar",
    "abr",
    "may",
    "jun",
    "jul",
    "ago",
    "sep",
    "oct",
    "nov",
    "dic",
)

_MESES_LARGOS = (
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)


def _a_float_finito(x: Numero | None) -> float | None:
    if x is None:
        return None
    try:
        valor = float(x)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(valor):
        return None
    return valor


def _formatear_abs_es(magnitud: float, dec: int) -> str:
    return f"{magnitud:,.{dec}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def _asegurar_fecha(valor: date | datetime | str) -> date:
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    return date.fromisoformat(valor[:10])


def num(x: Numero | None, dec: int = 0) -> str:
    """Formato argentino clásico compatible con salidas históricas (guion ASCII)."""
    val = _a_float_finito(x)
    if val is None:
        return "s/d"
    return f"{val:,.{dec}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def pct(x: Numero | None, signo: bool = False, dec: int = 1) -> str:
    """Porcentaje de `x` en tanto por uno (`0.123` -> `'12,3%'`)."""
    val = _a_float_finito(x)
    if val is None:
        return "s/d"
    prefijo = "+" if signo and val > 0 else ""
    return prefijo + num(100 * val, dec) + "%"


def numero_es(x: Numero | None, dec: int = 2) -> str:
    """Número en es-AR con signo menos tipográfico (`−`) cuando es negativo."""
    val = _a_float_finito(x)
    if val is None:
        return "s/d"
    if round(val, dec) == 0:
        val = 0.0
    prefijo = _MENOS_UNICODE if val < 0 else ""
    return prefijo + _formatear_abs_es(abs(val), dec)


def pesos(x: Numero | None) -> str:
    """Monto en pesos: sin decimales desde $100, con 2 debajo."""
    val = _a_float_finito(x)
    if val is None:
        return "s/d"
    dec = 0 if abs(val) >= 100 else 2
    prefijo = _MENOS_UNICODE if val < 0 else ""
    return f"{prefijo}$ {_formatear_abs_es(abs(val), dec)}"


def dolares(x: Numero | None) -> str:
    """Monto en dólares: sin decimales desde US$100, con 2 debajo."""
    val = _a_float_finito(x)
    if val is None:
        return "s/d"
    dec = 0 if abs(val) >= 100 else 2
    prefijo = _MENOS_UNICODE if val < 0 else ""
    return f"{prefijo}US$ {_formatear_abs_es(abs(val), dec)}"


def variacion_pct(x: Numero | None, dec: int = 1) -> str:
    """Variación porcentual con signo explícito (`+3,4%`, `−2,1%`, `0,0%`)."""
    val = _a_float_finito(x)
    if val is None:
        return "s/d"
    porc = 100.0 * val
    if round(porc, dec) == 0:
        porc = 0.0
    prefijo = "+" if porc > 0 else (_MENOS_UNICODE if porc < 0 else "")
    return f"{prefijo}{_formatear_abs_es(abs(porc), dec)}%"


def puntos_porcentuales(x: Numero | None) -> str:
    """Diferencia en puntos porcentuales (`+2 pp`, `−3,5 pp`, `0 pp`)."""
    val = _a_float_finito(x)
    if val is None:
        return "s/d"
    dec = 0 if abs(val - round(val)) < 1e-9 else 1
    if round(val, dec) == 0:
        val = 0.0
    prefijo = "+" if val > 0 else (_MENOS_UNICODE if val < 0 else "")
    return f"{prefijo}{_formatear_abs_es(abs(val), dec)} pp"


def grande(x: Numero | None) -> str:
    """Compacta montos o cantidades grandes en `M` o `mil`."""
    val = _a_float_finito(x)
    if val is None:
        return "s/d"
    prefijo = _MENOS_UNICODE if val < 0 else ""
    magnitud = abs(val)
    if magnitud >= 1_000_000:
        escalado = magnitud / 1_000_000
        dec = 0 if abs(escalado - round(escalado)) < 1e-9 else 1
        return f"{prefijo}{_formatear_abs_es(escalado, dec)} M"
    if magnitud >= 1_000:
        escalado = magnitud / 1_000
        dec = 0 if abs(escalado - round(escalado)) < 1e-9 else 1
        return f"{prefijo}{_formatear_abs_es(escalado, dec)} mil"
    return numero_es(val, 0)


def fecha_corta(valor: date | datetime | str | None) -> str:
    """Fecha legible corta (`8 dic 2026`)."""
    if valor is None:
        return "s/d"
    dia = _asegurar_fecha(valor)
    return f"{dia.day} {_MESES_CORTOS[dia.month - 1]} {dia.year}"


def fecha_numerica(valor: date | datetime | str | None) -> str:
    """Fecha numérica argentina (`08/12/2026`)."""
    if valor is None:
        return "s/d"
    dia = _asegurar_fecha(valor)
    return f"{dia.day:02d}/{dia.month:02d}/{dia.year:04d}"


def mes_anio(valor: date | datetime | str | None) -> str:
    """Mes y año en español (`diciembre de 2026`)."""
    if valor is None:
        return "s/d"
    dia = _asegurar_fecha(valor)
    return f"{_MESES_LARGOS[dia.month - 1]} de {dia.year}"
