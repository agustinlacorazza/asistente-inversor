"""Clientes de data912 (paneles en vivo, historia de bonos y CCL implícito)."""

from inversor.adaptadores.fuentes.http import ErrorFuente, pedir
from inversor.nucleo.fechas import a_fecha

DATA912 = "https://data912.com"


def sin_picos(puntos, salto=0.15):
    """Saca los valores aislados que saltan y vuelven: son errores de carga, no movimientos."""
    salida = puntos[:1]
    for i in range(1, len(puntos) - 1):
        antes, valor, despues = salida[-1][1], puntos[i][1], puntos[i + 1][1]
        pico = abs(valor / antes - 1) > salto and abs(despues / valor - 1) > salto and abs(despues / antes - 1) < salto
        if not pico:
            salida.append(puntos[i])
    return salida + puntos[1:][-1:]


def historia_bono(ticker, viejos=None):
    """Cierres diarios en dólares (especie D) según data912."""
    filas = pedir(f"{DATA912}/historical/bonds/{ticker}D", viejos=viejos)
    puntos = sorted((a_fecha(f["date"]), float(f["c"])) for f in filas if f.get("c"))
    if not puntos:
        raise ErrorFuente(f"{ticker}: sin historia")
    return sin_picos(puntos)


def en_vivo(panel, viejos=None):
    """Panel de data912: arg_stocks, arg_cedears, arg_bonds, arg_notes, arg_corp."""
    return {
        f["symbol"]: {"c": f["c"], "v": f.get("v") or 0, "var": f.get("pct_change")}
        for f in pedir(f"{DATA912}/live/{panel}", viejos=viejos)
        if f.get("c")
    }


def ccl_implicito(viejos=None):
    return {f["ticker_ar"]: f["CCL_mark"] for f in pedir(f"{DATA912}/live/ccl", viejos=viejos) if f.get("CCL_mark")}
