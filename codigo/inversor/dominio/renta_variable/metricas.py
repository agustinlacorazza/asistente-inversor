"""Cálculos puros de métricas de acciones, ETFs, CEDEARs y acciones argentinas."""

import statistics
from datetime import timedelta

from inversor.nucleo.fechas import valor_en, variacion


def metricas_serie(serie):
    """Serie diaria [(fecha, precio)]. Devuelve None si hay menos de un año de historia útil."""
    if len(serie) < 60:
        return None
    ultima, precio = serie[-1]
    precios = [p for _, p in serie]
    anio = [p for d, p in serie if (ultima - d).days <= 365]
    pico, caida = anio[0], 0.0
    for p in anio:
        pico = max(pico, p)
        caida = min(caida, p / pico - 1)
    diarios = [b / a - 1 for a, b in zip(precios[-127:], precios[-126:])]
    vol = statistics.stdev(diarios) * 252**0.5 if len(diarios) > 2 else None
    cierre_previo = valor_en(serie, ultima.replace(month=1, day=1) - timedelta(days=1))
    m = {
        "precio": precio,
        "fecha": ultima.isoformat(),
        "r1m": variacion(serie, 30),
        "r3m": variacion(serie, 91),
        "r6m": variacion(serie, 182),
        "r12m": variacion(serie, 365),
        "ytd": precio / cierre_previo - 1 if cierre_previo else None,
        "vol": vol,
        "caida": caida,
        "desde_max": precio / max(anio) - 1,
        "tendencia": precio > sum(precios[-200:]) / len(precios[-200:]),
    }
    m["puntaje"] = (m["r6m"] + m["r12m"]) / 2 / vol if vol and m["r6m"] is not None and m["r12m"] is not None else None
    return m


def en_dolares(serie, ccl):
    return [(d, p / valor_en(ccl, d)) for d, p in serie if valor_en(ccl, d)]


def _ccl_del_cedear(cedears, ticker):
    """Precio en pesos / precio en dólar cable; solo si la especie en dólares operó de verdad."""
    pesos, cable = cedears.get(ticker), cedears.get(f"{ticker}C")
    return pesos["c"] / cable["c"] if pesos and cable and cable["v"] >= 500 else None


def renta_variable_desde_datos(universo_rv, series_px, cedears, implicitos):
    referencia = statistics.median(implicitos.values()) if implicitos else None
    salida = []
    for ticker, (nombre, tema) in universo_rv.items():
        m = metricas_serie(series_px.get(ticker, []))
        if not m:
            continue
        local = (cedears or {}).get(ticker)
        implicito = (implicitos or {}).get(ticker) or _ccl_del_cedear(cedears or {}, ticker)
        salida.append(
            {
                "ticker": ticker,
                "nombre": nombre,
                "tema": tema,
                **m,
                "cedear": local["c"] if local else None,
                "prima_ccl": implicito / referencia - 1 if implicito and referencia else None,
            }
        )
    return salida


def acciones_argentinas_desde_datos(universo, series_ar, series_adr, ccl, panel_stocks):
    salida = []
    for ticker, (nombre, tema) in universo["acciones_ar"].items():
        if ticker in universo["adr_usd"]:
            m = metricas_serie(series_adr.get(ticker, []))
        else:
            m = metricas_serie(en_dolares(series_ar.get(ticker, []), ccl))
        if m:
            local = (panel_stocks or {}).get(ticker)
            salida.append(
                {"ticker": ticker, "nombre": nombre, "tema": tema, **m, "precio_ars": local["c"] if local else None}
            )
    return salida
