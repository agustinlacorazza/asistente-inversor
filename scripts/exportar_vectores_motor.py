"""Genera y verifica los vectores de paridad Python <-> TypeScript (500 por módulo: 6 de v4 §5.3.3 + decision_plazo)."""

from __future__ import annotations

import argparse
import copy
import json
import random
import re
import sys
import tempfile
from decimal import Decimal
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ / "codigo") not in sys.path:
    sys.path.insert(0, str(RAIZ / "codigo"))

from inversor.dominio.cartera.asignacion import compras, construir_detallado  # noqa: E402
from inversor.dominio.cartera.compras_con_costos import compras_con_modo  # noqa: E402
from inversor.dominio.cartera.compras_multibroker import compras_multibroker  # noqa: E402
from inversor.dominio.cartera.decision_plazo import filas_desde_plan  # noqa: E402
from inversor.dominio.costos.calculo import costo_operacion  # noqa: E402
from inversor.dominio.planes.calculo import evaluar  # noqa: E402
from inversor.dominio.planes.ganancia import (  # noqa: E402
    evaluar_contra_inflacion,
    ganancia_esperada,
    pesos_de_compra,
)
from inversor.dominio.planes.planificador import cumple, elegir  # noqa: E402
from inversor.dominio.riesgo.escenarios import CLASES as CLASES_RIESGO  # noqa: E402

SEMILLA = 20261216
CANTIDAD_POR_MODULO = 500
DIR_VECTORES = RAIZ / "interfaz" / "src" / "motor" / "__vectores__"

_CATALOGO_SINTETICO = {
    "fuentes": {
        "byma_tarifas": {"titulo": "BYMA", "url": ""},
        "ley_iva": {"titulo": "IVA", "url": ""},
        "balanz_tarifario": {"titulo": "Balanz", "url": ""},
    },
    "mercado": {
        "derechos": {
            "acciones_ar": {"pct": "0.08", "fuente": "byma_tarifas"},
            "cedear": {"pct": "0.08", "fuente": "byma_tarifas"},
            "bonos": {"pct": "0.01", "fuente": "byma_tarifas"},
            "letras": {"pct": "0.001", "fuente": "byma_tarifas"},
        },
        "iva_pct": {"valor": "21", "fuente": "ley_iva"},
        "iva_sobre_derechos": {"valor": True, "fuente": "byma_tarifas"},
    },
    "brokers": {
        "balanz": {
            "nombre": "Balanz",
            "fuente": "balanz_tarifario",
            "planes": {
                "estandar": {
                    "acciones_ar": {
                        "comision_pct": "0.60",
                        "minimo_ars": "250.00",
                        "incluye_derechos": False,
                        "incluye_iva": False,
                    },
                    "cedear": {
                        "comision_pct": "0.60",
                        "minimo_ars": "250.00",
                        "incluye_derechos": False,
                        "incluye_iva": False,
                    },
                    "bonos": {
                        "comision_pct": "0.50",
                        "minimo_ars": "150.00",
                        "incluye_derechos": True,
                        "incluye_iva": False,
                    },
                    "letras": {
                        "comision_pct": "0.25",
                        "minimo_ars": "100.00",
                        "incluye_derechos": True,
                        "incluye_iva": True,
                    },
                    "fci": {"suscripcion_pct": "0.00", "rescate_pct": "0.50"},
                    "dolar_mep": {
                        "comision_pct": "0.70",
                        "minimo_ars": None,
                        "incluye_derechos": None,
                        "incluye_iva": None,
                    },
                }
            },
        },
        "sin_com": {
            "nombre": "SinCom",
            "fuente": "balanz_tarifario",
            "planes": {
                "estandar": {
                    "cedear": {"comision_pct": None, "minimo_ars": None, "incluye_derechos": None, "incluye_iva": None},
                    "bonos": {"comision_pct": None, "minimo_ars": None, "incluye_derechos": None, "incluye_iva": None},
                    "letras": {"comision_pct": None, "minimo_ars": None, "incluye_derechos": None, "incluye_iva": None},
                }
            },
        },
    },
}


def _perfil_base(rng: random.Random) -> dict[str, Any]:
    w_spy = rng.choice((15, 20, 25))
    w_vea = rng.choice((10, 15))
    w_qqq = rng.choice((5, 10, 15))
    w_xle = rng.choice((5, 10))
    w_gld = rng.choice((5, 10))
    restante = 100 - (w_spy + w_vea + w_qqq + w_xle + w_gld)
    w_bonos = max(10, round(restante * 0.65))
    w_pesos = max(5, 100 - (w_spy + w_vea + w_qqq + w_xle + w_gld + w_bonos))
    return {
        "asignacion": {"bonos_usd": w_bonos, "pesos": w_pesos},
        "vehiculos": {
            "mercado_amplio": {"SPY": w_spy, "VEA": w_vea},
            "tecnologia_ia": {"QQQ": w_qqq},
            "energia": {"XLE": w_xle},
            "refugio": {"GLD": w_gld},
        },
        "limites": {
            "max_deuda_tesoro_ar": rng.choice((30, 35, 40)),
            "max_por_instrumento": rng.choice((18, 20, 25)),
            "max_por_tema": rng.choice((12, 15, 20)),
            "min_liquidez": rng.choice((5, 10)),
            "banda_clase_pp": rng.choice((5, 10)),
            "banda_instrumento_pp": rng.choice((3, 5)),
            "umbral_rebalanceo_pp": rng.choice((3, 5, 8)),
        },
        "bonos": {"cantidad": 2, "duracion_maxima": 6, "al_menos_uno_ley_ny": True},
        "pesos": {"dias_minimos": 20, "dias_maximos": 200, "volumen_minimo_ars": 1_000_000_000},
    }


