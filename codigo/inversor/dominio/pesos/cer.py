"""Bonos soberanos ajustados por CER, a partir de lo que publica ArgentinaDatos (precio, TIR, vencimiento, volumen).

La TIR de la fuente es el rendimiento real sobre CER. No se reconstruyen cronogramas a mano: si la fuente no da un
dato usable, el bono no entra. Se descarta lo que no se puede usar sin inventar nada:

- los vencidos y los que no traen precio, TIR o vencimiento;
- la TIR igual a cero (la fuente la usa para «sin dato»);
- la TIR fuera de lo plausible para un rendimiento real: una tasa nominal de letra (27,9 % en una letra CER corta)
  no es real, y usarla inflaría el rendimiento.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from inversor.nucleo.fechas import a_fecha

TIR_REAL_MINIMA = -0.05
TIR_REAL_MAXIMA = 0.25


def bonos_cer_desde_datos(hoy: date, foto: dict[str, Any] | None) -> list[dict[str, Any]]:
    """[{ticker, vence, dias, tir_real, precio, volumen}] ordenados por vencimiento; `volumen` en pesos."""
    salida = []
    for b in (foto or {}).get("bonos", []):
        precio, tir, vence = b.get("precioArs"), b.get("tirPorcentaje"), b.get("fechaVencimiento")
        if not precio or not tir or not vence:
            continue
        dias = (a_fecha(vence) - hoy).days
        tir_real = tir / 100
        if dias <= 0 or not TIR_REAL_MINIMA <= tir_real <= TIR_REAL_MAXIMA:
            continue
        salida.append(
            {
                "ticker": b["ticker"],
                "vence": vence,
                "dias": dias,
                "tir_real": tir_real,
                "precio": precio,
                "volumen": (b.get("volumen") or 0) * precio / 100,
            }
        )
    return sorted(salida, key=lambda x: x["dias"])


def instrumento_cer(bono: dict[str, Any], q: float, inflacion_mensual: float) -> dict[str, Any]:
    """Un bono CER con la misma interfaz que una letra. Su tasa nominal equivalente es la real que publica la
    fuente más la inflación esperada: lo que queda sobre la inflación es la tasa real."""
    inflacion_anual = (1 + inflacion_mensual) ** 12 - 1
    tea = (1 + bono["tir_real"]) * (1 + inflacion_anual) - 1
    return {
        "ticker": bono["ticker"],
        "q": q,
        "unidad": "nominal",
        "precio_ars": bono["precio"] / 100,
        "volumen_ars": bono["volumen"] or None,
        "tem": (1 + tea) ** (1 / 12) - 1,
        "tea": tea,
        "dias": bono["dias"],
        "vence": bono["vence"],
        "tir_real": bono["tir_real"],
        "indexacion": "cer",
    }
