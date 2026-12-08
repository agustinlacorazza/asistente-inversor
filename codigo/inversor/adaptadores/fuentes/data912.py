"""Clientes de data912 (paneles en vivo, historia de bonos y CCL implícito) validados con Pydantic."""

from __future__ import annotations

from datetime import date
from typing import Any

from pydantic import BaseModel, ConfigDict, TypeAdapter

from inversor.adaptadores.fuentes.http import ClienteHttp, ErrorFuente, pedir
from inversor.nucleo.fechas import a_fecha

DATA912 = "https://data912.com"


class _BonoHistItem(BaseModel):
    model_config = ConfigDict(extra="ignore")
    date: str
    c: float | None = None


class _PanelVivoItem(BaseModel):
    model_config = ConfigDict(extra="ignore")
    symbol: str
    c: float | None = None
    v: float | None = None
    pct_change: float | None = None


class _CclItem(BaseModel):
    model_config = ConfigDict(extra="ignore")
    ticker_ar: str
    CCL_mark: float | None = None


_ADAPTADOR_BONO = TypeAdapter(list[_BonoHistItem])
_ADAPTADOR_PANEL = TypeAdapter(list[_PanelVivoItem])
_ADAPTADOR_CCL = TypeAdapter(list[_CclItem])


def sin_picos(puntos: list[tuple[date, float]], salto: float = 0.15) -> list[tuple[date, float]]:
    """Saca los valores aislados que saltan y vuelven: son errores de carga, no movimientos."""
    salida = puntos[:1]
    for i in range(1, len(puntos) - 1):
        antes, valor, despues = salida[-1][1], puntos[i][1], puntos[i + 1][1]
        pico = abs(valor / antes - 1) > salto and abs(despues / valor - 1) > salto and abs(despues / antes - 1) < salto
        if not pico:
            salida.append(puntos[i])
    return salida + puntos[1:][-1:]


def historia_bono(
    ticker: str,
    viejos: list[str] | None = None,
    *,
    cliente: ClienteHttp | None = None,
    desde: date | None = None,
) -> list[tuple[date, float]]:
    """Cierres diarios en dólares (especie D) según data912."""
    filas = pedir(
        f"{DATA912}/historical/bonds/{ticker}D",
        viejos=viejos,
        cliente=cliente,
        fuente=f"data912 {ticker}",
        validador=_ADAPTADOR_BONO.validate_python,
    )
    puntos = sorted(
        (a_fecha(f["date"]), float(f["c"]))
        for f in filas
        if f.get("c") and (desde is None or a_fecha(f["date"]) >= desde)
    )
    if not puntos:
        raise ErrorFuente(f"{ticker}: sin historia")
    return sin_picos(puntos)


def en_vivo(
    panel: str,
    viejos: list[str] | None = None,
    *,
    cliente: ClienteHttp | None = None,
) -> dict[str, dict[str, Any]]:
    """Panel de data912: arg_stocks, arg_cedears, arg_bonds, arg_notes, arg_corp."""
    filas = pedir(
        f"{DATA912}/live/{panel}",
        viejos=viejos,
        cliente=cliente,
        fuente=f"data912 {panel}",
        validador=_ADAPTADOR_PANEL.validate_python,
    )
    return {f["symbol"]: {"c": f["c"], "v": f.get("v") or 0, "var": f.get("pct_change")} for f in filas if f.get("c")}


def ccl_implicito(
    viejos: list[str] | None = None,
    *,
    cliente: ClienteHttp | None = None,
) -> dict[str, float]:
    filas = pedir(
        f"{DATA912}/live/ccl",
        viejos=viejos,
        cliente=cliente,
        fuente="data912 CCL",
        validador=_ADAPTADOR_CCL.validate_python,
    )
    return {f["ticker_ar"]: float(f["CCL_mark"]) for f in filas if f.get("CCL_mark")}