def _bonos_ejemplo(rng: random.Random) -> list[dict[str, Any]]:
    return [
        {
            "ticker": "GD29",
            "tir": round(rng.uniform(0.09, 0.16), 4),
            "duracion": round(rng.uniform(0.9, 2.5), 2),
            "ley": "ny",
            "volumen": rng.choice((0, 5000)),
            "spread": round(rng.uniform(0.03, 0.08), 4),
        },
        {
            "ticker": "AL30",
            "tir": round(rng.uniform(0.11, 0.19), 4),
            "duracion": round(rng.uniform(1.0, 3.0), 2),
            "ley": "local",
            "volumen": 4000,
            "spread": round(rng.uniform(0.04, 0.09), 4),
        },
        {
            "ticker": "GD35",
            "tir": round(rng.uniform(0.10, 0.15), 4),
            "duracion": round(rng.uniform(3.5, 5.5), 2),
            "ley": "ny",
            "volumen": 3000,
            "spread": round(rng.uniform(0.04, 0.08), 4),
        },
    ]


def _letras_ejemplo(rng: random.Random) -> list[dict[str, Any]]:
    if rng.random() < 0.15:
        return []
    return [
        {
            "ticker": "S30E7",
            "tem": round(rng.uniform(0.018, 0.035), 4),
            "equilibrio": round(rng.uniform(1500.0, 1900.0), 2),
            "dias": rng.randint(25, 180),
            "volumen": 2_000_000_000,
            "real": round(rng.uniform(0.001, 0.012), 4),
            "vence": "2027-01-30",
        }
    ]


def _generar_asignacion(rng: random.Random) -> list[dict[str, Any]]:
    vectores = []
    objetivos = ("SPY", "VEA", "QQQ", "XLE", "GLD", "bonos_usd", "pesos", "mercado_amplio", "INEXISTENTE")
    for _ in range(CANTIDAD_POR_MODULO):
        perfil = _perfil_base(rng)
        bonos = _bonos_ejemplo(rng)
        letras = _letras_ejemplo(rng)
        tend = (
            {tk: rng.choice((True, False)) for tk in ("SPY", "VEA", "QQQ", "XLE", "GLD")}
            if rng.random() < 0.7
            else None
        )
        ajustes = [
            {
                "objetivo": rng.choice(objetivos),
                "delta_pp": round(rng.uniform(-14.0, 14.0), 1),
                "motivo": f"Ajuste {i}",
                "grupo": "g1" if i < 2 else "",
            }
            for i in range(rng.randint(0, 4))
        ]
        filas, recortes, detalle = construir_detallado(perfil, bonos, letras, tendencias=tend, ajustes=ajustes)
        vectores.append(
            {
                "entrada": {
                    "perfil": perfil,
                    "bonos": bonos,
                    "letras": letras,
                    "tendencias": tend,
                    "ajustes": ajustes,
                },
                "salida": {
                    "filas": filas,
                    "recortes": recortes,
                    "recortesDetalle": detalle,
                },
            }
        )
    return vectores


def _generar_compras(rng: random.Random) -> list[dict[str, Any]]:
    vectores = []
    for _ in range(CANTIDAD_POR_MODULO):
        perfil = _perfil_base(rng)
        filas, _, _ = construir_detallado(perfil, _bonos_ejemplo(rng), _letras_ejemplo(rng))
        aporte = round(rng.uniform(1_000.0, 100_000_000.0), 2)
        precios = {}
        lotes = {}
        for f in filas:
            if f["ticker"] == "LIQUIDEZ":
                continue
            if rng.random() < 0.08:
                continue
            precios[f["ticker"]] = round(rng.uniform(1.05, 55000.0), 2)
            lotes[f["ticker"]] = rng.choice((1, 1, 10, 100))
        lista, sin_asig = compras(filas, aporte, precios, lotes)
        vectores.append(
            {
                "entrada": {
                    "filas": filas,
                    "aporte": f"{aporte:.2f}",
                    "precios": {k: f"{v:.2f}" for k, v in precios.items()},
                    "lotes": lotes,
                },
                "salida": {
                    "compras": [
                        {
                            "ticker": x["ticker"],
                            "cantidad": x["cantidad"],
                            "precio": f"{Decimal(str(x['precio'])):.2f}" if x["precio"] is not None else None,
                            "monto": f"{Decimal(str(x['monto'])):.2f}",
                            "nota": x["nota"],
                        }
                        for x in lista
                    ],
                    "sinAsignar": f"{Decimal(str(sin_asig)):.2f}",
                },
            }
        )
    return vectores


