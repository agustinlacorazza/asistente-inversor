"""Medidas de una serie (variaciones, percentil, desvío, tendencia, quiebre). Puro; sin inventar si falta historia."""

from __future__ import annotations

import statistics
from datetime import date, timedelta
from typing import Any

Serie = list[tuple[date, float]]
TOLERANCIA_DIAS = 20
UMBRAL_TENDENCIA = 0.5  # desvíos del último año que tiene que recorrer la serie en 6 meses
UMBRAL_QUIEBRE = 3.0  # desvíos del cambio habitual


def _cerca(serie: Serie, fecha: date, tolerancia: int = TOLERANCIA_DIAS) -> float | None:
    """Valor más cercano a `fecha` sin pasarse de `tolerancia` días hacia ningún lado."""
    mejor: tuple[int, float] | None = None
    for d, v in serie:
        dif = abs((d - fecha).days)
        if dif <= tolerancia and (mejor is None or dif < mejor[0]):
            mejor = (dif, v)
    return None if mejor is None else mejor[1]


def _desde(serie: Serie, fecha: date) -> Serie:
    return [(d, v) for d, v in serie if d >= fecha]


def percentil(serie: Serie, anios: int) -> float | None:
    """Percentil (0–100) del último dato en la ventana de `anios`; s/d si la historia no cubre el 90 % de la ventana."""
    if not serie:
        return None
    ultimo_d, ultimo_v = serie[-1]
    ventana = _desde(serie, ultimo_d - timedelta(days=365 * anios))
    if len(ventana) < 12 or (ultimo_d - ventana[0][0]).days < 365 * anios * 0.9:
        return None
    menores = sum(1 for _, v in ventana if v <= ultimo_v)
    return 100.0 * menores / len(ventana)


def _pendiente(puntos: Serie) -> float | None:
    """Pendiente por día (mínimos cuadrados)."""
    if len(puntos) < 4:
        return None
    x0 = puntos[0][0]
    xs = [float((d - x0).days) for d, _ in puntos]
    ys = [v for _, v in puntos]
    mx, my = statistics.fmean(xs), statistics.fmean(ys)
    varx = sum((x - mx) ** 2 for x in xs)
    if varx == 0:
        return None
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True)) / varx


def tendencia_y_aceleracion(serie: Serie) -> tuple[str | None, bool | None]:
    """(`sube`/`baja`/`plana`, acelera) a partir de la pendiente de los últimos 6 meses y la de los 6 previos."""
    if len(serie) < 8:
        return None, None
    fin = serie[-1][0]
    reciente = _desde(serie, fin - timedelta(days=180))
    previa = [(d, v) for d, v in serie if fin - timedelta(days=360) <= d < fin - timedelta(days=180)]
    p = _pendiente(reciente)
    if p is None:
        return None, None
    ultimo_anio = [v for _, v in _desde(serie, fin - timedelta(days=365))]
    desvio = statistics.pstdev(ultimo_anio) if len(ultimo_anio) >= 4 else 0.0
    cambio = p * 180
    if desvio == 0 or abs(cambio) < UMBRAL_TENDENCIA * desvio:
        tendencia = "plana"
    else:
        tendencia = "sube" if cambio > 0 else "baja"
    anterior = _pendiente(previa)
    acelera = None if anterior is None else p > anterior + 0.1 * desvio / 180
    return tendencia, acelera


def _quiebre(serie: Serie) -> bool | None:
    """¿El último cambio queda fuera de 3 desvíos de los cambios habituales de los 30 datos previos?"""
    if len(serie) < 12:
        return None
    cambios = [b[1] - a[1] for a, b in zip(serie[:-1], serie[1:], strict=True)]
    habituales, ultimo = cambios[-31:-1], cambios[-1]
    desvio = statistics.pstdev(habituales)
    if desvio == 0:
        return ultimo != 0 and abs(ultimo) > abs(serie[-2][1]) * 0.02
    return abs(ultimo - statistics.fmean(habituales)) > UMBRAL_QUIEBRE * desvio


def variacion_dias(serie: Serie, dias: int, tipo: str = "nivel") -> float | None:
    """Variación del último dato contra el de hace `dias` días (± tolerancia): % para niveles, puntos para tasas."""
    if len(serie) < 2:
        return None
    fin, valor = serie[-1]
    return _variacion(valor, _cerca(serie[:-1], fin - timedelta(days=dias)), tipo)


def _variacion(nuevo: float | None, viejo: float | None, tipo: str) -> float | None:
    if nuevo is None or viejo is None:
        return None
    if tipo == "tasa":
        return nuevo - viejo
    return None if viejo == 0 else (nuevo / viejo - 1) * 100


def _compuesto(valores: list[float]) -> float:
    total = 1.0
    for v in valores:
        total *= 1 + v / 100
    return (total - 1) * 100


def estadisticas(serie: Serie, *, tipo: str) -> dict[str, Any]:
    """Medidas del cuaderno. `tipo`: `nivel` (variación %), `tasa` (variación en puntos) o `flujo_pct` (ya es una
    variación mensual: se compone). Todo lo que la historia no permite calcular queda en `None` (s/d)."""
    vacio: dict[str, Any] = {
        k: None
        for k in (
            "valor",
            "fecha",
            "mes",
            "anual",
            "tri_anualizada",
            "percentil_5a",
            "percentil_10a",
            "z_1a",
            "tendencia",
            "acelera",
            "quiebre",
        )
    }
    if not serie:
        return vacio
    serie = sorted(serie)
    fin, valor = serie[-1]
    salida = {**vacio, "valor": valor, "fecha": fin}
    if tipo == "flujo_pct":
        ult = _desde(serie, fin - timedelta(days=370))
        if len(ult) >= 12:
            salida["anual"] = _compuesto([v for _, v in ult[-12:]])
        if len(ult) >= 3:
            tri = _compuesto([v for _, v in ult[-3:]])
            salida["tri_anualizada"] = ((1 + tri / 100) ** 4 - 1) * 100
        salida["mes"] = valor
    else:
        salida["mes"] = _variacion(valor, _cerca(serie[:-1], fin - timedelta(days=30)), tipo)
        salida["anual"] = _variacion(valor, _cerca(serie[:-1], fin - timedelta(days=365)), tipo)
        tri = _variacion(valor, _cerca(serie[:-1], fin - timedelta(days=91)), "tasa" if tipo == "tasa" else "nivel")
        if tri is not None and tipo == "nivel":
            salida["tri_anualizada"] = ((1 + tri / 100) ** (365 / 91) - 1) * 100
        elif tri is not None:
            salida["tri_anualizada"] = tri * 365 / 91
    salida["percentil_5a"] = percentil(serie, 5)
    salida["percentil_10a"] = percentil(serie, 10)
    anio = [v for _, v in _desde(serie, fin - timedelta(days=365))]
    if len(anio) >= 6:
        desvio = statistics.pstdev(anio)
        salida["z_1a"] = None if desvio == 0 else (valor - statistics.fmean(anio)) / desvio
    salida["tendencia"], salida["acelera"] = tendencia_y_aceleracion(serie)
    salida["quiebre"] = _quiebre(serie) if tipo != "flujo_pct" else None
    return salida
