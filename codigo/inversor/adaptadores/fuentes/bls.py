"""IPC de EE. UU. (CPI-U, todos los rubros, sin desestacionalizar) del BLS, API pública sin clave (v1)."""

from __future__ import annotations

from datetime import date
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from inversor.adaptadores.fuentes.http import ClienteHttp, pedir

BLS = "https://api.bls.gov/publicAPI/v1/timeseries/data"
SERIE_IPC = "CUUR0000SA0"


class _PuntoBls(BaseModel):
    model_config = ConfigDict(extra="ignore")
    year: str
    period: str
    value: str


class _SerieBls(BaseModel):
    model_config = ConfigDict(extra="ignore")
    seriesID: str
    data: list[_PuntoBls] = Field(default_factory=list)


class _ResultadosBls(BaseModel):
    model_config = ConfigDict(extra="ignore")
    series: list[_SerieBls] = Field(default_factory=list)


class _RespuestaBls(BaseModel):
    model_config = ConfigDict(extra="ignore")
    status: str
    Results: _ResultadosBls = Field(default_factory=_ResultadosBls)

    @model_validator(mode="after")
    def _exitosa(self) -> _RespuestaBls:
        if self.status != "REQUEST_SUCCEEDED" or not self.Results.series:
            raise ValueError(f"El BLS no devolvió la serie (estado {self.status}).")
        return self


def _validar_bls(datos: Any) -> _RespuestaBls:
    return _RespuestaBls.model_validate(datos)


def ipc_eeuu(
    desde: date,
    viejos: list[str] | None = None,
    *,
    cliente: ClienteHttp | None = None,
) -> list[tuple[date, float]]:
    """Índice mensual del IPC de EE. UU. desde el año de `desde`. Descarta promedios anuales (M13) y meses sin valor."""
    raw = pedir(
        f"{BLS}/{SERIE_IPC}?startyear={desde.year}&endyear={date.today().year}",
        viejos=viejos,
        cliente=cliente,
        fuente="BLS",
        validador=_validar_bls,
    )
    modelo = _validar_bls(raw)
    puntos: dict[date, float] = {}
    for p in modelo.Results.series[0].data:
        if not (p.period.startswith("M") and p.period != "M13"):
            continue
        try:
            valor = float(p.value)
            mes = int(p.period[1:])
            fecha = date(int(p.year), mes, 1)
        except ValueError:
            continue
        if fecha >= date(desde.year, 1, 1) and valor > 0:
            puntos[fecha] = valor
    return sorted(puntos.items())
