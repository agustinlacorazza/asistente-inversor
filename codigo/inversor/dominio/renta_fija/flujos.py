"""Calendario y flujos de bonos soberanos en dólares (base 30/360)."""

from datetime import date, timedelta


def dias_30_360(a, b):
    return (b.year - a.year) * 360 + (b.month - a.month) * 30 + (min(b.day, 30) - min(a.day, 30))


def liquidacion(dia, feriados):
    """T+1 hábil."""
    d = dia + timedelta(days=1)
    while d.weekday() >= 5 or f"{d:%m-%d}" in feriados:
        d += timedelta(days=1)
    return d


def _semestres(desde, hasta):
    d = desde
    while d <= hasta:
        yield d
        d = date(d.year + (d.month == 7), 1 if d.month == 7 else 7, 9)


def tasa_cupon(cupones, d):
    return next(t for hasta, t in cupones if d <= date.fromisoformat(hasta))


def flujos(ticker, datos):
    """[{fecha, interes, capital, residual_antes}] desde el primer pago."""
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
                "interes": residual * tasa_cupon(cron["cupones"], d) / 200,
                "capital": capital,
                "residual_antes": residual,
            }
        )
        residual -= capital
    return salida


def pagos_futuros(ticker, liq, datos):
    return [
        (dias_30_360(liq, f["fecha"]) / 360, f["interes"] + f["capital"])
        for f in flujos(ticker, datos)
        if f["fecha"] > liq
    ]