def _generar_rebalanceo(rng: random.Random) -> list[dict[str, Any]]:
    vectores = []
    modos = ("aislado", "rebalanceo_compra", "rebalanceo_compra_venta")
    for _ in range(CANTIDAD_POR_MODULO):
        perfil = _perfil_base(rng)
        filas, _, _ = construir_detallado(perfil, _bonos_ejemplo(rng), _letras_ejemplo(rng))
        aporte = round(rng.uniform(5_000.0, 20_000_000.0), 2)
        precios = {f["ticker"]: round(rng.uniform(50.0, 40000.0), 2) for f in filas if f["ticker"] != "LIQUIDEZ"}
        lotes = {tk: rng.choice((1, 10, 100)) for tk in precios}
        tenencias = []
        if rng.random() < 0.75:
            for tk, px in precios.items():
                if rng.random() < 0.65:
                    q = rng.randint(1, 200)
                    tenencias.append(
                        {
                            "ticker": tk,
                            "cantidad": q,
                            "valor_ars": f"{Decimal(q) * Decimal(str(px)):.2f}",
                        }
                    )
        modo = rng.choice(modos)
        broker = rng.choice((None, "balanz", "sin_com"))
        umbral = float(perfil["limites"]["umbral_rebalanceo_pp"])
        out = compras_con_modo(
            modo,
            filas,
            f"{aporte:.2f}",
            {k: f"{v:.2f}" for k, v in precios.items()},
            lotes=lotes,
            tenencias=tenencias,
            broker=broker,
            plan="estandar",
            catalogo_costos=_CATALOGO_SINTETICO,
            comisiones_propias=(),
            umbral_rebalanceo_pp=umbral,
        )
        vectores.append(
            {
                "entrada": {
                    "modo": modo,
                    "filas": filas,
                    "aporte": f"{aporte:.2f}",
                    "precios": {k: f"{v:.2f}" for k, v in precios.items()},
                    "lotes": lotes,
                    "tenencias": tenencias,
                    "broker": broker,
                    "plan": "estandar",
                    "catalogoCostos": _CATALOGO_SINTETICO,
                    "umbralRebalanceoPp": umbral,
                },
                "salida": {
                    "compras": out["compras"],
                    "liquidez": out["liquidez"],
                    "sinAsignar": out["sin_asignar"],
                    "costoTotal": out["costo_total"],
                    "avisos": out["avisos"],
                },
            }
        )
    return vectores


def _generar_costos(rng: random.Random) -> list[dict[str, Any]]:
    vectores = []
    clases = ("acciones_ar", "cedear", "bonos", "letras", "fci", "dolar_mep")
    lados = ("compra", "venta")
    brokers = ("balanz", "sin_com")
    for _ in range(CANTIDAD_POR_MODULO):
        monto = round(rng.uniform(0.0, 25_000_000.0), 2)
        broker = rng.choice(brokers)
        clase = rng.choice(clases)
        lado = rng.choice(lados)
        propias = []
        if rng.random() < 0.25:
            propias.append(
                {
                    "broker": broker,
                    "plan": "estandar",
                    "clase": clase,
                    "campo": "comision_pct",
                    "valor": round(rng.uniform(0.05, 1.5), 2),
                }
            )
        desg = costo_operacion(
            Decimal(f"{monto:.2f}"),
            broker,
            "estandar",
            clase,
            lado,
            _CATALOGO_SINTETICO,
            comisiones_propias=propias,
        )
        vectores.append(
            {
                "entrada": {
                    "montoArs": f"{monto:.2f}",
                    "broker": broker,
                    "plan": "estandar",
                    "clase": clase,
                    "lado": lado,
                    "catalogo": _CATALOGO_SINTETICO,
                    "comisionesPropias": propias,
                },
                "salida": {
                    "totalArs": f"{desg.total_ars:.2f}" if desg.total_ars is not None else None,
                    "comisionArs": f"{desg.comision.valor_ars:.2f}" if desg.comision.valor_ars is not None else None,
                    "derechosArs": f"{desg.derechos.valor_ars:.2f}" if desg.derechos.valor_ars is not None else None,
                    "ivaArs": f"{desg.iva.valor_ars:.2f}" if desg.iva.valor_ars is not None else None,
                    "minimoActuo": desg.minimo_actuo,
                    "incierto": desg.incierto,
                },
            }
        )
    return vectores


