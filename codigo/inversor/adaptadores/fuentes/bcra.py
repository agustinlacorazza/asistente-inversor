"""Cliente de estadísticas del BCRA validado con Pydantic."""

from __future__ import annotations

from datetime import date
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from inversor.adaptadores.fuentes.http import ClienteHttp, pedir
from inversor.nucleo.fechas import a_fecha

BCRA = "https://api.bcra.gob.ar/estadisticas/v4.0/monetarias"


class _DetalleBcra(BaseModel):
    model_config = ConfigDict(extra="ignore")
    fecha: str
    valor: float


class _ResultadoBcra(BaseModel):
    model_config = ConfigDict(extra="ignore")
    detalle: list[_DetalleBcra] = Field(default_factory=list)


class _ResultsetBcra(BaseModel):
    model_config = ConfigDict(extra="ignore")
    count: int = 0


class _MetadataBcra(BaseModel):
    model_config = ConfigDict(extra="ignore")
    resultset: _ResultsetBcra = Field(default_factory=_ResultsetBcra)


class _RespuestaBcra(BaseModel):
    model_config = ConfigDict(extra="ignore")
    metadata: _MetadataBcra = Field(default_factory=_MetadataBcra)
    results: list[_ResultadoBcra] = Field(default_factory=list)


def _validar_bcra(datos: Any) -> _RespuestaBcra:
    return _RespuestaBcra.model_validate(datos)


def bcra(
    variable: str | int,
    desde: date,
    viejos: list[str] | None = None,
    *,
    cliente: ClienteHttp | None = None,
) -> list[tuple[date, float]]:
    """Descarga y valida la serie histórica de una variable monetaria del BCRA."""
    salida: list[tuple[date, float]] = []
    desplazamiento = 0
    while True:
        raw = pedir(
            f"{BCRA}/{variable}?desde={desde}&limit=3000&offset={desplazamiento}",
            viejos=viejos,
            cliente=cliente,
            fuente="BCRA",
            validador=_validar_bcra,
        )
        modelo = _RespuestaBcra.model_validate(raw)
        detalle = modelo.results[0].detalle if modelo.results else []
        salida.extend((a_fecha(x.fecha), float(x.valor)) for x in detalle)
        desplazamiento += len(detalle)
        if not detalle or desplazamiento >= modelo.metadata.resultset.count:
            return sorted(salida)
