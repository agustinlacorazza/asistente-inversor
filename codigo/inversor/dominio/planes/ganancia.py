"""Ganancia esperada del aporte, en pesos y por encima de la inflación (G24, sección D del diseño).

Puro, sin E/S. Todo rendimiento es **real**: en pesos argentinos y descontada la inflación esperada del plazo del plan.
La cifra es del **aporte** y usa los pesos de lo que realmente se compra (OG-1), no los pesos objetivo del plan.

Redondeo: `Decimal` con mitad al par; las fracciones (floats) entran con 8 decimales; ganancia, rango y equivalente
nominal se calculan siempre desde la fracción sin redondear (`aporte × fracción`) y salen en pesos enteros, y un cero
nunca lleva signo (se devuelven enteros: `-0` no existe).
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation
from typing import Any

from inversor.dominio.riesgo.escenarios import CLASES
from inversor.dominio.riesgo.medidas import metricas, rendimientos

LIQUIDEZ = "LIQUIDEZ"
_UNO = Decimal(1)
_CIEN = Decimal(100)
_SEIS = Decimal("0.000001")

# Motivos de «s/d» (códigos estables; la pantalla pone el texto, acá va uno de respaldo en español).
MOTIVOS = {
    "sin_aporte": "Ingresá un aporte.",
    "sin_plan": "No hay plan generado para este plazo.",
    "sin_inflacion_esperada": "Sin inflación esperada para este plazo: no se puede medir contra la inflación.",
    "sin_escenarios": "No hay escenarios en pesos reales para este plazo.",
    "dato_no_finito": "El cálculo dio un valor que no se puede mostrar.",
    "rebalanceo_con_ventas": "Con ventas, la ganancia del aporte no se puede separar de lo que se vende.",
    "sin_pesos_de_compra": "No se pudo calcular qué se compra con este aporte.",
}


def _fraccion(x: float) -> Decimal:
    """Una fracción (`float`) como `Decimal` de 8 decimales: igual que `toFixed(8)` en TypeScript."""
    return Decimal(f"{x:.8f}")


def _pesos(valor: Decimal) -> int:
    return int(valor.quantize(_UNO, rounding=ROUND_HALF_EVEN))


def _finito(x: Any) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def evaluar_contra_inflacion(
    escenarios: Mapping[str, Any],
    pesos_pp: Sequence[float],
    real: Mapping[str, Any],
    esperado_usd: float | None = None,
    *,
    fuente: str | None = None,
) -> dict[str, Any]:
    """Espejo de `evaluarContraInflacion` (TS): el reparto medido contra la inflación, con rango p10-p90.

    `pesos_pp` va en puntos porcentuales (suma 100) en el orden de `CLASES`. En el mundo de pesos reales los escenarios
    ya están medidos contra la inflación y los percentiles son los propios. En el mundo en dólares los percentiles de
    los escenarios son en dólares y se **desplazan** `esperado_real − esperado_usd`, igual que la chance de perderle a
    la inflación, y el rango se rotula estimado."""
    fracciones = [x / 100 for x in pesos_pp]
    r = rendimientos(escenarios["R"], fracciones)
    m = metricas(r, escenarios["p"])
    indice_liquidez = CLASES.index("liquidez")
    por_clase = real.get("por_clase") or ()
    liquidez = por_clase[indice_liquidez] if len(por_clase) > indice_liquidez else None
    comunes = {
        "inflacion": real.get("inflacion"),
        "supuesto": real.get("supuesto"),
        "fuente": fuente,
        "liquidez": liquidez,
    }
    if real.get("en_pesos_reales"):
        return {
            "esperado": m["esperado"],
            "prob_perder": m["prob_perdida"],
            "p10": m["p10"],
            "p90": m["p90"],
            "rango_estimado": False,
            "en_pesos_reales": True,
            **comunes,
        }
    esperado = sum(fracciones[k] * por_clase[k] for k in range(len(fracciones)))
    usd = m["esperado"] if esperado_usd is None else esperado_usd
    desplazamiento = esperado - usd
    perder = sum(p for ri, p in zip(r, escenarios["p"], strict=True) if ri - usd + esperado < 0)
    return {
        "esperado": esperado,
        "prob_perder": perder,
        "p10": m["p10"] + desplazamiento,
        "p90": m["p90"] + desplazamiento,
        "rango_estimado": True,
        "en_pesos_reales": False,
        **comunes,
    }


def pesos_de_compra(
    items: Sequence[Mapping[str, Any]],
    filas: Sequence[Mapping[str, Any]],
    aporte: Decimal | float | int | str,
) -> tuple[list[float] | None, str | None]:
    """Reparto por clase (puntos porcentuales, orden de `CLASES`) de lo que **realmente se compra** (OG-1).

    La liquidez es el residual: lo no invertido (sobrante por unidades, plata sin precio y costos) queda en liquidez.
    Con ventas en la lista la cifra del aporte no se puede separar: `None` y motivo."""
    aporte_dec = Decimal(str(aporte))
    if aporte_dec <= 0:
        return None, "sin_aporte"
    clase_de_tk = {str(f["ticker"]): ("liquidez" if f["ticker"] == LIQUIDEZ else str(f["clase"])) for f in filas}
    invertido: dict[str, Decimal] = {}
    for it in items:
        monto = abs(Decimal(str(it["monto"])))
        if monto <= 0:
            continue
        if str(it.get("lado") or "compra") == "venta":
            return None, "rebalanceo_con_ventas"
        tk = str(it["ticker"])
        if tk == LIQUIDEZ:
            continue
        clase = clase_de_tk.get(tk)
        if clase is None:
            return None, "sin_pesos_de_compra"
        invertido[clase] = invertido.get(clase, Decimal(0)) + monto
    pesos = {c: (m / aporte_dec * _CIEN).quantize(_SEIS, rounding=ROUND_HALF_EVEN) for c, m in invertido.items()}
    pesos.pop("liquidez", None)
    resto = _CIEN - sum(pesos.values(), Decimal(0))
    if resto < 0:
        return None, "sin_pesos_de_compra"
    pesos["liquidez"] = resto
    return [float(pesos.get(c, Decimal(0))) for c in CLASES], None


def _sd(motivo: str, aporte: str | None = None, plazo: int | None = None) -> dict[str, Any]:
    return {
        "estado": "sd",
        "motivo": motivo,
        "motivo_texto": MOTIVOS[motivo],
        "aporte_ars": aporte,
        "plazo_meses": plazo,
    }


def ganancia_esperada(
    aporte: Decimal | float | int | str | None,
    contra: Mapping[str, Any] | None,
    *,
    plazo_meses: int | None,
    justificado: bool = True,
    motivo_sd: str | None = None,
    fecha_paquete: str | None = None,
) -> dict[str, Any]:
    """La tarjeta «Ganancia esperada»: titular, rango del 80 %, equivalente nominal y lo que suma sobre la liquidez.

    `contra` es `evaluar_contra_inflacion` con los pesos **de la compra**; `None` si no se pudo. `motivo_sd` es el
    motivo cuando `contra` es `None` por otra cosa que la falta de escenarios (por ejemplo, ventas)."""
    try:
        aporte_dec = Decimal(str(aporte)) if aporte is not None and str(aporte).strip() != "" else Decimal(0)
    except InvalidOperation:
        aporte_dec = Decimal(0)
    texto_aporte = f"{aporte_dec:.2f}"
    if aporte_dec <= 0:
        return _sd("sin_aporte", None, plazo_meses)
    if contra is None:
        return _sd(motivo_sd or ("sin_plan" if plazo_meses is None else "sin_escenarios"), texto_aporte, plazo_meses)
    inflacion = contra.get("inflacion")
    # Ausente (`None`) es «s/d» de ese dato; presente pero NaN o infinito es un cálculo roto: todo «s/d».
    if not _finito(contra.get("esperado")) or any(
        v is not None and not _finito(v)
        for v in (inflacion, contra.get("p10"), contra.get("p90"), contra.get("liquidez"))
    ):
        return _sd("dato_no_finito", texto_aporte, plazo_meses)
    if not _finito(inflacion) and not contra.get("en_pesos_reales"):
        return _sd("sin_inflacion_esperada", texto_aporte, plazo_meses)  # en dólares el real depende de la inflación

    esperado = _fraccion(float(contra["esperado"]))
    ganancia = _pesos(aporte_dec * esperado)
    hay_inflacion = _finito(inflacion)
    inf = _fraccion(float(inflacion)) if hay_inflacion else None

    def nominal(x: Decimal) -> int | None:
        return _pesos(aporte_dec * ((_UNO + x) * (_UNO + inf) - _UNO)) if inf is not None else None

    p10, p90 = contra.get("p10"), contra.get("p90")
    rango_ok = _finito(p10) and _finito(p90)
    d10 = _fraccion(float(p10)) if rango_ok else None
    d90 = _fraccion(float(p90)) if rango_ok else None

    liquidez = contra.get("liquidez")
    liq = _fraccion(float(liquidez)) if _finito(liquidez) else None

    comparacion = "por_encima" if ganancia > 0 else "por_debajo" if ganancia < 0 else "igual"
    return {
        "estado": "ok",
        "motivo": None,
        "motivo_texto": None,
        "aporte_ars": texto_aporte,
        "plazo_meses": plazo_meses,
        "ganancia_ars": ganancia,
        "titulo": "ganancia" if (ganancia > 0 and justificado) else "resultado",
        "comparacion": comparacion,
        "tono": "neutral",
        "esperado": float(contra["esperado"]),
        "rango": (
            {
                "p10_ars": _pesos(aporte_dec * d10),
                "p90_ars": _pesos(aporte_dec * d90),
                "estimado": bool(contra.get("rango_estimado")),
            }
            if d10 is not None and d90 is not None
            else None
        ),
        "promedio_fuera_de_rango": bool(
            rango_ok and (float(contra["esperado"]) < p10 or float(contra["esperado"]) > p90)
        ),
        "nominal": (
            {
                "ganancia_ars": nominal(esperado),
                "p10_ars": nominal(d10) if d10 is not None else None,
                "p90_ars": nominal(d90) if d90 is not None else None,
            }
            if inf is not None
            else None
        ),
        "solo_inflacion_ars": _pesos(aporte_dec * inf) if inf is not None else None,
        "inflacion": float(inflacion) if hay_inflacion else None,
        "fuente_inflacion": contra.get("fuente"),
        "supuesto": contra.get("supuesto"),
        "liquidez": (
            {"sola_ars": _pesos(aporte_dec * liq), "reparto_suma_ars": _pesos(aporte_dec * (esperado - liq))}
            if liq is not None
            else None
        ),
        "fecha_paquete": fecha_paquete,
        "justificado": bool(justificado),
        "base_de_pesos": "compra",
    }
