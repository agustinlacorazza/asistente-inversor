"""EJEMPLO INVENTADO: paquete de planes sintético de G23 (casos del Economista, `g23_casos_economista.md` §1 y §2).

Los tickers `XB01`, `LT03`, `ACC_AR_1` y parecidos son inventados a propósito. Nada de acá es dato de mercado ni de la
persona. La liquidez usa el ticker `LIQUIDEZ` (el doc del Economista la llama CAUCION: es el mismo instrumento).
"""

from __future__ import annotations

import copy
from typing import Any

from inversor.dominio.planes import planificador as pl
from inversor.dominio.planes.calculo import evaluar
from inversor.dominio.riesgo.escenarios import CLASES

PLAZOS = ("3", "6", "12")
NIVEL = 0.95
INFLACION_MENSUAL = 0.02
P_ESC = [0.50, 0.30, 0.15, 0.05]
Z_ESC = [0.3, 0.5, -1.0, -3.0]
MONTO = 1_000_000

# rendimiento real esperado por clase (orden de CLASES) y desvío: tablas 1.2 del Economista
MU = {
    "3": [0.0090, 0.0110, 0.0060, 0.0050, 0.0150, 0.0130, 0.0100, 0.0060, -0.0010, 0.0030],
    "6": [0.0190, 0.0240, 0.0130, 0.0100, 0.0320, 0.0260, 0.0220, 0.0120, -0.0020, 0.0060],
    "12": [0.0400, 0.0500, 0.0280, 0.0200, 0.0650, 0.0550, 0.0480, 0.0220, -0.0040, 0.0120],
}
SIGMA = {
    "3": [0.05, 0.08, 0.07, 0.03, 0.18, 0.12, 0.04, 0.004, 0.03, 0.002],
    "6": [0.075, 0.12, 0.105, 0.045, 0.27, 0.18, 0.06, 0.006, 0.045, 0.003],
    "12": [0.10, 0.16, 0.14, 0.06, 0.36, 0.24, 0.08, 0.008, 0.06, 0.004],
}
# tabla 1.3: el reparto que tiene que salir de cada clave, y el riesgo aceptado (CVaR) de plazo corto
REPARTOS = {
    "largo": [35, 10, 5, 5, 0, 0, 30, 5, 0, 10],
    "moderado_3": [15, 5, 0, 5, 0, 0, 10, 20, 0, 45],
    "moderado_6": [25, 10, 0, 5, 0, 0, 20, 15, 0, 25],
    "alto_3": [20, 10, 5, 5, 0, 5, 10, 15, 0, 30],
    "alto_6": [30, 15, 10, 5, 5, 10, 10, 5, 0, 10],
}
TOPES = {"moderado_3": 0.052, "moderado_6": 0.126, "alto_3": 0.096, "alto_6": 0.256}
PLANES_CLAVES = {
    "largo": ("largo", "12"),
    "moderado_3": ("moderado", "3"),
    "moderado_6": ("moderado", "6"),
    "alto_3": ("alto", "3"),
    "alto_6": ("alto", "6"),
}
LIMITES_PLAN = {
    "moderado": {
        "renta_variable": 60,
        "argentina": 40,
        "por_instrumento": 20,
        "por_tema": 15,
        "cripto": 0,
        "acciones_ar": 0,
        "liquidez_minima": 5,
    },
    "alto": {
        "renta_variable": 90,
        "argentina": 60,
        "por_instrumento": 25,
        "por_tema": 35,
        "cripto": 5,
        "acciones_ar": 15,
        "liquidez_minima": 5,
    },
}
PROB_MAX_PCT = {"moderado": {"3": 35, "6": 30, "12": 25}, "alto": {"3": 45, "6": 40, "12": 35}}
PERFIL = {
    "es_ejemplo": True,
    "asignacion": {
        "mercado_amplio": 35,
        "tecnologia_ia": 10,
        "energia": 5,
        "refugio": 5,
        "bonos_usd": 30,
        "pesos": 15,
    },
    "vehiculos": {
        "mercado_amplio": {"SPY": 20, "VEA": 15},
        "tecnologia_ia": {"QQQ": 10},
        "energia": {"XLE": 5},
        "refugio": {"GLD": 5},
    },
    "limites": {
        "max_deuda_tesoro_ar": 35,
        "max_por_instrumento": 20,
        "max_por_tema": 15,
        "min_liquidez": 5,
        "banda_clase_pp": 10,
        "banda_instrumento_pp": 5,
        "umbral_rebalanceo_pp": 5,
    },
    "bonos": {"cantidad": 2, "duracion_maxima": 6, "al_menos_uno_ley_ny": True},
    "pesos": {"dias_minimos": 20, "dias_maximos": 200, "volumen_minimo_ars": 1_000_000_000},
}
BONOS = [
    {
        "ticker": "XB01",
        "tir": 0.08,
        "duracion": 2.0,
        "ley": "ny",
        "volumen": 5000,
        "spread": 0.030,
        "precio_ars": 90000.0,
    },
    {
        "ticker": "XB02",
        "tir": 0.09,
        "duracion": 2.8,
        "ley": "ar",
        "volumen": 5000,
        "spread": 0.036,
        "precio_ars": 95000.0,
    },
    {
        "ticker": "XB03",
        "tir": 0.10,
        "duracion": 3.6,
        "ley": "ar",
        "volumen": 5000,
        "spread": 0.060,
        "precio_ars": 100000.0,
    },
    {
        "ticker": "XB04",
        "tir": 0.12,
        "duracion": 5.5,
        "ley": "ar",
        "volumen": 5000,
        "spread": 0.100,
        "precio_ars": 110000.0,
    },
]
_LETRA = {"volumen": 2_000_000_000, "real": 0.004, "vence": "2027-06-30"}
LETRAS = [
    {"ticker": "LT03", "tem": 0.0250, "dias": 85, "precio": 140000.0, **_LETRA},
    {"ticker": "LT06", "tem": 0.0260, "dias": 170, "precio": 145000.0, **_LETRA},
    {"ticker": "LT07", "tem": 0.0275, "dias": 195, "precio": 150000.0, **_LETRA},
]
PRECIOS = {
    "SPY": 20000.0,
    "VEA": 11000.0,
    "QQQ": 55000.0,
    "XLE": 50000.0,
    "GLD": 12000.0,
    "IBIT": 40000.0,
    "ACC_AR_1": 1000.0,
    "ACC_AR_2": 2000.0,
    "ACC_AR_3": 3000.0,
    "ACC_AR_4": 4000.0,
    "XB01": 900.0,
    "XB02": 950.0,
    "XB03": 1000.0,
    "XB04": 1100.0,
    "LT03": 1400.0,
    "LT06": 1450.0,
    "LT07": 1500.0,
    "DOLARES": 1450.0,
}
_BONOS_DEL_PLAZO = {"3": ("XB01", "XB02"), "6": ("XB01", "XB03"), "12": ("XB01", "XB04")}
_LETRA_DEL_PLAZO = {"3": "LT03", "6": "LT06", "12": "LT07"}


