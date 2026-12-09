"""Espera exponencial con jitter completo y respeto de `Retry-After` (`15` §7.2)."""

from __future__ import annotations

import random


def calcular_espera_s(
    *,
    intento: int,
    base_s: float = 2.0,
    tope_s: float = 60.0,
    reintentar_en_s: float | None = None,
    respetar_retry_after: bool = True,
    rng: random.Random | None = None,
) -> float:
    """Devuelve espera en segundos acotada al rango válido."""
    if respetar_retry_after and reintentar_en_s is not None and reintentar_en_s >= 0:
        return float(reintentar_en_s)
    techo = min(float(tope_s), float(base_s) * (2 ** max(0, intento - 1)))
    generador = rng if rng is not None else random
    return float(generador.uniform(0.0, techo))
