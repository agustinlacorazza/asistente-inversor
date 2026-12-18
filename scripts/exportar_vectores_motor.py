"""Genera y verifica los 3.000 vectores de paridad Python <-> TypeScript (500 x 6 módulos, v4 §5.3.3)."""

from __future__ import annotations

import argparse
import json
import random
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
from inversor.dominio.costos.calculo import costo_operacion  # noqa: E402
from inversor.dominio.planes.calculo import evaluar  # noqa: E402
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


def generar_todos() -> dict[str, list[dict[str, Any]]]:
    rng = random.Random(SEMILLA)
    return {
        "asignacion": _generar_asignacion(rng),
        "compras": _generar_compras(rng),
        "rebalanceo": _generar_rebalanceo(rng),
        "costos": _generar_costos(rng),
        "riesgo": _generar_riesgo(rng),
        "planes": _generar_planes(rng),
    }


def escribir_vectores(carpeta: Path, conjuntos: dict[str, list[dict[str, Any]]]) -> None:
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
            print("Vectores de paridad del motor verificados (3.000 casos).")
            return 0
        return 1
    conjuntos = generar_todos()
    escribir_vectores(DIR_VECTORES, conjuntos)
    print(f"Exportados {len(conjuntos)} x {CANTIDAD_POR_MODULO} vectores en {DIR_VECTORES}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
