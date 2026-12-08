"""Riesgo de un reparto sobre escenarios con probabilidad. Misma definición que `software/web/motor.js`.

CVaR: pérdida promedio en la cola de probabilidad 1 − nivel, tomando del último escenario solo la parte que
entra (Rockafellar y Uryasev). VaR: la pérdida de ese último escenario.
"""

NIVEL = 0.95


def rendimientos(R, w):
    """r_s = Σ_k w_k · R[s][k]."""
    activas = [(k, x) for k, x in enumerate(w) if x]
    return [sum(x * fila[k] for k, x in activas) for fila in R]


def _cola(orden, p, cola):
    """[(escenario, probabilidad que aporta)] de los peores hasta completar `cola`."""
    resto, salida = cola, []
    for i in orden:
        toma = min(p[i], resto)
        salida.append((i, toma))
        resto -= toma
        if resto <= 1e-12:
            break
    return salida


def _orden(r):
    return sorted(range(len(r)), key=r.__getitem__)


def cvar(r, p, nivel=NIVEL):
    cola = 1 - nivel
    return -sum(r[i] * toma for i, toma in _cola(_orden(r), p, cola)) / cola


def _percentil(orden, r, p, q):
    acumulado = 0.0
    for i in orden:
        acumulado += p[i]
        if acumulado >= q - 1e-12:
            return r[i]
    return r[orden[-1]]


def metricas(r, p, nivel=NIVEL):
    orden, cola = _orden(r), 1 - nivel
    peores = _cola(orden, p, cola)
    return {"esperado": sum(a * b for a, b in zip(r, p)),
            "var": -r[peores[-1][0]],
            "cvar": -sum(r[i] * toma for i, toma in peores) / cola,
            "p10": _percentil(orden, r, p, 0.10), "p50": _percentil(orden, r, p, 0.50),
            "p90": _percentil(orden, r, p, 0.90),
            "prob_perdida": sum(b for a, b in zip(r, p) if a < 0),
            "peor": orden[0]}


def contribuciones(R, p, w, nivel=NIVEL):
    """Cuánto aporta cada columna al CVaR. Suman el CVaR."""
    r, cola = rendimientos(R, w), 1 - nivel
    peores = _cola(_orden(r), p, cola)
    return [-x * sum(R[i][k] * toma for i, toma in peores) / cola for k, x in enumerate(w)]
