"""Cliente de precios históricos de Yahoo Finance validado con Pydantic."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any
from urllib.parse import quote

from pydantic import BaseModel, ConfigDict, Field

from inversor.adaptadores.fuentes.http import ClienteHttp, ErrorFuente, pedir
from inversor.nucleo.fechas import Reloj, ahora_utc


class _YahooMeta(BaseModel):
    model_config = ConfigDict(extra="ignore")
    gmtoffset: int = 0


class _YahooQuote(BaseModel):
    model_config = ConfigDict(extra="ignore")
    close: list[float | None] = Field(default_factory=list)


class _YahooAdjClose(BaseModel):
    model_config = ConfigDict(extra="ignore")
    adjclose: list[float | None] = Field(default_factory=list)


class _YahooIndicators(BaseModel):
    model_config = ConfigDict(extra="ignore")
    quote: list[_YahooQuote] = Field(min_length=1)
    adjclose: list[_YahooAdjClose] = Field(default_factory=list)


class _YahooResult(BaseModel):
    model_config = ConfigDict(extra="ignore")
    meta: _YahooMeta = Field(default_factory=_YahooMeta)
    timestamp: list[int]
    indicators: _YahooIndicators


class _YahooChart(BaseModel):
    model_config = ConfigDict(extra="ignore")
    result: list[_YahooResult]


class _YahooRespuesta(BaseModel):
    model_config = ConfigDict(extra="ignore")
    chart: _YahooChart


def _validar_yahoo(datos: Any) -> _YahooRespuesta:
    return _YahooRespuesta.model_validate(datos)


def ajustar_splits(serie: list[tuple[date, float]]) -> list[tuple[date, float]]:
    """Corrige saltos de 3x o más que la fuente no ajustó."""
    serie = list(serie)
    for i in range(len(serie) - 1, 0, -1):
        salto = serie[i - 1][1] / serie[i][1]
        factor = salto if salto > 1 else 1 / salto
        if factor >= 3 and abs(factor - round(factor)) / factor < 0.07:
            k = 1 / round(factor) if salto > 1 else round(factor)
            serie[:i] = [(d, p * k) for d, p in serie[:i]]
    return serie


def yahoo(
    simbolo: str,
    viejos: list[str] | None = None,
    *,
    cliente: ClienteHttp | None = None,
    desde: date | None = None,
    reloj: Reloj | None = None,
) -> list[tuple[date, float]]:
    """Historia diaria completa o incremental desde `desde`, ajustada por dividendos y splits."""
    dia_maniana = ahora_utc(reloj).date()
    fin = int(datetime(dia_maniana.year, dia_maniana.month, dia_maniana.day, tzinfo=timezone.utc).timestamp()) + 86400
    period1 = (
        int(datetime(desde.year, desde.month, desde.day, tzinfo=timezone.utc).timestamp()) if desde is not None else 0
    )
    raw = pedir(
        f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(simbolo)}?period1={period1}&period2={fin}&interval=1d",
        viejos=viejos,
        cliente=cliente,
        fuente=f"Yahoo {simbolo}",
        validador=_validar_yahoo,
    )
    modelo = _YahooRespuesta.model_validate(raw)
    if not modelo.chart.result:
        raise ErrorFuente(f"{simbolo}: sin datos")
    r = modelo.chart.result[0]
    cierres = r.indicators.adjclose[0].adjclose if r.indicators.adjclose else r.indicators.quote[0].close
    desfase = r.meta.gmtoffset
    por_dia: dict[date, float] = {
        datetime.fromtimestamp(t + desfase, timezone.utc).date(): float(c)
        for t, c in zip(r.timestamp, cierres)
        if c and c > 0
    }
    if not por_dia:
        raise ErrorFuente(f"{simbolo}: sin datos")
    return ajustar_splits(sorted(por_dia.items()))
