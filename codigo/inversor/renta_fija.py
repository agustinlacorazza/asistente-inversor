"""Bonos soberanos en dólares: flujos, TIR, duración, convexidad y paridad.

Precios y flujos por cada 100 nominales originales. Tiempo en base 30/360.
"""

from datetime import date, timedelta

from . import comun


def dias_30_360(a, b):
    return (b.year - a.year) * 360 + (b.month - a.month) * 30 + (min(b.day, 30) - min(a.day, 30))


def liquidacion(dia, feriados=None):
    """T+1 hábil."""
    if feriados is None:
        feriados = comun.config("bonos")["feriados_fijos"]
    d = dia + timedelta(days=1)
    while d.weekday() >= 5 or f"{d:%m-%d}" in feriados:
        d += timedelta(days=1)
    return d


def _semestres(desde, hasta):
    d = desde
    while d <= hasta:
        yield d
        d = date(d.year + (d.month == 7), 1 if d.month == 7 else 7, 9)


def _tasa(cupones, d):
    return next(t for hasta, t in cupones if d <= date.fromisoformat(hasta))


def flujos(ticker, datos=None):
    """[{fecha, interes, capital, residual_antes}] desde el primer pago."""
    datos = datos or comun.config("bonos")
    cron = datos["cronogramas"][datos["bonos"][ticker]["cronograma"]]
    fin = date.fromisoformat(cron["cupones"][-1][0])
    n, primera = cron["cuotas"], cron.get("primera_cuota_pct")
    cuotas = [primera] + [(100 - primera) / (n - 1)] * (n - 1) if primera else [100 / n] * n
    amortizacion = dict(zip(_semestres(date.fromisoformat(cron["primera_amortizacion"]), fin), cuotas))
    residual, salida = 100.0, []
    for d in _semestres(date(2021, 7, 9), fin):
        capital = amortizacion.get(d, 0.0)
        salida.append(
            {
                "fecha": d,
                "interes": residual * _tasa(cron["cupones"], d) / 200,
                "capital": capital,
                "residual_antes": residual,
            }
        )
        residual -= capital
    return salida


def _pagos(ticker, liq, datos):
    return [
        (dias_30_360(liq, f["fecha"]) / 360, f["interes"] + f["capital"])
        for f in flujos(ticker, datos)
        if f["fecha"] > liq
    ]


def precio_desde_tir(ticker, tir, liq, datos=None):
    return sum(m / (1 + tir) ** t for t, m in _pagos(ticker, liq, datos))


def hpr(ticker, precio, tir_salida, liq, meses, datos=None):
    """Rendimiento de comprar a `precio` y valuar a `tir_salida` dentro de `meses`, con lo cobrado en el medio."""
    datos = datos or comun.config("bonos")
    fin = comun.sumar_meses(liq, meses)
    cobrado = sum(f["interes"] + f["capital"] for f in flujos(ticker, datos) if liq < f["fecha"] <= fin)
    return (cobrado + precio_desde_tir(ticker, tir_salida, fin, datos)) / precio - 1


def analizar(ticker, precio, liq, datos=None):
    """TIR efectiva anual y semestral, duración modificada, convexidad, paridad e intereses corridos."""
    datos = datos or comun.config("bonos")
    pagos = _pagos(ticker, liq, datos)
    if not pagos or precio <= 0:
        raise ValueError(f"{ticker}: sin pagos futuros o precio inválido")
    bajo, alto = -0.5, 5.0
    for _ in range(100):
        medio = (bajo + alto) / 2
        valor = sum(m / (1 + medio) ** t for t, m in pagos)
        bajo, alto = (medio, alto) if valor > precio else (bajo, medio)
    tir = (bajo + alto) / 2
    presentes = [(t, m / (1 + tir) ** t) for t, m in pagos]
    duracion = sum(t * v for t, v in presentes) / precio / (1 + tir)
    convexidad = sum(t * (t + 1) * v for t, v in presentes) / precio / (1 + tir) ** 2

    futuro = next(f for f in flujos(ticker, datos) if f["fecha"] > liq)
    prox = futuro["fecha"]
    anterior = date(prox.year - (prox.month == 1), 7 if prox.month == 1 else 1, 9)
    cron = datos["cronogramas"][datos["bonos"][ticker]["cronograma"]]
    corrido = futuro["residual_antes"] * _tasa(cron["cupones"], prox) / 100 * dias_30_360(anterior, liq) / 360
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
