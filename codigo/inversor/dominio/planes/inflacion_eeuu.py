"""Inflación de EE. UU. tomada del IPC publicado (BLS, CPI-U) en lugar de cargarla a mano."""

from __future__ import annotations

import copy
from datetime import date
from typing import Any

FUENTE = "BLS · IPC de EE. UU. (CPI-U, todos los rubros), variación interanual"
MIN_PCT, MAX_PCT = -5.0, 30.0
DIAS_DATO_VIEJO = 75


def interanual_pct(puntos: list[tuple[date, float]]) -> tuple[float, date] | None:
    """Variación del último índice contra el del mismo mes del año anterior (sin aproximar fechas)."""
    if not puntos:
        return None
    por_mes = {(d.year, d.month): v for d, v in puntos}
    ultimo = max(puntos, key=lambda p: p[0])[0]
    previo = por_mes.get((ultimo.year - 1, ultimo.month))
    actual = por_mes[(ultimo.year, ultimo.month)]
    if not previo or previo <= 0:
        return None
    return (actual / previo - 1) * 100, ultimo


def con_inflacion_eeuu(
    cfg: dict[str, Any], puntos: list[tuple[date, float]], *, hoy: date
) -> tuple[dict[str, Any], str | None]:
    """`cfg` con la inflación de EE. UU. completada desde la serie si no hay un valor cargado (no toca el original)."""
    nuevo = copy.deepcopy(cfg)
    tc = nuevo.setdefault("tipo_de_cambio_real", {})
    if tc.get("inflacion_eeuu_anual_pct") is not None:
        return nuevo, None
    medida = interanual_pct(puntos)
    if medida is None:
        return nuevo, None
    pct, fecha = medida
    if not MIN_PCT <= pct <= MAX_PCT:
        return nuevo, None
    tc["inflacion_eeuu_anual_pct"] = pct
    tc["fuente"] = FUENTE
    tc["fecha"] = fecha.isoformat()
    aviso = None
    if (hoy - fecha).days > DIAS_DATO_VIEJO:
        aviso = (
            f"La inflación de EE. UU. es la del mes {fecha:%m/%Y}: tiene más de {DIAS_DATO_VIEJO} días "
            "(el BLS todavía no publicó otra o la descarga falló)."
        )
    return nuevo, aviso