def _generar_riesgo(rng: random.Random) -> list[dict[str, Any]]:
    vectores = []
    n_clases = len(CLASES_RIESGO)
    for _ in range(CANTIDAD_POR_MODULO):
        n_esc = rng.randint(20, 80)
        R = [[round(rng.uniform(-0.25, 0.35), 5) for _ in range(n_clases)] for _ in range(n_esc)]
        pesos_raw = [rng.uniform(0.1, 2.0) for _ in range(n_esc)]
        suma_p = sum(pesos_raw)
        p = [x / suma_p for x in pesos_raw]
        p[-1] += 1.0 - sum(p)
        w = [0] * n_clases
        rest = 100
        for k in range(n_clases - 1):
            if rest > 0 and k in (0, 1, 2, 3, 6, 7):
                v = rng.randint(0, min(rest, 35))
                w[k] = v
                rest -= v
        w[-1] = rest
        nivel = rng.choice((0.90, 0.95, 0.99))
        m_in = {"R": R, "p": p, "nombres": [f"Esc_{i}" for i in range(n_esc)]}
        res = evaluar(m_in, w, nivel)
        vectores.append(
            {
                "entrada": {"escenarios": m_in, "w": w, "nivel": nivel},
                "salida": {
                    "esperado": res["esperado"],
                    "var": res["var"],
                    "cvar": res["cvar"],
                    "p10": res["p10"],
                    "p50": res["p50"],
                    "p90": res["p90"],
                    "probPerdida": res["prob_perdida"],
                    "contribuciones": res["contribuciones"],
                },
            }
        )
    return vectores


def _generar_planes(rng: random.Random) -> list[dict[str, Any]]:
    vectores = []
    azar = random.Random(SEMILLA + 17)  # aparte: agregar la chance de perder no mueve los demás vectores
    azar_piso = random.Random(SEMILLA + 19)  # aparte: agregar el piso de rendimiento tampoco
    for _ in range(CANTIDAD_POR_MODULO):
        n_pts = rng.randint(0, 15)
        curva = []
        r_base = 0.01
        e_base = 0.005
        for _ in range(n_pts):
            r_base += round(rng.uniform(0.002, 0.015), 4)
            e_base += round(rng.uniform(0.001, 0.01), 4)
            w_p = [20 + len(curva), 10, 5, 5, 0, 0, 30, 15, 0, 15]
            curva.append([w_p, round(e_base, 6), round(r_base, 6), round(azar.uniform(0.2, 0.7), 4)])
        tope = round(rng.uniform(0.01, 0.14), 4)
        robustez = round(rng.uniform(0.001, 0.01), 4)
        prob_max = round(azar.uniform(0.25, 0.65), 4) if azar.random() < 0.7 else None
        piso = round(azar_piso.uniform(0.0, max(e_base, 0.01)), 4) if azar_piso.random() < 0.6 else None
        probs = {tuple(pt[0]): pt[3] for pt in curva}
        eleg = (
            elegir([(tuple(pt[0]), pt[1], pt[2]) for pt in curva], tope, robustez, prob_max, probs, piso)
            if curva
            else None
        )

        lim = {
            "max_clase": {c: 40.0 if c != "cripto" else 0.0 for c in CLASES_RIESGO},
            "renta_variable": 60.0,
            "argentina": 55.0,
            "tesoro": 40.0,
            "liquidez_minima": 5.0,
        }
        w_eval = [rng.choice((0, 10, 20, 30, 45)) for _ in CLASES_RIESGO]
        infrac = cumple(w_eval, lim)
        vectores.append(
            {
                "entrada": {
                    "curva": [{"w": pt[0], "esperado": pt[1], "cvar": pt[2], "prob": pt[3]} for pt in curva],
                    "tope": tope,
                    "robustez": robustez,
                    "probMax": prob_max,
                    "piso": piso,
                    "wCumple": w_eval,
                    "limites": lim,
                },
                "salida": {
                    "elegido": (
                        {"w": list(eleg[0]), "esperado": eleg[1], "cvar": eleg[2], "prob": probs[tuple(eleg[0])]}
                        if eleg
                        else None
                    ),
                    "infracciones": infrac,
                },
            }
        )
    return vectores


_TICKERS_DECISION = {
    "mercado_amplio": ("SPY", "VEA", "IVV"),
    "tecnologia_ia": ("QQQ", "XLK"),
    "energia": ("XLE",),
    "refugio": ("GLD", "TLT"),
    "cripto": ("IBIT",),
    "acciones_ar": ("ACC_AR_1", "ACC_AR_2", "ACC_AR_3", "ACC_AR_4"),
    "bonos_usd": ("XB01", "XB02", "XB03"),
    "pesos": ("LT03", "LT06"),
    "dolares": ("DOLARES",),
}


def _dentro_de_clase_azar(azar: random.Random) -> dict[str, dict[str, float]]:
    """Instrumentos por clase del plan con su parte `q`; a veces sin normalizar y a veces sin vehículo."""
    dentro: dict[str, dict[str, float]] = {}
    for clase, tickers in _TICKERS_DECISION.items():
        if azar.random() < 0.12:
            continue
        elegidos = azar.sample(tickers, azar.randint(1, len(tickers)))
        if len(elegidos) == 1:
            partes = [1.0]
        else:
            crudo = [azar.randint(1, 5) for _ in elegidos]
            total = sum(crudo)
            partes = [x / total for x in crudo] if azar.random() < 0.8 else [float(x) for x in crudo]
        dentro[clase] = dict(zip(elegidos, partes, strict=True))
    dentro["liquidez"] = {"LIQUIDEZ": 1.0}
    return dentro


