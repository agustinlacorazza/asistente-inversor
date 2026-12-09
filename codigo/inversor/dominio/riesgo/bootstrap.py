"""Bootstrap estacionario de Politis y Romano (1994) vectorizado con PCG64."""

from __future__ import annotations

import numpy as np


def bootstrap_estacionario_indices(
    n_hist: int,
    n_meses: int,
    n_caminos: int,
    bloque_medio: float = 6.0,
    semilla: int = 7,
) -> np.ndarray:
    """Genera matriz (n_caminos, n_meses) de índices mediante bloques geométricos circulares."""
    if n_hist <= 0 or n_meses <= 0 or n_caminos <= 0:
        return np.empty((max(0, n_caminos), max(0, n_meses)), dtype=np.int64)
    rng = np.random.Generator(np.random.PCG64(semilla))
    prob_salto = 1.0 / max(1.0, float(bloque_medio))
    inicios = rng.integers(0, n_hist, size=(n_caminos, n_meses), dtype=np.int64)
    saltos = rng.random(size=(n_caminos, n_meses)) < prob_salto
    indices = np.empty((n_caminos, n_meses), dtype=np.int64)
    indices[:, 0] = inicios[:, 0]
    for m in range(1, n_meses):
        indices[:, m] = np.where(saltos[:, m], inicios[:, m], (indices[:, m - 1] + 1) % n_hist)
    return indices


def remuestrear_estacionario(
    datos: np.ndarray,
    n_meses: int,
    n_caminos: int,
    bloque_medio: float = 6.0,
    semilla: int = 7,
    incertidumbre_parametros: bool = False,
) -> np.ndarray:
    """Remuestrea filas de `datos` (T[, K]); opcionalmente aplica desplazamiento por incertidumbre en la media."""
    arr = np.asarray(datos, dtype=np.float64)
    n_hist = arr.shape[0]
    idx = bootstrap_estacionario_indices(n_hist, n_meses, n_caminos, bloque_medio=bloque_medio, semilla=semilla)
    muestra = arr[idx]
    if incertidumbre_parametros and n_hist >= 2:
        # En cada camino se sortea la media de una muestra bootstrap independiente para reflejar error de estimación.
        idx_media = bootstrap_estacionario_indices(
            n_hist,
            n_hist,
            n_caminos,
            bloque_medio=bloque_medio,
            semilla=semilla + 1009,
        )
        medias_boot = np.mean(arr[idx_media], axis=1, keepdims=True)
        media_hist = np.mean(arr, axis=0, keepdims=True)[None, ...]
        muestra = muestra + (medias_boot - media_hist)
    return muestra
