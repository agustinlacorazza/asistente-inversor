"""Flujos y métricas de bonos duales (máx entre tasa fija y TAMAR) (`v4` §4.1)."""

from __future__ import annotations

from datetime import date
from typing import Any

from .flujos import dias_30_360
from .indexados import AVISO_SUPUESTO_CONSTANTE, promedio_tasa_periodo
from .rendimiento import metricas_desde_pagos


def flujos_dual(
    definicion: dict[str, Any],
    tasa_serie: list[tuple[date, float]],
) -> tuple[list[dict[str, Any]], str | None]:
    """En cada período elige `max(interes_fijo, interes_tamar)` según el prospecto."""
    flujos_def = definicion.get("flujos") or []
    tasa_cfg = definicion.get("tasa") or {}
    margen = float(tasa_cfg.get("margen") or 0.0)
    capitaliza = bool(definicion.get("capitaliza", False))
    if len(flujos_def) < 2:
        return [], None
    capital = 100.0
    salida: list[dict[str, Any]] = []
    supuesto_alg = False
    fecha_prev = date.fromisoformat(str(flujos_def[0]["fecha"]))
    for f in flujos_def[1:]:
        d = date.fromisoformat(str(f["fecha"]))
        dias = max(1, (d - fecha_prev).days)
        tna_tamar, es_sup = promedio_tasa_periodo(fecha_prev, d, tasa_serie)
        supuesto_alg = supuesto_alg or es_sup
        int_tamar = capital * ((tna_tamar + margen) / 100.0) * (dias / 365.0)
        int_fija = capital * (float(f.get("interes_pct") or 0.0) / 100.0)
        if int_tamar >= int_fija:
            tasa_aplicada = "tamar"
            interes = int_tamar
        else:
            tasa_aplicada = "fija"
            interes = int_fija
        amort = float(f.get("amortizacion_pct") or 0.0)
        if capitaliza and amort == 0.0:
            capital += interes
            pago_int = 0.0
        else:
            pago_int = interes
        monto_amort = capital if amort >= 100.0 else amort
        salida.append(
            {
                "fecha": d,
                "interes_ars": round(pago_int, 6),
                "capital_ars": round(monto_amort, 6),
                "monto_ars": round(pago_int + monto_amort, 6),
                "tasa_aplicada": tasa_aplicada,
                "supuesto": es_sup,
            }
        )
        capital = max(0.0, capital - monto_amort)
        fecha_prev = d
    return salida, AVISO_SUPUESTO_CONSTANTE if supuesto_alg else None


def analizar_dual(
    ticker: str,
    definicion: dict[str, Any],
    precio_ars: float,
    liq: date,
    tasa_serie: list[tuple[date, float]],
) -> dict[str, Any]:
    """Métricas TIR, duración, convexidad y paridad para un bono dual."""
    fl, aviso = flujos_dual(definicion, tasa_serie)
    futuros = [it for it in fl if it["fecha"] > liq]
    if not futuros or precio_ars <= 0:
        return {"ticker": ticker, "estado": "sin_cronograma", "flujos": []}
    pagos = [(dias_30_360(liq, it["fecha"]) / 360.0, it["monto_ars"]) for it in futuros]
    vt = sum(it["capital_ars"] for it in futuros) or 100.0
    m = metricas_desde_pagos(pagos, precio_ars, vt)
    return {
        "ticker": ticker,
        "estado": "analizado",
        **m,
        "valor_tecnico": vt,
        "proximo_pago": futuros[0]["fecha"].isoformat(),
        "proximo_monto": futuros[0]["monto_ars"],
        "aviso": aviso,
        "flujos": [{**it, "fecha": it["fecha"].isoformat()} for it in fl],
    }
