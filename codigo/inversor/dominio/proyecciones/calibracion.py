"""Calibración fuera de muestra del rango 10–90 mediante bootstrap estacionario (05 §7.3)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np

from inversor.dominio.riesgo.bootstrap import remuestrear_estacionario
from inversor.nucleo.procedencia import Procedencia


def _banda_desde_muestra(
    retornos_pasados: np.ndarray,
    horizonte: int,
    bloque_medio: float,
    semilla: int,
    caminos: int = 800,
) -> tuple[float, float]:
    sim = remuestrear_estacionario(
        retornos_pasados,
        n_meses=horizonte,
        n_caminos=caminos,
        bloque_medio=float(bloque_medio),
        semilla=semilla,
        incertidumbre_parametros=True,
    )
    acum = np.prod(1.0 + sim, axis=1) - 1.0
    return float(np.percentile(acum, 10)), float(np.percentile(acum, 90))


def _evaluar_tramo(
    retornos: np.ndarray,
    indices_inicio: range,
    horizonte: int,
    bloque_medio: float,
    semilla: int,
    caminos: int = 400,
) -> dict[str, float | int]:
    dentro = 0
    arriba = 0
    abajo = 0
    total = 0
    min_ventana = max(12, horizonte * 3)
    for t in indices_inicio:
        if t < min_ventana or t + horizonte > len(retornos):
            continue
        p10, p90 = _banda_desde_muestra(
            retornos[:t],
            horizonte=horizonte,
            bloque_medio=bloque_medio,
            semilla=semilla + t,
            caminos=caminos,
        )
        realizado = float(np.prod(1.0 + retornos[t : t + horizonte]) - 1.0)
        total += 1
        if p10 <= realizado <= p90:
            dentro += 1
        elif realizado > p90:
            arriba += 1
        else:
            abajo += 1
    cobertura = (dentro / total) if total else 0.0
    return {
        "total": total,
        "cobertura": cobertura,
        "escapes_arriba_pct": (arriba / total) if total else 0.0,
        "escapes_abajo_pct": (abajo / total) if total else 0.0,
    }


def calibrar_rangos(
    retornos_mensuales: Sequence[float],
    horizonte: int = 3,
    semilla: int = 7,
    bloques: tuple[int, ...] = (3, 6, 12),
) -> dict[str, Any]:
    """Elige el bloque en la primera mitad (cercanía a 80%) y evalúa fuera de muestra en la segunda."""
    arr = np.asarray(retornos_mensuales, dtype=np.float64)
    n = len(arr)
    minimo = max(36, 2 * max(12, horizonte * 3) + horizonte)
    if n < minimo:
        return {
            "horizonte": horizonte,
            "bloque_elegido": 6,
            "cobertura_dentro": 0.0,
            "cobertura_fuera": 0.0,
            "escapes_arriba_pct": 0.0,
            "escapes_abajo_pct": 0.0,
            "ventanas_fuera": 0,
            "estado": "no_calibrado",
            "frase": "No hay suficiente historia para calibrar este rango fuera de muestra.",
            "procedencia": Procedencia(fuente="Calibración", referencia="05 §7.3", metodo="calculado"),
        }

    mitad = n // 2
    inicio_base = max(12, horizonte * 3)
    paso = max(1, horizonte)

    mejor_bloque = bloques[0]
    mejor_res_dentro: dict[str, float | int] | None = None
    mejor_dist = float("inf")
    for b in bloques:
        res_b = _evaluar_tramo(
            arr[:mitad],
            range(inicio_base, mitad - horizonte + 1, paso),
            horizonte,
            float(b),
            semilla=semilla + b * 100,
        )
        dist = abs(float(res_b["cobertura"]) - 0.80)
        if dist < mejor_dist:
            mejor_dist = dist
            mejor_bloque = b
            mejor_res_dentro = res_b

    res_fuera = _evaluar_tramo(
        arr,
        range(mitad, n - horizonte + 1, paso),
        horizonte,
        float(mejor_bloque),
        semilla=semilla + mejor_bloque * 100 + 5000,
    )
    cob_fuera = float(res_fuera["cobertura"])
    estado = "calibrado" if 0.72 <= cob_fuera <= 0.88 else "no_calibrado"
    veces = round(cob_fuera * 10)
    return {
        "horizonte": horizonte,
        "bloque_elegido": mejor_bloque,
        "cobertura_dentro": float((mejor_res_dentro or {}).get("cobertura", 0.0)),
        "cobertura_fuera": cob_fuera,
        "escapes_arriba_pct": float(res_fuera["escapes_arriba_pct"]),
        "escapes_abajo_pct": float(res_fuera["escapes_abajo_pct"]),
        "ventanas_fuera": int(res_fuera["total"]),
        "estado": estado,
        "frase": f"En la prueba histórica, este tipo de rango contuvo el resultado real {veces} de cada 10 veces.",
        "procedencia": Procedencia(
            fuente="Calibración histórica",
            referencia=f"05 §7.3 (bloque {mejor_bloque} meses)",
            metodo="bootstrap_estacionario_fuera_de_muestra",
        ),
    }