def inflacion(h: str) -> float:
    return (1 + INFLACION_MENSUAL) ** int(h) - 1


def matriz(h: str, mu: list[float]) -> dict[str, Any]:
    """`R[s][k] = mu[k] + z[s]·σ[k]`: 4 escenarios, centrada en `mu` (Σ p·z = 0)."""
    return {
        "R": [[round(mu[k] + z * SIGMA[h][k], 6) for k in range(len(CLASES))] for z in Z_ESC],
        "p": list(P_ESC),
        "nombres": ["Suba", "Estable", "Baja", "Crisis"],
        "historicos": 0,
        "desde": None,
    }


def _dentro_de_plazo(h: str, *, sin_pesos: bool, sin_liquidez: bool) -> dict[str, list[dict[str, Any]]]:
    bonos = [{"ticker": t, "q": 0.5} for t in _BONOS_DEL_PLAZO[h]]
    dentro: dict[str, list[dict[str, Any]]] = {
        "mercado_amplio": [{"ticker": "SPY", "q": 4 / 7}, {"ticker": "VEA", "q": 3 / 7}],
        "tecnologia_ia": [{"ticker": "QQQ", "q": 1.0}],
        "energia": [{"ticker": "XLE", "q": 1.0}],
        "refugio": [{"ticker": "GLD", "q": 1.0}],
        "cripto": [{"ticker": "IBIT", "q": 1.0}],
        "acciones_ar": [{"ticker": f"ACC_AR_{i}", "q": 0.25} for i in (1, 2, 3, 4)],
        "bonos_usd": bonos,
        "pesos": [{"ticker": _LETRA_DEL_PLAZO[h], "q": 1.0}],
        "dolares": [{"ticker": "DOLARES", "q": 1.0}],
        "liquidez": [{"ticker": "LIQUIDEZ", "q": 1.0}],
    }
    if sin_pesos:
        del dentro["pesos"]
    if sin_liquidez:
        del dentro["liquidez"]
    return dentro


def _dentro_largo() -> dict[str, list[dict[str, Any]]]:
    """Los instrumentos de la asignación estratégica (los del perfil: XB01 + XB04 y la letra de 195 días)."""
    return {
        "mercado_amplio": [{"ticker": "SPY", "q": 4 / 7}, {"ticker": "VEA", "q": 3 / 7}],
        "tecnologia_ia": [{"ticker": "QQQ", "q": 1.0}],
        "energia": [{"ticker": "XLE", "q": 1.0}],
        "refugio": [{"ticker": "GLD", "q": 1.0}],
        "bonos_usd": [{"ticker": "XB01", "q": 0.5}, {"ticker": "XB04", "q": 0.5}],
        "pesos": [{"ticker": "LT07", "q": 1.0}],
        "liquidez": [{"ticker": "LIQUIDEZ", "q": 1.0}],
    }


def _como_mapa(dentro: dict[str, list[dict[str, Any]]]) -> dict[str, dict[str, float]]:
    return {c: {i["ticker"]: i["q"] for i in lista} for c, lista in dentro.items()}


