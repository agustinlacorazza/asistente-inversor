"""Cliente de cotizaciones de dólar del día en DolarApi."""

from inversor.adaptadores.fuentes.http import pedir


def dolares_hoy(viejos=None):
    filas = pedir("https://dolarapi.com/v1/dolares", viejos=viejos)
    return {f["casa"]: (f["compra"] + f["venta"]) / 2 for f in filas if f.get("compra") and f.get("venta")}
