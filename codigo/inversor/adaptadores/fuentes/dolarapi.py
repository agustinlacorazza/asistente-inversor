"""Cliente de cotizaciones de dólar del día en DolarApi validado con Pydantic."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, TypeAdapter

from inversor.adaptadores.fuentes.http import ClienteHttp, pedir


class _DolarApiItem(BaseModel):
    model_config = ConfigDict(extra="ignore")
    casa: str
    compra: float | None = None
    venta: float | None = None


_ADAPTADOR = TypeAdapter(list[_DolarApiItem])


def dolares_hoy(
    viejos: list[str] | None = None,
    *,
    cliente: ClienteHttp | None = None,
) -> dict[str, float]:
    filas = pedir(
        "https://dolarapi.com/v1/dolares",
        viejos=viejos,
        cliente=cliente,
        fuente="DolarApi",
        validador=_ADAPTADOR.validate_python,
    )
    return {
        f["casa"]: (float(f["compra"]) + float(f["venta"])) / 2 for f in filas if f.get("compra") and f.get("venta")
    }
