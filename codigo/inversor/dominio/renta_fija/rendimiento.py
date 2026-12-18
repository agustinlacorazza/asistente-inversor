"""Métricas de rendimiento de bonos: TIR con brentq, duración, convexidad, paridad y spread."""

from datetime import date

from scipy.optimize import brentq

from inversor.nucleo.fechas import sumar_meses

from .flujos import dias_30_360, flujos, pagos_futuros, tasa_cupon


def precio_desde_tir(ticker, tir, liq, datos):
    return sum(m / (1 + tir) ** t for t, m in pagos_futuros(ticker, liq, datos))


def hpr(ticker, precio, tir_salida, liq, meses, datos, reinvertir_a=None):
    """Rendimiento de comprar a `precio` y valuar a `tir_salida` dentro de `meses`, con lo cobrado en el medio.

    Sin `reinvertir_a`, lo cobrado queda quieto (0 %). Con una tasa anual, cada pago se reinvierte hasta el
    horizonte: es lo que el inversor puede hacer de verdad y el rendimiento que dice la TIR."""
    fin = sumar_meses(liq, meses)
    cobrado = 0.0
    for f in flujos(ticker, datos):
        if liq < f["fecha"] <= fin:
            monto = f["interes"] + f["capital"]
            if reinvertir_a is not None:
                monto *= (1 + reinvertir_a) ** ((fin - f["fecha"]).days / 365)
            cobrado += monto
    return (cobrado + precio_desde_tir(ticker, tir_salida, fin, datos)) / precio - 1


def _tir_desde_pagos(pagos, precio):
    def f(y):
        return sum(m / (1 + y) ** t for t, m in pagos) - precio

    fa, fb = f(-0.5), f(5.0)
    if fa * fb <= 0:
        return float(brentq(f, -0.5, 5.0, xtol=1e-12, rtol=1e-12))

    # Fallback defensivo si ambos extremos tienen el mismo signo
    bajo, alto = -0.5, 5.0
    for _ in range(100):
        medio = (bajo + alto) / 2
        bajo, alto = (medio, alto) if f(medio) > 0 else (bajo, medio)
    return (bajo + alto) / 2


def tir_desde_pagos(pagos, precio):
    """TIR efectiva anual vía `brentq` compartida con instrumentos indexados/duales/DL."""
    return _tir_desde_pagos(pagos, precio)


def metricas_desde_pagos(pagos, precio, valor_tecnico):
    """Calcula TIR, duración modificada, convexidad y paridad sobre pagos `(t_anios, monto)`."""
    if not pagos or precio <= 0:
        raise ValueError("Sin pagos futuros o precio inválido")
    tir = _tir_desde_pagos(pagos, precio)
    presentes = [(t, m / (1 + tir) ** t) for t, m in pagos]
    duracion = sum(t * v for t, v in presentes) / precio / (1 + tir)
    convexidad = sum(t * (t + 1) * v for t, v in presentes) / precio / (1 + tir) ** 2
    paridad = precio / valor_tecnico if valor_tecnico > 0 else None
    return {
        "tir": tir,
        "duracion": duracion,
        "convexidad": convexidad,
        "paridad": paridad,
    }


def analizar(ticker, precio, liq, datos):
    """TIR efectiva anual y semestral, duración modificada, convexidad, paridad e intereses corridos."""
    pagos = pagos_futuros(ticker, liq, datos)
    if not pagos or precio <= 0:
        raise ValueError(f"{ticker}: sin pagos futuros o precio inválido")
    tir = _tir_desde_pagos(pagos, precio)
    presentes = [(t, m / (1 + tir) ** t) for t, m in pagos]
    duracion = sum(t * v for t, v in presentes) / precio / (1 + tir)
    convexidad = sum(t * (t + 1) * v for t, v in presentes) / precio / (1 + tir) ** 2

    futuro = next(f for f in flujos(ticker, datos) if f["fecha"] > liq)
    prox = futuro["fecha"]
    anterior = date(prox.year - (prox.month == 1), 7 if prox.month == 1 else 1, 9)
    cron = datos["cronogramas"][datos["bonos"][ticker]["cronograma"]]
    corrido = futuro["residual_antes"] * tasa_cupon(cron["cupones"], prox) / 100 * dias_30_360(anterior, liq) / 360
    return {
        "tir": tir,
        "tir_semestral": 2 * ((1 + tir) ** 0.5 - 1),
        "duracion": duracion,
        "convexidad": convexidad,
        "paridad": precio / (futuro["residual_antes"] + corrido),
        "corrido": corrido,
        "residual": futuro["residual_antes"],
        "proximo_pago": prox.isoformat(),
        "proximo_monto": futuro["interes"] + futuro["capital"],
        "verificado": cron["verificado"],
        "ley": datos["bonos"][ticker]["ley"],
    }


def tasa_tesoro(duracion, puntos):
    """Interpola la curva de EE.UU. `puntos`: [(plazo en años, tasa)] ordenados."""
    if not puntos:
        return None
    if duracion <= puntos[0][0]:
        return puntos[0][1]
    for (a, ta), (b, tb) in zip(puntos, puntos[1:]):
        if duracion <= b:
            return ta + (tb - ta) * (duracion - a) / (b - a)
    return puntos[-1][1]


def bonos_desde_datos(precios_bonos, datos_bonos, liq, curva):
    """Calcula métricas de bonos y lista de bonos sin cronograma a partir de datos leídos."""
    if not precios_bonos:
        return [], []
    hubo_operaciones = any((precios_bonos.get(f"{t}D") or {}).get("v") for t in datos_bonos["bonos"])
    salida = []
    for ticker in datos_bonos["bonos"]:
        cotizacion = precios_bonos.get(f"{ticker}D")
        if not cotizacion:
            continue
        m = analizar(ticker, cotizacion["c"], liq, datos_bonos)
        tesoro = tasa_tesoro(m["duracion"], curva)
        salida.append(
            {
                "ticker": ticker,
                "precio": cotizacion["c"],
                "volumen": cotizacion["v"] if hubo_operaciones else None,
                "precio_ars": (precios_bonos.get(ticker) or {}).get("c"),
                "spread": m["tir"] - tesoro if tesoro is not None else None,
                **m,
            }
        )
    sin = sorted(
        t
        for t, f in precios_bonos.items()
        if t[:2] in ("AO", "AN", "BP") and t[-1] not in "CD" and (f["v"] or not hubo_operaciones)
    )
    return salida, sin
