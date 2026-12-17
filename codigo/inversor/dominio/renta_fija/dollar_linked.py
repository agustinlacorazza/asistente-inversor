"""Flujos y métricas de bonos dollar-linked ajustados por A3500 (`v4` §4.1)."""

from __future__ import annotations

from datetime import date
from typing import Any

from inversor.nucleo.fechas import valor_en

from .flujos import dias_30_360
from .indexados import AVISO_SUPUESTO_CONSTANTE
from .rendimiento import metricas_desde_pagos


def flujos_dollar_linked(
    definicion: dict[str, Any],
    fx_serie: list[tuple[date, float]],
) -> tuple[list[dict[str, Any]], str | None]:
    """Ajusta flujos por el dólar oficial (A3500); proyecta con último dato disponible."""
    flujos_def = definicion.get("flujos") or []
    if not flujos_def or not fx_serie:
        return [], None
    ultima_fecha, ultimo_fx = fx_serie[-1]
    salida: list[dict[str, Any]] = []
    supuesto_alg = False
    for f in flujos_def:
        d = date.fromisoformat(str(f["fecha"]))
        es_sup = d > ultima_fecha
        supuesto_alg = supuesto_alg or es_sup
        fx = float(ultimo_fx if es_sup else (valor_en(fx_serie, d) or ultimo_fx))
        int_usd = float(f.get("interes_pct") or 0.0)
        amort_usd = float(f.get("amortizacion_pct") or 0.0)
        salida.append(
            {
                "fecha": d,
                "interes_usd": int_usd,
                "capital_usd": amort_usd,
                "interes_ars": round(int_usd * fx, 4),
                "capital_ars": round(amort_usd * fx, 4),
                "monto_ars": round((int_usd + amort_usd) * fx, 4),
                "fx_usado": fx,
                "supuesto": es_sup,
            }
        )
    return salida, AVISO_SUPUESTO_CONSTANTE if supuesto_alg else None


def analizar_dollar_linked(
    ticker: str,
    definicion: dict[str, Any],
    precio_ars: float,
    liq: date,
    fx_serie: list[tuple[date, float]],
) -> dict[str, Any]:
    """TIR en dólares, duración, convexidad y paridad sobre capital ajustado por A3500."""
    fl, aviso = flujos_dollar_linked(definicion, fx_serie)
    futuros = [it for it in fl if it["fecha"] > liq]
    if not futuros or precio_ars <= 0 or not fx_serie:
        return {"ticker": ticker, "estado": "sin_cronograma", "flujos": []}
    fx_spot = float(valor_en(fx_serie, liq) or fx_serie[-1][1])
    if fx_spot <= 0:
        return {"ticker": ticker, "estado": "sin_cronograma", "flujos": []}
    precio_usd = precio_ars / fx_spot
    pagos_usd = [(dias_30_360(liq, it["fecha"]) / 360.0, it["interes_usd"] + it["capital_usd"]) for it in futuros]
    residual_usd = sum(it["capital_usd"] for it in futuros) or 100.0
    m = metricas_desde_pagos(pagos_usd, precio_usd, residual_usd)
    vt_ars = residual_usd * fx_spot
    return {
        "ticker": ticker,
        "estado": "analizado",
        **m,
        "valor_tecnico": vt_ars,
        "paridad": precio_ars / vt_ars if vt_ars > 0 else None,
        "proximo_pago": futuros[0]["fecha"].isoformat(),
        "proximo_monto": futuros[0]["monto_ars"],
        "aviso": aviso,
        "flujos": [{**it, "fecha": it["fecha"].isoformat()} for it in fl],
    }
