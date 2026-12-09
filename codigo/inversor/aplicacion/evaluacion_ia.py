"""Evaluación automática y comparativa de calidad de análisis IA (`14` §5.4)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Callable

from inversor.aplicacion import analisis_ia
from inversor.dominio.cartera.asignacion import construir
from inversor.nucleo.formato import num

SECCIONES_ESPERADAS = ("planes", "resumen", "argentina", "mundo", "que_vigilar", "costos", "propuesta")
_PROMESA_FINANCIERA = re.compile(r"(?i)\b(garantizad|rendimiento seguro|sin riesgo|ganar[áa]s)\b")


def casos_evaluacion_fijos() -> list[dict[str, Any]]:
    """Devuelve 10 fotos sintéticas fijas de mercado (solo porcentajes y métricas, cero datos personales)."""
    casos: list[dict[str, Any]] = []
    fechas = [
        "2026-01-15",
        "2026-02-15",
        "2026-03-15",
        "2026-04-15",
        "2026-05-15",
        "2026-06-15",
        "2026-07-15",
        "2026-08-15",
        "2026-09-15",
        "2026-10-15",
    ]
    for idx, fecha in enumerate(fechas):
        ccl = 1200.0 + idx * 25.0
        riesgo = 700.0 - idx * 20.0
        spy_1m = round(-0.04 + idx * 0.012, 4)
        casos.append(
            {
                "id": f"caso_{idx + 1:02d}",
                "fecha": fecha,
                "ccl": ccl,
                "tablero": {
                    "argentina": [
                        {
                            "clave": "riesgo",
                            "nombre": "Riesgo país",
                            "valor": riesgo,
                            "formato": "pb",
                            "tipo": "rel",
                            "fecha": fecha,
                            "mes": round(-0.03 + idx * 0.005, 4),
                            "anio": -0.25,
                        },
                        {
                            "clave": "ccl",
                            "nombre": "Dólar CCL",
                            "valor": ccl,
                            "formato": "pesos",
                            "tipo": "rel",
                            "fecha": fecha,
                            "mes": 0.018,
                            "anio": 0.14,
                        },
                    ],
                    "mundo": [
                        {
                            "clave": "tesoro10",
                            "nombre": "Tasa Tesoro 10a",
                            "valor": 4.15,
                            "formato": "pct100",
                            "tipo": "rel",
                            "fecha": fecha,
                            "mes": 0.002,
                            "anio": -0.004,
                        }
                    ],
                },
                "renta_variable": [
                    {
                        "ticker": "SPY",
                        "nombre": "S&P 500",
                        "r1m": spy_1m,
                        "r12m": 0.14,
                        "desde_max": -0.02,
                        "cedear": round(ccl * 28.0, 2),
                        "tendencia": "alcista" if spy_1m >= 0 else "neutral",
                    },
                    {
                        "ticker": "QQQ",
                        "nombre": "Nasdaq 100",
                        "r1m": spy_1m + 0.005,
                        "r12m": 0.18,
                        "desde_max": -0.03,
                        "cedear": round(ccl * 25.0, 2),
                        "tendencia": "alcista",
                    },
                    {
                        "ticker": "XLE",
                        "nombre": "Energía",
                        "r1m": 0.02,
                        "r12m": 0.09,
                        "desde_max": -0.05,
                        "cedear": round(ccl * 14.0, 2),
                        "tendencia": "neutral",
                    },
                    {
                        "ticker": "GLD",
                        "nombre": "Oro",
                        "r1m": 0.015,
                        "r12m": 0.21,
                        "desde_max": -0.01,
                        "cedear": round(ccl * 18.0, 2),
                        "tendencia": "alcista",
                    },
                ],
                "acciones_ar": [],
                "bonos": [
                    {
                        "ticker": "AL30",
                        "ley": "AR",
                        "tir": 0.145,
                        "duracion": 2.4,
                        "precio_ars": round(ccl * 0.62 * 100, 2),
                        "volumen": 1_000_000,
                        "spread": 0.01,
                        "vencimiento": "2030-07-09",
                    },
                    {
                        "ticker": "GD30",
                        "ley": "NY",
                        "tir": 0.135,
                        "duracion": 2.5,
                        "precio_ars": round(ccl * 0.64 * 100, 2),
                        "volumen": 1_000_000,
                        "spread": 0.01,
                        "vencimiento": "2030-07-09",
                    },
                ],
                "pesos": {
                    "letras": [
                        {
                            "ticker": "S30J6",
                            "tem": 0.026,
                            "equilibrio": round(ccl * 1.08, 2),
                            "dias": 60,
                            "precio": 95.2,
                            "volumen": 5_000_000,
                            "real": 0.015,
                        }
                    ]
                },
                "recomendacion": {
                    "aporte": 100.0,
                    "filas": [
                        {"ticker": "SPY", "clase": "mercado_amplio", "peso": 40.0, "motivo": "Base global"},
                        {"ticker": "QQQ", "clase": "tecnologia_ia", "peso": 20.0, "motivo": "Crecimiento"},
                        {"ticker": "GLD", "clase": "refugio", "peso": 10.0, "motivo": "Refugio"},
                        {"ticker": "AL30", "clase": "bonos_usd", "peso": 20.0, "motivo": "Renta fija USD"},
                        {"ticker": "S30J6", "clase": "pesos", "peso": 10.0, "motivo": "Liquidez ARS"},
                    ],
                },
                "planes": {
                    "avisos": [],
                    "validacion": {"estado": "ok"},
                    "planes": [
                        {
                            "perfil": "moderado",
                            "horizonte": 3,
                            "esperado": 0.015,
                            "p10": -0.04,
                            "p90": 0.07,
                            "cvar": -0.055,
                            "tope": 0.08,
                            "prob_perdida": 0.22,
                            "clases": {"bonos_usd": 40.0, "pesos": 60.0},
                        }
                    ],
                },
                "costos_ia": {
                    "plan_moderado_3m": {"ida_vuelta_pct": 0.8},
                    "cedear": {"ahorro_mas_barato_pct": 0.3},
                    "broker_principal": "Broker A",
                    "broker_mas_barato_cedear": "Broker B",
                },
                "backtests": {"estrategias": []},
            }
        )
    return casos


@dataclass(frozen=True)
class ResultadoCasoEvaluacion:
    caso_id: str
    ok: bool
    errores: list[str]
    quitadas_total: int
    secciones_listas: int


def controlar_analisis_automatico(analisis: dict[str, Any]) -> ResultadoCasoEvaluacion:
    """Ejecuta todos los controles automáticos sin IA de `14` §5.4 sobre un análisis generado."""
    errores: list[str] = []
    por_sec = {s["seccion"]: s for s in analisis.get("secciones", ())}
    for s in SECCIONES_ESPERADAS:
        if s not in por_sec:
            errores.append(f"Falta la sección '{s}'.")
        elif por_sec[s]["estado"] != "lista":
            errores.append(f"Sección '{s}' en estado '{por_sec[s]['estado']}'.")

    quitadas_tot = 0
    for s_nom, sec in por_sec.items():
        q_sec = int(sec.get("quitadas") or 0)
        quitadas_tot += q_sec
        if q_sec > 0:
            errores.append(f"Sección '{s_nom}' tuvo {q_sec} frases descartadas por regla de cifras.")
        cont = sec.get("contenido")
        if cont is not None:
            txt = json.dumps(cont, ensure_ascii=False)
            if "{{" in txt or "}}" in txt:
                errores.append(f"Sección '{s_nom}' conservó marcas sin reemplazar.")
            if _PROMESA_FINANCIERA.search(txt):
                errores.append(f"Sección '{s_nom}' contiene una promesa financiera prohibida.")

    variante = analisis.get("variante") or {}
    filas = variante.get("filas") or ()
    suma_pesos = sum(float(f.get("peso") or 0) for f in filas)
    if filas and not (99.0 <= suma_pesos <= 101.0):
        errores.append(f"Suma de pesos de variante fuera de rango ({num(suma_pesos, 1)}%).")

    return ResultadoCasoEvaluacion(
        caso_id=str(analisis.get("caso_id") or analisis.get("corrida_id") or "caso"),
        ok=not errores,
        errores=errores,
        quitadas_total=quitadas_tot,
        secciones_listas=sum(1 for s in por_sec.values() if s["estado"] == "lista"),
    )


def evaluar_comparativa_simulada(
    repo_factory: Callable[[], Any],
    pasarela_factory: Callable[[], Any],
    perfil: dict[str, Any],
) -> dict[str, Any]:
    """Corre los 10 casos fijos de evaluación con cliente simulado y verifica adopción (`14` §5.4)."""
    casos = casos_evaluacion_fijos()
    resultados: list[dict[str, Any]] = []
    todos_ok = True

    for i, caso in enumerate(casos, start=1):
        repo = repo_factory()
        try:
            tend = None
            base_filas, _ = construir(
                perfil,
                caso.get("bonos", ()),
                caso.get("pesos", {}).get("letras", ()),
                tend,
                [],
            )
            caso["recomendacion"]["filas"] = base_filas
            corrida_id = repo.guardar_corrida({"fecha": caso["fecha"], "estado": "ok"}, [])
            pas = pasarela_factory()
            an = analisis_ia.ejecutar(
                repo,
                corrida_id,
                caso,
                perfil,
                pas,
                log=lambda _: None,
                forzar=True,
            )
            an["caso_id"] = caso["id"]
            ctrl = controlar_analisis_automatico(an)
            if not ctrl.ok:
                todos_ok = False
            resultados.append(
                {
                    "caso": caso["id"],
                    "ok": ctrl.ok,
                    "secciones_listas": ctrl.secciones_listas,
                    "quitadas": ctrl.quitadas_total,
                    "errores": ctrl.errores,
                }
            )
        finally:
            repo.cerrar()

    return {
        "modo": "simulada",
        "casos": len(casos),
        "aprobados": sum(1 for r in resultados if r["ok"]),
        "adoptar": todos_ok,
        "detalle": resultados,
    }
