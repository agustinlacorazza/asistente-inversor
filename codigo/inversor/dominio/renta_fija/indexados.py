"""Flujos y métricas de bonos indexados por CER y tasas variables TAMAR/BADLAR (`v4` §4.1)."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from inversor.nucleo.fechas import valor_en

from .flujos import dias_30_360
from .rendimiento import metricas_desde_pagos

AVISO_SUPUESTO_CONSTANTE = "supuesto: índice constante"


def _restar_habiles(fecha_ref: date, habiles: int, feriados: frozenset[str] | set[str]) -> date:
    d = fecha_ref
    restantes = habiles
    while restantes > 0:
        d -= timedelta(days=1)
        if d.weekday() < 5 and f"{d:%m-%d}" not in feriados:
            restantes -= 1
    return d


def cer_rezago_10_habiles(
    fecha_objetivo: date,
    cer_serie: list[tuple[date, float]],
    feriados: frozenset[str] | set[str] | list[str] = (),
) -> tuple[float, bool]:
    """Devuelve `(CER(t - 10 hábiles), es_supuesto_constante)`."""
    if not cer_serie:
        raise ValueError("Sin serie CER cargada")
    fer_set = set(feriados)
    fecha_buscada = _restar_habiles(fecha_objetivo, 10, fer_set)
    ultima_fecha, ultimo_val = cer_serie[-1]
    if fecha_buscada > ultima_fecha:
        return float(ultimo_val), True
    val = valor_en(cer_serie, fecha_buscada)
    if val is None:
        return float(cer_serie[0][1]), True
    return float(val), False


def promedio_tasa_periodo(
    desde: date,
    hasta: date,
    tasa_serie: list[tuple[date, float]],
) -> tuple[float, bool]:
    """Promedio simple de TNA (%) observada en `[desde, hasta]`; proyecta con último dato."""
    if not tasa_serie:
        raise ValueError("Sin serie de tasa variable")
    en_tramo = [float(v) for d, v in tasa_serie if desde <= d <= hasta]
    ultima_fecha, ultimo_val = tasa_serie[-1]
    proyectado = hasta > ultima_fecha
    if en_tramo:
        if proyectado:
            en_tramo.append(float(ultimo_val))
        return sum(en_tramo) / len(en_tramo), proyectado
    val = valor_en(tasa_serie, min(hasta, ultima_fecha))
    return float(val if val is not None else ultimo_val), proyectado


def flujos_cer(
    definicion: dict[str, Any],
    cer_serie: list[tuple[date, float]],
    feriados: frozenset[str] | set[str] | list[str] = (),
) -> tuple[list[dict[str, Any]], str | None]:
    """Arma flujos nominales en ARS ajustados por CER(t - 10 hábiles) / CER_emisión."""
    cer_emision = float(definicion.get("cer_emision") or 0.0)
    flujos_def = definicion.get("flujos") or []
    if cer_emision <= 0 or not flujos_def:
        return [], None
    salida: list[dict[str, Any]] = []
    supuesto_alg = False
    for f in flujos_def:
        d = date.fromisoformat(str(f["fecha"]))
        cer_pago, es_sup = cer_rezago_10_habiles(d, cer_serie, feriados)
        supuesto_alg = supuesto_alg or es_sup
        factor = cer_pago / cer_emision
        int_base = float(f.get("interes_pct") or 0.0)
        amort_base = float(f.get("amortizacion_pct") or 0.0)
        salida.append(
            {
                "fecha": d,
                "interes_base": int_base,
                "capital_base": amort_base,
                "interes_ars": round(int_base * factor, 6),
                "capital_ars": round(amort_base * factor, 6),
                "monto_ars": round((int_base + amort_base) * factor, 6),
                "supuesto": es_sup,
            }
        )
    return salida, AVISO_SUPUESTO_CONSTANTE if supuesto_alg else None


def analizar_cer(
    ticker: str,
    definicion: dict[str, Any],
    precio_ars: float,
    liq: date,
    cer_serie: list[tuple[date, float]],
    feriados: frozenset[str] | set[str] | list[str] = (),
) -> dict[str, Any]:
    """Métricas de un bono CER (TIR real anual, duración, convexidad, paridad y valor técnico)."""
    fl, aviso = flujos_cer(definicion, cer_serie, feriados)
    if not fl or precio_ars <= 0:
        return {"ticker": ticker, "estado": "sin_cronograma", "flujos": []}
    cer_emision = float(definicion["cer_emision"])
    cer_liq, sup_liq = cer_rezago_10_habiles(liq, cer_serie, feriados)
    factor_liq = cer_liq / cer_emision
    futuros = [item for item in fl if item["fecha"] > liq]
    if not futuros:
        return {"ticker": ticker, "estado": "sin_cronograma", "flujos": []}
    pagos_reales = [
        (dias_30_360(liq, item["fecha"]) / 360.0, item["interes_base"] + item["capital_base"]) for item in futuros
    ]
    residual_real = sum(item["capital_base"] for item in futuros)
    precio_real = precio_ars / factor_liq
    m = metricas_desde_pagos(pagos_reales, precio_real, residual_real)
    vt_ars = residual_real * factor_liq
    return {
        "ticker": ticker,
        "estado": "analizado",
        "tir": m["tir"],
        "duracion": m["duracion"],
        "convexidad": m["convexidad"],
        "paridad": precio_ars / vt_ars if vt_ars > 0 else None,
        "valor_tecnico": vt_ars,
        "proximo_pago": futuros[0]["fecha"].isoformat(),
        "proximo_monto": futuros[0]["monto_ars"],
        "aviso": aviso or (AVISO_SUPUESTO_CONSTANTE if sup_liq else None),
        "flujos": [{**it, "fecha": it["fecha"].isoformat()} for it in fl],
    }


def flujos_tasa_variable(
    definicion: dict[str, Any],
    tasa_serie: list[tuple[date, float]],
) -> tuple[list[dict[str, Any]], str | None]:
    """Proyecta cupones a tasa promedio TAMAR/BADLAR + margen contractual."""
    flujos_def = definicion.get("flujos") or []
    tasa_cfg = definicion.get("tasa") or {}
    margen = float(tasa_cfg.get("margen") or 0.0)
    if len(flujos_def) < 2:
        return [], None
    residual = 100.0
    salida: list[dict[str, Any]] = []
    supuesto_alg = False
    fecha_prev = date.fromisoformat(str(flujos_def[0]["fecha"]))
    for f in flujos_def[1:]:
        d = date.fromisoformat(str(f["fecha"]))
        dias = max(1, (d - fecha_prev).days)
        tna_prom, es_sup = promedio_tasa_periodo(fecha_prev, d, tasa_serie)
        supuesto_alg = supuesto_alg or es_sup
        interes = residual * ((tna_prom + margen) / 100.0) * (dias / 365.0)
        amort = float(f.get("amortizacion_pct") or 0.0)
        salida.append(
            {
                "fecha": d,
                "interes_ars": round(interes, 6),
                "capital_ars": round(amort, 6),
                "monto_ars": round(interes + amort, 6),
                "tna_aplicada": round(tna_prom + margen, 4),
                "supuesto": es_sup,
            }
        )
        residual = max(0.0, residual - amort)
        fecha_prev = d
    return salida, AVISO_SUPUESTO_CONSTANTE if supuesto_alg else None


def analizar_tasa_variable(
    ticker: str,
    definicion: dict[str, Any],
    precio_ars: float,
    liq: date,
    tasa_serie: list[tuple[date, float]],
) -> dict[str, Any]:
    """Métricas de un bono a tasa variable TAMAR o BADLAR."""
    fl, aviso = flujos_tasa_variable(definicion, tasa_serie)
    futuros = [it for it in fl if it["fecha"] > liq]
    if not futuros or precio_ars <= 0:
        return {"ticker": ticker, "estado": "sin_cronograma", "flujos": []}
    pagos = [(dias_30_360(liq, it["fecha"]) / 360.0, it["monto_ars"]) for it in futuros]
    residual = sum(it["capital_ars"] for it in futuros) or 100.0
    m = metricas_desde_pagos(pagos, precio_ars, residual)
    return {
        "ticker": ticker,
        "estado": "analizado",
        **m,
        "valor_tecnico": residual,
        "proximo_pago": futuros[0]["fecha"].isoformat(),
        "proximo_monto": futuros[0]["monto_ars"],
        "aviso": aviso,
        "flujos": [{**it, "fecha": it["fecha"].isoformat()} for it in fl],
    }
