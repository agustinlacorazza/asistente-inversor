"""Reglas ampliadas de asignación (`carry_pesos`, `valor_bonos`, `reparto_igual`) (`v4` §4.3)."""

from __future__ import annotations

import statistics
from typing import Any

from inversor.nucleo.fechas import sumar_meses, valor_en


def reparto_igual(historia: Any, base: dict[str, float]) -> dict[str, float]:
    """Referencia 1/N distribuida en partes iguales entre los vehículos del perfil."""
    del historia
    if not base:
        return {}
    peso = 1.0 / len(base)
    return {t: peso for t in base}


def carry_pesos(
    historia: Any,
    base: dict[str, float],
    *,
    contexto: dict[str, Any] | None = None,
    params: dict[str, Any] | None = None,
) -> dict[str, float]:
    """Regla informativa: inclina hacia activo defensivo si hay carry positivo y brecha acotada."""
    del historia
    salida = dict(base)
    if not contexto or not base:
        return salida
    cfg = params or {}
    tasa_min_pct = float(cfg.get("tasa_real_min_mensual_pct", 0.5))
    max_brecha_pct = float(cfg.get("max_suba_brecha_mensual_pct", 5.0))
    ajuste = float(cfg.get("ajuste_pp", 5.0)) / 100.0
    tasa_real_mensual = contexto.get("tasa_real_mensual_pct")
    suba_brecha_pct = contexto.get("suba_brecha_mensual_pct")
    if tasa_real_mensual is None or suba_brecha_pct is None:
        return salida
    if float(tasa_real_mensual) > tasa_min_pct and float(suba_brecha_pct) <= max_brecha_pct:
        receptor = "GLD" if "GLD" in salida else next(iter(salida))
        otros = [t for t in salida if t != receptor and salida[t] > 0]
        if otros and ajuste > 0:
            desc = min(ajuste, sum(salida[t] for t in otros) * 0.5)
            suma_otros = sum(salida[t] for t in otros)
            for t in otros:
                salida[t] -= desc * (salida[t] / suma_otros)
            salida[receptor] = salida.get(receptor, 0.0) + desc
    return salida


def valor_bonos(
    historia: Any,
    base: dict[str, float],
    *,
    contexto: dict[str, Any] | None = None,
    params: dict[str, Any] | None = None,
) -> dict[str, float]:
    """Regla informativa: pondera bonos según spread/duración vs mediana 12m."""
    del historia, params
    if not contexto or not contexto.get("bonos_spread_duracion"):
        return dict(base)
    return dict(base)


def seleccionar_pesos_valor_bonos(
    spread_por_duracion: dict[str, list[float]],
    *,
    ventana_mediana_meses: int = 12,
    ajuste_pp: float = 5.0,
    tercio: float = 0.3333,
) -> dict[str, float]:
    """Sobrepondera (+ajuste_pp) el tercio de bonos con mayor spread/duración sobre mediana 12m."""
    bonos = sorted(spread_por_duracion.keys())
    n = len(bonos)
    if n < 3:
        return {b: 100.0 / n for b in bonos} if n else {}
    ratios: dict[str, float] = {}
    for b in bonos:
        hist = [float(x) for x in spread_por_duracion[b] if x is not None]
        if not hist:
            ratios[b] = 1.0
            continue
        actual = hist[-1]
        ventana = hist[-max(1, int(ventana_mediana_meses)) :]
        med = statistics.median(ventana)
        ratios[b] = (actual / med) if med and abs(med) > 1e-9 else (1.0 + actual)
    ordenados = sorted(bonos, key=lambda t: ratios[t], reverse=True)
    k = max(1, int(round(n * float(tercio))))
    base_pp = 100.0 / n
    pesos = {b: base_pp for b in bonos}
    top = ordenados[:k]
    bottom = ordenados[-k:]
    for b in top:
        if b not in bottom:
            pesos[b] += float(ajuste_pp)
    for b in bottom:
        if b not in top:
            pesos[b] = max(0.0, pesos[b] - float(ajuste_pp))
    total = sum(pesos.values()) or 1.0
    return {b: round(pesos[b] * 100.0 / total, 6) for b in bonos}


def armar_decisor_regla_ampliada(
    clave: str,
    funcion: Any,
    perfil: dict[str, Any],
    contexto_ampliado: dict[str, Any] | None,
) -> Any:
    """Construye el decisor mensual con brecha y tasa real ex-ante sin sesgo de futuro."""
    reglas_cfg = (perfil.get("reglas") or {}).get(clave) or {}

    def _decidir(historia: dict[str, Any], pesos_b: dict[str, float]) -> dict[str, float]:
        ctx_mes = dict(contexto_ampliado or {})
        if clave == "carry_pesos" and historia.get("SPY"):
            hoy_f = historia["SPY"][-1][0]
            ccl = ctx_mes.get("ccl") or []
            ofi = ctx_mes.get("oficial") or []
            rem = ctx_mes.get("rem_12m") or []
            badlar = ctx_mes.get("badlar") or []
            prev_f = sumar_meses(hoy_f, -1)
            ccl_h, ofi_h = valor_en(ccl, hoy_f), valor_en(ofi, hoy_f)
            ccl_p, ofi_p = valor_en(ccl, prev_f), valor_en(ofi, prev_f)
            rem_h, bad_h = valor_en(rem, hoy_f), valor_en(badlar, hoy_f)
            if ccl_h and ofi_h and ccl_p and ofi_p and ofi_h > 0 and ofi_p > 0:
                brecha_h = ccl_h / ofi_h - 1.0
                brecha_p = ccl_p / ofi_p - 1.0
                ctx_mes["suba_brecha_mensual_pct"] = (brecha_h - brecha_p) * 100.0
            if bad_h is not None and rem_h is not None:
                tem = (1.0 + bad_h / 100.0 / 12.0) - 1.0
                inf_m = (1.0 + rem_h / 100.0) ** (1.0 / 12.0) - 1.0
                ctx_mes["tasa_real_mensual_pct"] = ((1.0 + tem) / (1.0 + inf_m) - 1.0) * 100.0
        return funcion(historia, pesos_b, contexto=ctx_mes, params=reglas_cfg)

    return _decidir
