"""Series de Tiempo de la República Argentina (datos.gob.ar): EMAE, IPC, empleo, salarios, fiscal, comercio."""

from __future__ import annotations

from datetime import date
from typing import Any

from pydantic import BaseModel, ConfigDict

from inversor.adaptadores.fuentes.http import ClienteHttp, pedir
from inversor.nucleo.fechas import a_fecha

SERIES = "https://apis.datos.gob.ar/series/api/series"
LIMITE = 5000


class _RespuestaSerie(BaseModel):
    model_config = ConfigDict(extra="ignore")
    data: list[list[Any]]


def _validar_serie(datos: Any) -> _RespuestaSerie:
    return _RespuestaSerie.model_validate(datos)


def serie(
    id_serie: str,
    desde: date,
    viejos: list[str] | None = None,
    *,
    cliente: ClienteHttp | None = None,
) -> list[tuple[date, float]]:
    """Puntos (fecha, valor) de una serie; descarta fechas ilegibles y valores vacíos."""
    raw = pedir(
        f"{SERIES}?ids={id_serie}&start_date={desde.isoformat()}&limit={LIMITE}&format=json&sort=asc",
        viejos=viejos,
        cliente=cliente,
        fuente="datos.gob.ar",
        validador=_validar_serie,
    )
    salida: dict[date, float] = {}
    for fila in _validar_serie(raw).data:
        if len(fila) < 2 or fila[1] is None:
            continue
        try:
            salida[a_fecha(str(fila[0]))] = float(fila[1])
        except (ValueError, TypeError):
            continue
    return sorted(salida.items())
