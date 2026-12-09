"""Evaluación histórica de recomendaciones a 1, 3, 6 y 12 meses contra asignación fija (`05` §9)."""

from __future__ import annotations

from datetime import date
from typing import Any

from inversor.nucleo.fechas import sumar_meses


def _buscar_valor_cercano(serie: list[tuple[date, float]], fecha_obj: date) -> float | None:
    """Devuelve el último precio en o antes de `fecha_obj`, o None si no existe historia previa."""
    candidato: float | None = None
    for f, v in serie:
        if f <= fecha_obj:
            candidato = v
        else:
            break
    return candidato


def _retorno_ponderado(
    pesos: dict[str, float],
    series: dict[str, list[tuple[date, float]]],
    f_ini: date,
    f_fin: date,
) -> float | None:
    suma_pesos = 0.0
    retorno = 0.0
    for tk, peso in pesos.items():
        if peso <= 0 or tk not in series:
            continue
        p0 = _buscar_valor_cercano(series[tk], f_ini)
        p1 = _buscar_valor_cercano(series[tk], f_fin)
        if p0 and p1 and p0 > 0:
            suma_pesos += peso
            retorno += peso * ((p1 / p0 - 1.0) * 100.0)
    if suma_pesos <= 0:
        return None
    return retorno / suma_pesos


def calcular_resultados_recomendaciones(
    corridas: list[dict[str, Any]],
    series_por_ticker: dict[str, list[tuple[str, float]]],
    pesos_fijos_por_ticker: dict[str, float],
    fecha_referencia: date,
) -> list[dict[str, Any]]:
    """Evalúa retornos realizados a 1, 3, 6 y 12 meses de cada corrida vs asignación fija (`05` §9)."""
    series_fechadas: dict[str, list[tuple[date, float]]] = {
        tk.upper(): [(date.fromisoformat(f[:10]), float(v)) for f, v in pts if v and v > 0]
        for tk, pts in series_por_ticker.items()
    }
    resultados: list[dict[str, Any]] = []
    for c in corridas:
        fecha_base_str = str(c.get("fecha") or "")[:10]
        if not fecha_base_str:
            continue
        f_base = date.fromisoformat(fecha_base_str)
        rec = c.get("recomendacion") or {}
        filas = rec.get("filas") or []
        pesos_rec: dict[str, float] = {}
        for f in filas:
            tk = str(f.get("ticker") or "").upper()
            peso = float(f.get("peso") or 0.0)
            if tk and peso > 0 and tk != "LIQUIDEZ":
                pesos_rec[tk] = pesos_rec.get(tk, 0.0) + peso / 100.0

        horizontes: dict[str, dict[str, float | None]] = {}
        for meses in (1, 3, 6, 12):
            f_fin = sumar_meses(f_base, meses)
            clave = f"{meses}m"
            if f_fin > fecha_referencia:
                horizontes[clave] = {"recomendado_pct": None, "fija_pct": None, "diferencia_pp": None}
                continue
            r_rec = _retorno_ponderado(pesos_rec, series_fechadas, f_base, f_fin)
            r_fija = _retorno_ponderado(pesos_fijos_por_ticker, series_fechadas, f_base, f_fin)
            dif = round(r_rec - r_fija, 2) if (r_rec is not None and r_fija is not None) else None
            horizontes[clave] = {
                "recomendado_pct": round(r_rec, 2) if r_rec is not None else None,
                "fija_pct": round(r_fija, 2) if r_fija is not None else None,
                "diferencia_pp": dif,
            }

        resultados.append(
            {
                "corrida_id": int(c["id"]),
                "fecha": fecha_base_str,
                "horizontes": horizontes,
            }
        )
    return resultados
