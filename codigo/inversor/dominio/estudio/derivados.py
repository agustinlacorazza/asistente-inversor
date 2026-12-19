"""Derivados del cuaderno. Cada uno con su fórmula; si falta un insumo devuelven `None` (s/d), nunca un valor inventado.

Todos devuelven porcentajes (12,3 = 12,3 %)."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date
from typing import Any

from inversor.dominio.estudio.estadisticas import Serie

DIAS_PAR_BREAKEVEN = 60


def valores_cercanos(a: Serie, b: Serie, *, dias: int = 5) -> tuple[float, float] | None:
    """Último valor de `a` y el de `b` más cercano a su fecha (hasta `dias` de distancia)."""
    if not a or not b:
        return None
    fa, va = a[-1]
    mejor = min(b, key=lambda p: abs((p[0] - fa).days))
    return (va, mejor[1]) if abs((mejor[0] - fa).days) <= dias else None


def tasa_real_ex_ante(tna_pct: float | None, expectativa_anual_pct: float | None) -> float | None:
    """TEA de la tasa (TNA mensualizada: (1 + TNA/12)^12 − 1) deflactada por la inflación esperada a 12 meses (REM)."""
    if tna_pct is None or expectativa_anual_pct is None:
        return None
    tea = (1 + tna_pct / 100 / 12) ** 12
    return (tea / (1 + expectativa_anual_pct / 100) - 1) * 100


def tasa_real_ex_post(tna_pct: float | None, inflacion_mensual_pct: float | None) -> float | None:
    """Rendimiento real de un mes: (1 + TNA/12) / (1 + inflación del mes) − 1."""
    if tna_pct is None or inflacion_mensual_pct is None:
        return None
    return ((1 + tna_pct / 100 / 12) / (1 + inflacion_mensual_pct / 100) - 1) * 100


def brecha_pct(libre: float | None, oficial: float | None) -> float | None:
    """Brecha cambiaria: libre / oficial − 1."""
    if libre is None or not oficial or oficial <= 0:
        return None
    return (libre / oficial - 1) * 100


def carry_usd_pct(tna_pct: float | None, dolar_hoy: float | None, dolar_hace_un_mes: float | None) -> float | None:
    """Carry de un mes en dólares: (1 + TNA/12) / (dólar hoy / dólar hace un mes) − 1."""
    if tna_pct is None or not dolar_hoy or not dolar_hace_un_mes or dolar_hace_un_mes <= 0:
        return None
    return ((1 + tna_pct / 100 / 12) / (dolar_hoy / dolar_hace_un_mes) - 1) * 100


def breakeven_pct(
    nominales: Sequence[tuple[date, float]], reales: Sequence[tuple[date, float]], *, dias: int = DIAS_PAR_BREAKEVEN
) -> float | None:
    """Inflación implícita: (1 + TEA nominal) / (1 + TIR real) − 1 con pares de vencimientos a ≤ 60 días.

    Se promedia sobre los pares que existen; sin ningún par, s/d."""
    pares = []
    for vn, tea in nominales:
        cercanos = [(abs((vr - vn).days), tir) for vr, tir in reales if abs((vr - vn).days) <= dias]
        if cercanos:
            pares.append(((1 + tea / 100) / (1 + min(cercanos)[1] / 100) - 1) * 100)
    return sum(pares) / len(pares) if pares else None


def _en_mes(serie: Serie, fecha: date) -> float | None:
    for d, v in serie:
        if (d.year, d.month) == (fecha.year, fecha.month):
            return v
    return None


def tipo_de_cambio_real_12m_pct(ccl: Serie, cpi_eeuu: Serie, ipc_arg: Serie) -> float | None:
    """Variación en 12 meses de CCL × IPC EE. UU. / IPC Argentina, a la misma fecha mensual (negativa = apreciación)."""
    if not ccl or not cpi_eeuu or not ipc_arg:
        return None
    ahora = max(d for d, _ in ipc_arg)
    antes = date(ahora.year - 1, ahora.month, 1)
    try:
        v = []
        for f in (ahora, antes):
            c = valores_cercanos([(f, 0.0)], ccl, dias=15)
            i = _en_mes(ipc_arg, f)
            u = _en_mes(cpi_eeuu, f)
            if c is None or not i or not u:
                return None
            v.append(c[1] * u / i)
    except ValueError:
        return None
    return (v[0] / v[1] - 1) * 100 if v[1] > 0 else None


def riesgo_menos_emergentes(riesgo_3m_pct: float | None, emb_3m_pct: float | None) -> float | None:
    """Riesgo país contra emergentes: variación 3 m del riesgo país + variación 3 m del precio de EMB.

    Positivo = el riesgo argentino sube mientras la deuda emergente también sube (deterioro propio)."""
    if riesgo_3m_pct is None or emb_3m_pct is None:
        return None
    return riesgo_3m_pct + emb_3m_pct


def terminos_intercambio_aprox(materias_primas_3m_pct: float | None, dolar_global_3m_pct: float | None) -> float | None:
    """Aproximación: materias primas (petróleo) frente al dólar global, ambas a 3 meses."""
    if materias_primas_3m_pct is None or dolar_global_3m_pct is None:
        return None
    return ((1 + materias_primas_3m_pct / 100) / (1 + dolar_global_3m_pct / 100) - 1) * 100


def liquidez_letras_ars(letras: Sequence[dict[str, Any]]) -> float | None:
    """Volumen en pesos que declaran las letras (suma de lo informado; sin ninguno, s/d)."""
    volumenes = [float(x["volumen"]) for x in letras if x.get("volumen")]
    return sum(volumenes) if volumenes else None