def _pesos_clase_azar(azar: random.Random) -> list[float] | None:
    """Reparto en múltiplos de 5 con al menos 5 de liquidez; a veces refugio, a veces `None` (sin plan)."""
    if azar.random() < 0.05:
        return None
    w = [0.0] * len(CLASES_RIESGO)
    resto = 95
    for k in azar.sample(range(len(CLASES_RIESGO) - 1), azar.randint(1, 6)):
        v = azar.randrange(0, min(resto, 40) + 1, 5)
        w[k] = float(v)
        resto -= v
    w[-1] = float(100 - sum(w[:-1]))
    return w


def _generar_decision_plazo() -> list[dict[str, Any]]:
    """Lo que compra «Decidir hoy» en las claves de plazo a partir de `pesos_clase` + `dentro_de_clase` (G23, O5)."""
    azar = random.Random(SEMILLA + 23)  # aparte: no mueve los demás vectores
    claves = ("moderado_3", "moderado_6", "alto_3", "alto_6")
    objetivos_extra = ("INEXISTENTE", "liquidez")
    vectores = []
    for _ in range(CANTIDAD_POR_MODULO):
        dentro = _dentro_de_clase_azar(azar)
        plan = {
            "clave": azar.choice(claves),
            "pesos_clase": _pesos_clase_azar(azar),
            "dentro_de_clase": dentro,
            "justificado": azar.random() < 0.8,
        }
        limites = {
            "max_deuda_tesoro_ar": azar.choice((30, 35, 40)),
            "max_por_instrumento": azar.choice((18, 20, 25)),
            "max_por_tema": azar.choice((12, 15, 20)),
            "min_liquidez": azar.choice((5, 10)),
            "banda_clase_pp": azar.choice((5, 10)),
            "banda_instrumento_pp": azar.choice((3, 5)),
        }
        posibles = [t for c, partes in dentro.items() if c != "liquidez" for t in partes]
        posibles += [c for c in dentro if c != "liquidez"] + list(objetivos_extra)
        ajustes = [
            {
                "objetivo": azar.choice(posibles),
                "delta_pp": round(azar.uniform(-14.0, 14.0), 1),
                "motivo": f"Ajuste {i}",
                "grupo": "g1" if i < 2 else "",
            }
            for i in range(azar.randint(0, 4))
        ]
        filas, recortes, detalle = filas_desde_plan(plan, {"limites": limites}, ajustes)
        por_clase: dict[str, float] = {}
        for f in filas:
            clase = "liquidez" if f["ticker"] == "LIQUIDEZ" else f["clase"]
            por_clase[clase] = por_clase.get(clase, 0.0) + f["peso"]
        vectores.append(
            {
                "entrada": {"plan": plan, "limites": limites, "ajustes": ajustes},
                "salida": {
                    "filas": filas,
                    "recortes": recortes,
                    "recortesDetalle": detalle,
                    "pesosPorClase": [round(por_clase.get(c, 0.0), 2) for c in CLASES_RIESGO],
                },
            }
        )
    return vectores


def _generar_caso_economista() -> dict[str, Any]:
    """`ctx.planes` del paquete inventado de G23 (casos del Economista, `g23_casos_economista.md` §1 y §2) y lo que
    tiene que comprar «Decidir hoy» en cada clave: sirve de ejemplo trabajado para el motor TypeScript."""
    from inversor.aplicacion.contexto_decision import _armar_planes_contexto  # noqa: PLC0415
    from tests.datos_sinteticos import paquete_g23 as g  # noqa: PLC0415

    def planes_de(paquete: dict[str, Any]) -> dict[str, Any]:
        return _armar_planes_contexto(paquete, g.PERFIL, g.BONOS, g.LETRAS, None)

    def filas_de(planes: dict[str, Any]) -> dict[str, Any]:
        return {
            clave: filas_desde_plan({**e, "clave": clave}, g.PERFIL)[0]
            for clave, e in planes.items()
            if clave != "largo"
        }

    base = planes_de(g.construir_paquete())
    refugio = planes_de(g.construir_paquete(g.mu_negativo_3m()))
    sin_caucion = planes_de(g.construir_paquete(sin_liquidez=True))
    return {
        "perfil": g.PERFIL,
        "bonos": g.BONOS,
        "letras": g.LETRAS,
        "precios": g.PRECIOS,
        "aporte": g.MONTO,
        "casos": {
            "caso1_cinco_claves": {"planes": base, "filas": filas_de(base)},
            "caso2_piso_sin_cumplir": {"planes": refugio, "filas": filas_de(refugio)},
            "caso2e_sin_caucion": {"planes": sin_caucion, "filas": filas_de(sin_caucion)},
        },
    }


def _camel(dato: Any) -> Any:
    """Las claves de los contratos de G24 viajan en camelCase (como los demás vectores); los valores no."""
    if isinstance(dato, dict):
        return {re.sub(r"_([a-z0-9])", lambda m: m.group(1).upper(), str(k)): _camel(v) for k, v in dato.items()}
    if isinstance(dato, list):
        return [_camel(v) for v in dato]
    return dato


