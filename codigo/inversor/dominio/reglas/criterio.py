"""Criterio estadístico de aprobación de reglas (bootstrap estacionario y Holm)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np

from inversor.dominio.riesgo.bootstrap import bootstrap_estacionario_indices


def p_valor_bootstrap_estacionario(
    excesos: Sequence[float],
    bloque_medio: float = 6.0,
    remuestreos: int = 5000,
    semilla: int = 7,
) -> float:
    """p-valor unilateral (H0: media <= 0) por bootstrap estacionario centrado en cero."""
    arr = np.asarray(excesos, dtype=np.float64)
    if len(arr) < 2:
        return 1.0
    media_obs = float(np.mean(arr))
    centrados = arr - media_obs
    idx = bootstrap_estacionario_indices(len(centrados), len(centrados), remuestreos, bloque_medio, semilla)
    medias_boot = np.mean(centrados[idx], axis=1)
    return float(np.mean(medias_boot >= media_obs))


def ajuste_holm(p_valores: Sequence[float], total_pruebas: int | None = None) -> list[float]:
    """Ajuste secuencial de Holm-Bonferroni considerando `total_pruebas` acumuladas."""
    if not p_valores:
        return []
    m = max(len(p_valores), int(total_pruebas or 0))
    ordenados = sorted(enumerate(p_valores), key=lambda par: par[1])
    salida = [1.0] * len(p_valores)
    acum_max = 0.0
    for rango, (idx_orig, p) in enumerate(ordenados):
        factor = max(1, m - rango)
        ajustado = min(1.0, float(p) * factor)
        acum_max = max(acum_max, ajustado)
        salida[idx_orig] = round(acum_max, 8)
    return salida


def evaluar_criterio_regla(
    *,
    excesos: Sequence[float],
    ventanas_ganadas_frac: float | None,
    minimo_ventanas_pct: float,
    caida_regla: float,
    caida_referencia: float,
    total_reglas_distintas: int = 1,
    remuestreos: int = 5000,
    semilla: int = 7,
) -> dict[str, Any]:
    """Evalúa las 4 condiciones de aprobación de `05` §6.2."""
    mitad = len(excesos) // 2
    ex_1 = float(np.mean(excesos[:mitad])) if mitad > 0 else 0.0
    ex_2 = float(np.mean(excesos[mitad:])) if len(excesos) - mitad > 0 else 0.0
    p_val = p_valor_bootstrap_estacionario(excesos, bloque_medio=6.0, remuestreos=remuestreos, semilla=semilla)
    p_holm = ajuste_holm([p_val], total_pruebas=max(1, total_reglas_distintas))[0]

    cond_ventanas = bool(ventanas_ganadas_frac is not None and ventanas_ganadas_frac * 100 >= minimo_ventanas_pct)
    cond_confianza = p_holm <= 0.05
    cond_riesgo = caida_regla >= caida_referencia - 0.05
    cond_estabilidad = ex_1 > 0.0 and ex_2 > 0.0
    aprueba = cond_ventanas and cond_confianza and cond_riesgo and cond_estabilidad
    return {
        "ventanas_ganadas_pct": None if ventanas_ganadas_frac is None else round(ventanas_ganadas_frac * 100, 4),
        "cond_ventanas": cond_ventanas,
        "p_valor": round(p_val, 8),
        "p_valor_holm": round(p_holm, 8),
        "cond_confianza": cond_confianza,
        "caida_regla_pct": round(caida_regla * 100, 4),
        "caida_referencia_pct": round(caida_referencia * 100, 4),
        "cond_riesgo": cond_riesgo,
        "exceso_primera_mitad": round(ex_1, 8),
        "exceso_segunda_mitad": round(ex_2, 8),
        "cond_estabilidad": cond_estabilidad,
        "aprueba": aprueba,
        "semilla": semilla,
    }
