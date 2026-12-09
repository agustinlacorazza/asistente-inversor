"""Riesgo de un reparto sobre escenarios con probabilidad (VaR y CVaR vectorizados con NumPy)."""

from __future__ import annotations

import numpy as np

NIVEL = 0.95


def rendimientos(R, w):
    """r_s = Σ_k w_k · R[s][k]."""
    matriz = np.asarray(R, dtype=np.float64)
    pesos = np.asarray(w, dtype=np.float64)
    cols = np.flatnonzero(pesos != 0.0)
    if len(cols) == 0:
        return [0.0] * len(matriz)
    acum = matriz[:, int(cols[0])] * pesos[int(cols[0])]
    for col in cols[1:]:
        acum = acum + matriz[:, int(col)] * pesos[int(col)]
    return acum.tolist()


def _pesos_cola(r_arr: np.ndarray, p_arr: np.ndarray, orden: np.ndarray, cola: float) -> tuple[np.ndarray, int]:
    """Devuelve pesos de probabilidad tomados en los peores escenarios hasta `cola` y el índice del último."""
    p_ord = p_arr[orden]
    acum = np.cumsum(p_ord)
    prev = np.concatenate(([0.0], acum[:-1]))
    tomas = np.clip(cola - prev, 0.0, p_ord)
    activos = np.flatnonzero(tomas > 1e-15)
    ultimo_idx = int(orden[int(activos[-1])]) if len(activos) else int(orden[0])
    return tomas, ultimo_idx


def cvar(r, p, nivel=NIVEL):
    r_arr = np.asarray(r, dtype=np.float64)
    p_arr = np.asarray(p, dtype=np.float64)
    orden = np.argsort(r_arr, kind="mergesort")
    cola = 1.0 - float(nivel)
    tomas, _ = _pesos_cola(r_arr, p_arr, orden, cola)
    return float(-np.sum(r_arr[orden] * tomas) / cola)


def _percentil_discreto(r_ord: np.ndarray, acum: np.ndarray, q: float) -> float:
    pos = int(np.searchsorted(acum, q - 1e-12, side="left"))
    pos = min(pos, len(r_ord) - 1)
    return float(r_ord[pos])


def metricas(r, p, nivel=NIVEL):
    r_arr = np.asarray(r, dtype=np.float64)
    p_arr = np.asarray(p, dtype=np.float64)
    orden = np.argsort(r_arr, kind="mergesort")
    r_ord = r_arr[orden]
    p_ord = p_arr[orden]
    acum = np.cumsum(p_ord)
    cola = 1.0 - float(nivel)
    tomas, ultimo_idx = _pesos_cola(r_arr, p_arr, orden, cola)
    return {
        "esperado": float(np.sum(r_arr * p_arr)),
        "var": float(-r_arr[ultimo_idx]),
        "cvar": float(-np.sum(r_ord * tomas) / cola),
        "p10": _percentil_discreto(r_ord, acum, 0.10),
        "p50": _percentil_discreto(r_ord, acum, 0.50),
        "p90": _percentil_discreto(r_ord, acum, 0.90),
        "prob_perdida": float(np.sum(p_arr[r_arr < 0])),
        "peor": int(orden[0]),
    }


def contribuciones(R, p, w, nivel=NIVEL):
    """Cuánto aporta cada columna al CVaR. Suman el CVaR."""
    matriz = np.asarray(R, dtype=np.float64)
    pesos = np.asarray(w, dtype=np.float64)
    p_arr = np.asarray(p, dtype=np.float64)
    r_arr = matriz @ pesos
    orden = np.argsort(r_arr, kind="mergesort")
    cola = 1.0 - float(nivel)
    tomas, _ = _pesos_cola(r_arr, p_arr, orden, cola)
    esperado_cola = np.sum(matriz[orden] * tomas[:, None], axis=0) / cola
    return (-pesos * esperado_cola).tolist()