def _generar_ganancia() -> list[dict[str, Any]]:
    """Ganancia esperada del aporte (G24, D y OG-2): `evaluar_contra_inflacion` con rango y `ganancia_esperada`."""
    azar = random.Random(SEMILLA + 24)  # aparte: no mueve los demás vectores
    n_clases = len(CLASES_RIESGO)
    vectores = []
    for _ in range(CANTIDAD_POR_MODULO):
        n_esc = azar.randint(2, 7)
        R = [[round(azar.uniform(-0.12, 0.16), 5) for _ in range(n_clases)] for _ in range(n_esc)]
        crudo = [azar.uniform(0.1, 2.0) for _ in range(n_esc)]
        p = [round(x / sum(crudo), 6) for x in crudo]
        p[-1] = round(1.0 - sum(p[:-1]), 6)
        w = _pesos_clase_azar(azar) or [0.0] * (n_clases - 1) + [100.0]
        reales = azar.random() < 0.55
        sin_inflacion = azar.random() < 0.1
        real = {
            "por_clase": [round(azar.uniform(-0.01, 0.06), 5) for _ in range(n_clases)],
            "inflacion": None if sin_inflacion else round(azar.uniform(0.01, 0.4), 6),
            "dolar": 0.05,
            "supuesto": "ejemplo inventado",
            "en_pesos_reales": reales,
        }
        aporte = (
            azar.choice(("", "0"))
            if azar.random() < 0.08
            else azar.choice((f"{azar.randrange(1, 2_000_000_000) / 100:.2f}", f"{azar.randrange(1, 5000) * 1000}"))
        )
        plazo = azar.choice((3, 6, 12))
        justificado = azar.random() < 0.8
        escenarios = {"R": R, "p": p}
        contra = evaluar_contra_inflacion(escenarios, w, real, fuente="REM del BCRA (ejemplo inventado)")
        vectores.append(
            {
                "entrada": {
                    "escenarios": escenarios,
                    "w": w,
                    "real": real,
                    "fuente": "REM del BCRA (ejemplo inventado)",
                    "aporte": aporte,
                    "plazoMeses": plazo,
                    "justificado": justificado,
                },
                "salida": {
                    "contraInflacion": _camel(contra),
                    "ganancia": _camel(ganancia_esperada(aporte, contra, plazo_meses=plazo, justificado=justificado)),
                },
            }
        )
    return vectores


def _catalogo_brokers() -> dict[str, Any]:
    """El catálogo sintético más dos brokers: uno con mínimo y derechos incluidos y otro con banderas sin confirmar."""
    cat = copy.deepcopy(_CATALOGO_SINTETICO)
    plan = cat["brokers"]["balanz"]["planes"]["estandar"]
    cat["brokers"]["barato"] = {
        "nombre": "Barato",
        "fuente": "balanz_tarifario",
        "planes": {
            "estandar": {
                "cedear": {
                    "comision_pct": "0.40",
                    "minimo_ars": "1500",
                    "incluye_derechos": True,
                    "incluye_iva": False,
                },
                "bonos": {"comision_pct": "0.40", "minimo_ars": "1500", "incluye_derechos": True, "incluye_iva": False},
                "letras": {"comision_pct": "0.15", "minimo_ars": None, "incluye_derechos": True, "incluye_iva": False},
            }
        },
    }
    cat["brokers"]["incierto"] = {
        "nombre": "Incierto",
        "fuente": "balanz_tarifario",
        "planes": {
            "estandar": {
                clase: {
                    "comision_pct": plan[clase]["comision_pct"],
                    "minimo_ars": None,
                    "incluye_derechos": None,
                    "incluye_iva": None,
                }
                for clase in ("cedear", "bonos", "letras")
            }
        },
    }
    return cat


