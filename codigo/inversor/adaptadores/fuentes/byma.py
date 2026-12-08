"""Cliente de cauciones en pesos de BYMA validado con Pydantic."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, TypeAdapter

from inversor.adaptadores.fuentes.http import ClienteHttp, pedir

BYMA = "https://open.bymadata.com.ar/vanoms-be-core/rest/api/bymadata/free/"


class _CaucionItem(BaseModel):
    model_config = ConfigDict(extra="ignore")
    symbol: str
    daysToMaturity: int = 0
    trade: float | None = None
    closingPrice: float | None = None


class _BymaWrapper(BaseModel):
    model_config = ConfigDict(extra="ignore")
    data: list[_CaucionItem]


_ADAPTADOR_LISTA = TypeAdapter(list[_CaucionItem])


def _validar_byma(datos: Any) -> list[_CaucionItem] | _BymaWrapper:
    if isinstance(datos, dict):
        return _BymaWrapper.model_validate(datos)
    return _ADAPTADOR_LISTA.validate_python(datos)


def caucion(
    viejos: list[str] | None = None,
    *,
    cliente: ClienteHttp | None = None,
) -> list[tuple[int, float]]:
    """[(días, TNA %)] de cauciones en pesos con operaciones. Vacío con el mercado cerrado."""
    r = pedir(
        BYMA + "cauciones",
        cuerpo={"excludeZeroPxAndQty": False},
        usar_copia=False,
        intentos=2,
        viejos=viejos,
        cliente=cliente,
        fuente="BYMA",
        validador=_validar_byma,
    )
    filas = r["data"] if isinstance(r, dict) else r
    salida: list[tuple[int, float]] = []
    for f in filas:
        tasa = f.get("trade") or f.get("closingPrice")
        if f.get("symbol", "").startswith("PESOS") and f.get("daysToMaturity", 0) > 0 and tasa:
            salida.append((int(f["daysToMaturity"]), float(tasa)))
    return sorted(salida)
