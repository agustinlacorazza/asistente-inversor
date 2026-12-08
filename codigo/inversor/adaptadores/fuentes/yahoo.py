"""Cliente de precios históricos de Yahoo Finance."""

import time
from datetime import datetime, timezone
from urllib.parse import quote

from inversor.adaptadores.fuentes.http import ErrorFuente, pedir


def ajustar_splits(serie):
    """Corrige saltos de 3x o más que la fuente no ajustó."""
    serie = list(serie)
    for i in range(len(serie) - 1, 0, -1):
        salto = serie[i - 1][1] / serie[i][1]
        factor = salto if salto > 1 else 1 / salto
        if factor >= 3 and abs(factor - round(factor)) / factor < 0.07:
            k = 1 / round(factor) if salto > 1 else round(factor)
            serie[:i] = [(d, p * k) for d, p in serie[:i]]
    return serie


def yahoo(simbolo, viejos=None):
    """Historia diaria completa, ajustada por dividendos y splits."""
    fin = int(time.time()) + 86400
    r = pedir(
        f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(simbolo)}?period1=0&period2={fin}&interval=1d",
        viejos=viejos,
    )["chart"]["result"][0]
    ind = r["indicators"]
    cierres = (ind.get("adjclose") or [{}])[0].get("adjclose") or ind["quote"][0]["close"]
    desfase = r["meta"].get("gmtoffset", 0)
    por_dia = {
        datetime.fromtimestamp(t + desfase, timezone.utc).date(): c
        for t, c in zip(r["timestamp"], cierres)
        if c and c > 0
    }
    if not por_dia:
        raise ErrorFuente(f"{simbolo}: sin datos")
    return ajustar_splits(sorted(por_dia.items()))