def _generar_compras_brokers() -> list[dict[str, Any]]:
    """Una sola lista de compras, el costo en cada broker elegido y el que conviene (G24, B6, OG-3 y OG-4)."""
    azar = random.Random(SEMILLA + 25)  # aparte: no mueve los demás vectores
    catalogo = _catalogo_brokers()
    ids = ["balanz", "sin_com", "barato", "incierto"]
    modos = ("aislado", "rebalanceo_compra", "rebalanceo_compra_venta")
    vectores = []
    for _ in range(CANTIDAD_POR_MODULO):
        perfil = _perfil_base(azar)
        filas, _, _ = construir_detallado(perfil, _bonos_ejemplo(azar), _letras_ejemplo(azar))
        aporte = f"{round(azar.uniform(5_000.0, 30_000_000.0), 2):.2f}"
        precios = {
            f["ticker"]: f"{round(azar.uniform(50.0, 40000.0), 2):.2f}" for f in filas if f["ticker"] != "LIQUIDEZ"
        }
        lotes = {tk: azar.choice((1, 10, 100)) for tk in precios}
        tenencias = []
        if azar.random() < 0.6:
            for tk, px in precios.items():
                if azar.random() < 0.6:
                    q = azar.randint(1, 200)
                    tenencias.append({"ticker": tk, "cantidad": q, "valor_ars": f"{Decimal(q) * Decimal(px):.2f}"})
        modo = azar.choice(modos)
        pedido = azar.choice(([], ["todos"], azar.sample(ids + ["XYZ"], azar.randint(1, 5))))
        principal = azar.choice((None, *ids))
        propias = []
        if azar.random() < 0.3:
            propias.append(
                {
                    "broker": azar.choice(ids),
                    "plan": "estandar",
                    "clase": azar.choice(("cedear", "bonos", "letras")),
                    "campo": "comision_pct",
                    "valor": round(azar.uniform(0.05, 1.2), 2),
                    "desde": "2026-03-01",
                }
            )
        tarifario = []
        if azar.random() < 0.3:
            clase = azar.choice(("cedear", "bonos", "letras"))
            broker = azar.choice(ids)
            if azar.random() < 0.5:
                tarifario.append(
                    {
                        "broker": broker,
                        "plan": "estandar",
                        "clase": clase,
                        "campo": "comision_pct",
                        "valor": round(azar.uniform(0.1, 1.0), 2),
                        "fecha": "2026-12-19",
                    }
                )
            else:
                tarifario.append(
                    {
                        "broker": broker,
                        "plan": "estandar",
                        "clase": clase,
                        "campo": "comision_tramos",
                        "valor": azar.sample(
                            [
                                {"desde": 0, "comision_pct": "0.60"},
                                {"desde": 5_000_000, "comision_pct": "0.40"},
                                {"desde": 10_000_000, "comision_pct": "0.25"},
                            ],
                            3,
                        ),
                        "fecha": "2026-12-19",
                    }
                )
        umbral = float(perfil["limites"]["umbral_rebalanceo_pp"])
        out = compras_multibroker(
            modo,
            filas,
            aporte,
            precios,
            brokers=pedido,
            principal=principal,
            planes={},
            catalogo_costos=catalogo,
            comisiones_propias=propias,
            tarifario=tarifario,
            lotes=lotes,
            tenencias=tenencias,
            umbral_rebalanceo_pp=umbral,
        )
        pesos, motivo = pesos_de_compra(out["compras"]["compras"], filas, aporte)
        vectores.append(
            {
                "entrada": {
                    "modo": modo,
                    "filas": filas,
                    "aporte": aporte,
                    "precios": precios,
                    "lotes": lotes,
                    "tenencias": tenencias,
                    "brokers": pedido,
                    "principal": principal,
                    "planes": {},
                    "planDefecto": "estandar",
                    "catalogoCostos": catalogo,
                    "comisionesPropias": propias,
                    "tarifario": tarifario,
                    "umbralRebalanceoPp": umbral,
                },
                "salida": {**_camel(out), "pesosDeCompra": pesos, "motivoPesosDeCompra": motivo},
            }
        )
    return vectores


def _generar_caso_economista_g24() -> dict[str, Any]:
    """Los brokers del fixture del Economista (`g24_casos_economista.md` §2.1) sobre las cinco claves de plazo de G23:
    lo que tiene que dar la aprobación en Python (ganancia con los pesos de la compra, costos por broker y elegido).
    Los planes y el perfil son los de `decision_plazo_caso1.json` (`casos.caso1_cinco_claves.planes`)."""
    from inversor.aplicacion.aprobacion_decision import evaluar_y_comparar_aprobacion  # noqa: PLC0415
    from inversor.aplicacion.contexto_decision import _armar_planes_contexto  # noqa: PLC0415
    from tests.datos_sinteticos import paquete_g23 as g  # noqa: PLC0415
    from tests.datos_sinteticos.catalogo_g24 import catalogo  # noqa: PLC0415

    planes = _armar_planes_contexto(g.construir_paquete(), g.PERFIL, g.BONOS, g.LETRAS, None)
    cat = catalogo()
    ctx = {
        "perfil": g.PERFIL,
        "bonos_disponibles": g.BONOS,
        "letras_disponibles": g.LETRAS,
        "tendencias": None,
        "planes": planes,
        "precios": dict(g.PRECIOS),
        "lotes": {},
        "comisiones": {"catalogo": cat, "propias": [], "principal": "BRK_B", "planes": {}},
        "tenencias_valuadas": {"items": []},
    }
    pedidos = {"tres_brokers": ["BRK_A", "BRK_B", "BRK_S"], "todos": []}
    casos: dict[str, Any] = {}
    for nombre, brokers in pedidos.items():
        por_clave = {}
        for clave in planes:
            entrada = {
                "aporte_ars": str(g.MONTO),
                "horizonte": clave,
                "modo": "aislado",
                "ajustes": [],
                "brokers": brokers,
            }
            _, oficial = evaluar_y_comparar_aprobacion(ctx, (), entrada, {})
            por_clave[clave] = _camel(
                {
                    k: oficial[k]
                    for k in (
                        "pesos_de_compra",
                        "ganancia",
                        "brokers",
                        "costos_por_broker",
                        "broker_elegido",
                        "broker_elegido_incierto",
                        "brokers_empatados",
                        "brokers_sin_dato",
                        "brokers_modo",
                        "contra_principal",
                    )
                }
                | {"compras": oficial["compras"]}
            )
        casos[nombre] = {"brokers": brokers, "porClave": por_clave}
    return {"aporte": str(g.MONTO), "catalogoCostos": cat, "principal": "BRK_B", "casos": casos}