def _punto(w: list[float], matriz_h: dict[str, Any]) -> dict[str, Any]:
    m = evaluar(matriz_h, w, NIVEL)
    return {"w": list(w), "esperado": m["esperado"], "cvar": m["cvar"], "prob": round(m["prob_perdida"], 6)}


def _frontera(w1: list[float], matriz_h: dict[str, Any]) -> list[dict[str, Any]]:
    """P0 = 100 % liquidez; P1 = el reparto de la tabla 1.3; P2 = P1 con 5 pp de liquidez pasados a energía."""
    p0 = [0] * (len(CLASES) - 1) + [100]
    p2 = list(w1)
    p2[CLASES.index("energia")] += 5
    p2[CLASES.index("liquidez")] -= 5
    return sorted((_punto(w, matriz_h) for w in (p0, w1, p2)), key=lambda p: p["cvar"])


def construir_paquete(
    mu: dict[str, list[float]] | None = None,
    *,
    sin_pesos: bool = False,
    sin_liquidez: bool = False,
    prob_max_pct: dict[str, dict[str, float]] | None = None,
    largo: list[float] | None = None,
) -> dict[str, Any]:
    """Paquete `ok` con las cinco claves. `mu` pisa el rendimiento esperado por plazo (y todo lo que se deriva)."""
    mu = {**MU, **(mu or {})}
    prob_max_pct = prob_max_pct or PROB_MAX_PCT
    paquete: dict[str, Any] = {
        "estado": "ok",
        "motivo": "",
        "fecha": "2026-12-18",
        "huella": "paq-g23-ejemplo",
        "version_motor": pl.VERSION_MOTOR,
        "nivel": NIVEL,
        "monto": MONTO,
        "robustez": 0.0025,
        "robustez_por_plazo": {h: 0.0025 * int(h) / 12 for h in PLAZOS},
        "liquidez_orden_pct": 5,
        "largo": list(largo if largo is not None else REPARTOS["largo"]),
        "instrumentos": {
            t: {"clase": "x", "precio": px, "unidad": "unidad", "volumen_ars": 1e12, "costo": 0.006}
            for t, px in {**PRECIOS, "LIQUIDEZ": None}.items()
        },
        "macro": {},
        "mundo": {},
        "escenarios": {},
        "escenarios_real": {},
        "esperado": {},
        "esperado_real": {},
        "dentro_de_clase": {},
        "limites": {},
        "frontera": {},
        "topes": {},
        "plan": {},
    }
    for h in PLAZOS:
        m = matriz(h, mu[h])
        paquete["escenarios"][h] = paquete["escenarios_real"][h] = m
        paquete["esperado"][h] = paquete["esperado_real"][h] = list(mu[h])
        paquete["mundo"][h] = "pesos_reales"
        paquete["macro"][h] = {
            "inflacion": inflacion(h),
            "dolar": inflacion(h),
            "dolar_neutro": inflacion(h),
            "supuesto": "el dólar acompaña a la inflación (ejemplo inventado)",
            "fuente": "REM del BCRA (ejemplo inventado)",
        }
    for clave, (nombre, h) in PLANES_CLAVES.items():
        if nombre == "largo":
            dentro = _dentro_largo()
            paquete["limites"].setdefault("largo", {})[h] = pl.limites({}, PERFIL, dentro)
            paquete["topes"].setdefault("largo", {})[h] = {
                "minimo": None,
                "maximo": None,
                "defecto": None,
                "referencia": "",
            }
            paquete["dentro_de_clase"].setdefault("largo", {})[h] = _como_mapa(dentro)
            continue
        dentro = _dentro_de_plazo(h, sin_pesos=sin_pesos, sin_liquidez=sin_liquidez)
        piso = pl.piso_de_rendimiento(mu[h], dentro)
        pct_max = prob_max_pct[nombre][h]
        paquete["limites"].setdefault(nombre, {})[h] = pl.limites(LIMITES_PLAN[nombre], PERFIL, dentro)
        paquete["dentro_de_clase"].setdefault(nombre, {})[h] = _como_mapa(dentro)
        paquete["frontera"].setdefault(nombre, {})[h] = (
            [] if sin_liquidez else _frontera(REPARTOS[clave], paquete["escenarios"][h])
        )
        paquete["topes"].setdefault(nombre, {})[h] = {
            "minimo": None,
            "maximo": TOPES[clave],
            "defecto": TOPES[clave],
            "referencia": "tope de ejemplo",
            "prob_max": pct_max / 100,
            "piso": piso,
        }
        paquete["plan"].setdefault(nombre, {})[h] = {"motivo": "", "sensibilidad": None}
    return copy.deepcopy(paquete)


def mu_negativo_3m() -> dict[str, list[float]]:
    """Caso 2: a 3 meses toda clase espera menos que la inflación (tabla de la sección 2)."""
    mu3 = list(MU["3"])
    for clase, valor in {
        "mercado_amplio": -0.0040,
        "tecnologia_ia": -0.0025,
        "energia": -0.0090,
        "refugio": -0.0015,
        "bonos_usd": -0.0060,
        "pesos": -0.0010,
        "liquidez": -0.0030,
    }.items():
        mu3[CLASES.index(clase)] = valor
    return {"3": mu3}
