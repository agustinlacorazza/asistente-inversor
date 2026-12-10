"""Seguimiento de señales de tesis: evaluación sin IA y sin mirar el futuro (`15/04` §5)."""

from __future__ import annotations

import hashlib
import json
import math
import statistics
from collections.abc import Mapping, Sequence
from datetime import date, timedelta
from typing import Any

from inversor.dominio.mercado.rezagos import disponible_en
from inversor.dominio.mercado.tablero import INDICADORES

VERSION_CODIGO_SEGUIMIENTO = "1"

_SERIE_REAL: dict[str, tuple[str, str]] = {
    f"{prefijo}.{clave}": (serie, tipo)
    for region, prefijo in (("argentina", "ar"), ("mundo", "mundo"))
    for clave, _nombre, serie, _formato, tipo, _mejora in INDICADORES[region]
}


def serie_real_de_clave_tesis(serie: str) -> tuple[str, str] | None:
    """Traduce `ar.riesgo`/`mundo.t10` (claves de `SenalPropuesta`) a `(serie_real, tipo)` del tablero."""
    return _SERIE_REAL.get(serie)


def version_metodo(cfg_seguimiento: Mapping[str, Any], version_codigo: str = VERSION_CODIGO_SEGUIMIENTO) -> str:
    """Huella determinista de la configuración de seguimiento + versión del código (`15/06` §2.3)."""
    serializado = json.dumps({"v": version_codigo, "cfg": cfg_seguimiento}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(serializado.encode("utf-8")).hexdigest()[:16]


def _ultimo_en(
    serie: str, puntos: Sequence[tuple[date, float]], fecha_decision: date, reglas: Mapping[str, Any], feriados
):
    disp = disponible_en(serie, puntos, fecha_decision, reglas, feriados)
    return disp[-1][1] if disp else None


def evaluar_senal(
    *,
    serie: str,
    tipo: str,
    condicion: str,
    magnitud: str,
    puntos: Sequence[tuple[date, float]],
    regla_publicacion: Mapping[str, Any],
    feriados: frozenset[date],
    fecha_tesis: date,
    plazo_dias: int,
    meses_sigma: int,
    ventanas_minimas: int,
    k: Mapping[str, float],
) -> dict[str, Any]:
    """Evalúa una señal vencida sin mirar el futuro (`15/04` §5, `15/05` S-45).

    `inicio`/`fin` usan solo datos ya publicados en la fecha correspondiente (`disponible_en`); `sigma`
    se calcula con ventanas de `plazo_dias` que terminan antes de `fecha_tesis`, sobre datos ya publicados
    en `fecha_tesis` (nunca con puntos posteriores, aunque ya existan en `puntos`).
    """
    fecha_fin = fecha_tesis + timedelta(days=plazo_dias)
    inicio = _ultimo_en(serie, puntos, fecha_tesis, regla_publicacion, feriados)
    fin = _ultimo_en(serie, puntos, fecha_fin, regla_publicacion, feriados)

    conocidos_en_tesis = disponible_en(serie, puntos, fecha_tesis, regla_publicacion, feriados)
    desde_sigma = fecha_tesis - timedelta(days=meses_sigma * 30)
    serie_sigma = [(d, v) for d, v in conocidos_en_tesis if d >= desde_sigma]
    cambios: list[float] = []
    for i, (d_fin, v_fin) in enumerate(serie_sigma):
        d_ini_obj = d_fin - timedelta(days=plazo_dias)
        v_ini = _ultimo_en(serie, serie_sigma[: i + 1], d_ini_obj, regla_publicacion, feriados)
        if v_ini is None or d_fin >= fecha_tesis:
            continue
        if tipo == "rel" and (v_ini <= 0 or v_fin <= 0):
            continue
        cambios.append(math.log(v_fin / v_ini) if tipo == "rel" else (v_fin - v_ini))
    ventanas = len(cambios)
    sigma = statistics.stdev(cambios) if ventanas >= 2 else None

    datos_invalidos = inicio is None or fin is None or (tipo == "rel" and (inicio <= 0 or fin <= 0))
    if datos_invalidos or sigma is None or ventanas < ventanas_minimas:
        return {
            "valor_inicio": inicio,
            "valor_fin": fin,
            "cambio": None,
            "sigma": sigma,
            "cambio_en_sigmas": None,
            "ventanas": ventanas,
            "resultado": "sin_datos",
        }

    cambio = math.log(fin / inicio) if tipo == "rel" else (fin - inicio)
    cambio_en_sigmas = cambio / sigma if sigma else None
    margen = float(k.get(magnitud, 0)) * sigma
    va_en_direccion = cambio > 0 if condicion == "sube" else cambio < 0
    resultado = "cumplida" if va_en_direccion and abs(cambio) >= margen else "no_cumplida"
    return {
        "valor_inicio": inicio,
        "valor_fin": fin,
        "cambio": cambio,
        "sigma": sigma,
        "cambio_en_sigmas": cambio_en_sigmas,
        "ventanas": ventanas,
        "resultado": resultado,
    }


def tablero_aciertos(evaluaciones: Sequence[Mapping[str, Any]], *, observaciones_minimas: int = 20) -> dict[str, Any]:
    """Resumen descriptivo de aciertos (`15/04` §5): no cambia rutas, pesos ni bandas."""
    medibles = [e for e in evaluaciones if e.get("resultado") in ("cumplida", "no_cumplida")]
    total_evaluadas = len(evaluaciones)
    if len(medibles) < observaciones_minimas:
        return {
            "pocas_observaciones": True,
            "total_evaluadas": total_evaluadas,
            "cumplidas": sum(1 for e in medibles if e["resultado"] == "cumplida"),
            "escenario_mas_parecido": None,
        }

    por_escenario: dict[str, list[Mapping[str, Any]]] = {}
    for e in medibles:
        por_escenario.setdefault(str(e.get("escenario")), []).append(e)

    proporciones: dict[str, float] = {}
    for esc, filas in por_escenario.items():
        if len(filas) < 2:
            continue
        cumplidas = sum(1 for f in filas if f["resultado"] == "cumplida")
        proporciones[esc] = cumplidas / len(filas)

    escenario_mas_parecido = None
    if proporciones:
        maximo = max(proporciones.values())
        ganadores = [esc for esc, p in proporciones.items() if p == maximo]
        if len(ganadores) == 1:
            escenario_mas_parecido = ganadores[0]

    return {
        "pocas_observaciones": False,
        "total_evaluadas": total_evaluadas,
        "cumplidas": sum(1 for e in medibles if e["resultado"] == "cumplida"),
        "por_escenario": {
            esc: {"evaluadas": len(f), "cumplidas": sum(1 for x in f if x["resultado"] == "cumplida")}
            for esc, f in por_escenario.items()
        },
        "escenario_mas_parecido": escenario_mas_parecido,
    }