def _generar_derechos_supuestos_g25() -> list[dict[str, Any]]:
    """G25 (OG-5): derechos de mercado tomados del tarifario de IOL como supuesto declarado (`supuesto: true`).
    El costo sale igual que con un valor firme, pero `incierto` queda en true; el motor TS tiene que seguirlo."""
    vectores = []
    base = {
        "fuentes": {},
        "mercado": {
            "derechos": {"cedear": {"pct": "0.05"}, "letras": {"pct": "0.001"}, "bonos": {"pct": "0.01"}},
            "iva_pct": {"valor": "21"},
            "iva_sobre_derechos": {"valor": True},
        },
        "brokers": {"brk": {"nombre": "BRK", "planes": {"estandar": {}}}},
    }
    firmes = (False, True)
    for clase, comision in (("cedear", "0.5"), ("letras", "0.2"), ("bonos", "0.5")):
        for supuesto_derechos in firmes:
            for supuesto_iva in firmes:
                cat = json.loads(json.dumps(base))
                cat["mercado"]["derechos"][clase]["supuesto"] = supuesto_derechos
                cat["mercado"]["iva_sobre_derechos"]["supuesto"] = supuesto_iva
                cat["brokers"]["brk"]["planes"]["estandar"][clase] = {
                    "comision_pct": comision,
                    "minimo_ars": None,
                    "incluye_derechos": False,
                    "incluye_iva": False,
                }
                desg = costo_operacion(Decimal("100000.00"), "brk", "estandar", clase, "compra", cat)
                vectores.append(
                    {
                        "entrada": {
                            "montoArs": "100000.00",
                            "broker": "brk",
                            "plan": "estandar",
                            "clase": clase,
                            "lado": "compra",
                            "catalogo": cat,
                            "comisionesPropias": [],
                        },
                        "salida": {
                            "totalArs": f"{desg.total_ars:.2f}" if desg.total_ars is not None else None,
                            "comisionArs": f"{desg.comision.valor_ars:.2f}",
                            "derechosArs": f"{desg.derechos.valor_ars:.2f}",
                            "ivaArs": f"{desg.iva.valor_ars:.2f}",
                            "minimoActuo": desg.minimo_actuo,
                            "incierto": desg.incierto,
                        },
                    }
                )
    return vectores


def generar_todos() -> dict[str, Any]:
    rng = random.Random(SEMILLA)
    return {
        "asignacion": _generar_asignacion(rng),
        "compras": _generar_compras(rng),
        "rebalanceo": _generar_rebalanceo(rng),
        "costos": _generar_costos(rng),
        "riesgo": _generar_riesgo(rng),
        "planes": _generar_planes(rng),
        "decision_plazo": _generar_decision_plazo(),
        "decision_plazo_caso1": _generar_caso_economista(),
        "ganancia": _generar_ganancia(),
        "compras_brokers": _generar_compras_brokers(),
        "g24_caso_economista": _generar_caso_economista_g24(),
        "g25_derechos_supuestos": _generar_derechos_supuestos_g25(),
    }


def escribir_vectores(carpeta: Path, conjuntos: dict[str, Any]) -> None:
    carpeta.mkdir(parents=True, exist_ok=True)
    for nombre, data in conjuntos.items():
        (carpeta / f"{nombre}.json").write_text(
            json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")),
            encoding="utf-8",
        )


def verificar_vectores(carpeta: Path) -> bool:
    conjuntos = generar_todos()
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        escribir_vectores(tmp_dir, conjuntos)
        for nombre in conjuntos:
            esperado_ruta = carpeta / f"{nombre}.json"
            if not esperado_ruta.is_file():
                print("El motor de Python cambió: regenerá los vectores y revisá el motor TS", file=sys.stderr)
                return False
            actual = (tmp_dir / f"{nombre}.json").read_text(encoding="utf-8")
            commiteado = esperado_ruta.read_text(encoding="utf-8")
            if actual != commiteado:
                print("El motor de Python cambió: regenerá los vectores y revisá el motor TS", file=sys.stderr)
                return False
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Exporta o verifica vectores de paridad Python/TS.")
    parser.add_argument("--verificar", action="store_true", help="Verifica los vectores commiteados sin modificarlos.")
    args = parser.parse_args()
    if args.verificar:
        ok = verificar_vectores(DIR_VECTORES)
        if ok:
            print("Vectores de paridad verificados (4.500 casos: 9 módulos de 500, más los casos del Economista).")
            return 0
        return 1
    conjuntos = generar_todos()
    escribir_vectores(DIR_VECTORES, conjuntos)
    print(f"Exportados {len(conjuntos)} conjuntos de vectores en {DIR_VECTORES}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
