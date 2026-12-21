"""Banco de pruebas con datos INVENTADOS para auditar cómo eligen los planes de Inversor.

Usa las funciones reales del planificador (`fronteras`, `elegir`, `matriz`, `metricas`) y la configuración del repo
(`codigo/config/planes.json` y los límites de `codigo/config/perfil.json`). Nada de datos de la persona.
Los escenarios y los supuestos de mercado son sintéticos y están escritos abajo: sirven para ver qué palanca mueve
el resultado, no para predecir.
"""

import json
import random
import sys
from pathlib import Path

from inversor.dominio.planes import planificador as pl
from inversor.dominio.planes.frontera import fronteras
from inversor.dominio.riesgo.escenarios import CLASES, matriz
from inversor.dominio.riesgo.medidas import cvar, metricas, rendimientos

RAIZ = Path(sys.argv[1])
CFG = json.loads((RAIZ / "codigo/config/planes.json").read_text(encoding="utf-8"))
PERFIL = {"limites": json.loads((RAIZ / "codigo/config/perfil.json").read_text(encoding="utf-8"))["limites"]}
NIVEL = CFG["nivel_cvar"]

# ---- Supuestos del banco (anuales) ----
BASE = {
    "rf": 0.04,  # letra del Tesoro de EE. UU.
    "prima": 0.0462,  # prima de las acciones (la de planes.json)
    "infl_eeuu": 0.027,
    "costo_rt": 0.012,  # ida y vuelta de un CEDEAR/bono: 2 × 0,6 % (respaldo del perfil)
    "amortizar_meses": None,  # None: el costo ida y vuelta se cobra entero en el plazo del plan
    "lecap_real": 0.02,  # letra en pesos a tasa fija: rendimiento real esperado por año
    "caucion_real": -0.01,  # caución: real por año
    "tir_bono": 0.095,
    "spread_bono": 0.055,
    "sd_fx": 0.17,  # desvío anual del dólar real (CCL contra la inflación)
    "prob_salto": 0.10,  # chance por año de un salto cambiario
    "salto": 0.30,
    "factor": 1.0,  # multiplicador de escenarios que puede pedir la prueba histórica
}

DENTRO = {  # instrumentos por clase y su parte (como arma el paquete)
    "mercado_amplio": [{"q": 1 / 3}] * 3,
    "tecnologia_ia": [{"q": 1.0}],
    "energia": [{"q": 1.0}],
    "refugio": [{"q": 1.0}],
    "cripto": [{"q": 1.0}],
    "acciones_ar": [{"q": 0.25}] * 4,
    "bonos_usd": [{"q": 0.5}] * 2,
    "pesos": [{"q": 1.0}],
    "dolares": [{"q": 1.0}],
    "liquidez": [{"q": 1.0}],
}
BETA = {"mercado_amplio": 1.0, "tecnologia_ia": 1.2, "energia": 0.9, "acciones_ar": 1.0}


def esperados(s, meses):
    """Rendimiento esperado real (pesos, sobre la inflación) por clase, con las fórmulas de Inversor."""
    h = meses / 12
    rf = (1 + s["rf"]) ** h - 1
    costo = s["costo_rt"] * (1 if s["amortizar_meses"] is None else min(1.0, meses / s["amortizar_meses"]))
    neutro = 1 / (1 + s["infl_eeuu"]) ** h  # el dólar sube la inflación argentina menos la de EE. UU.

    def real(usd):
        return (1 + usd) * neutro - 1

    mu = {c: real(rf + b * s["prima"] * h - costo) for c, b in BETA.items()}
    mu["refugio"] = mu["cripto"] = real(rf - costo)
    carry = (1 + s["tir_bono"]) ** h - 1
    perdida = max((1 - 0.97**h) * 0.6, 0.5 * s["spread_bono"] * h)
    mu["bonos_usd"] = real(carry - perdida - costo)
    mu["pesos"] = (1 + s["lecap_real"]) ** h - 1 - costo / 2  # a vencimiento: paga solo la compra
    mu["liquidez"] = (1 + s["caucion_real"]) ** h - 1
    mu["dolares"] = real(-costo)
    return mu


def escenarios(s, meses, n=400, semilla=11):
    """Ventanas sintéticas en pesos reales: un factor común del dólar real mueve todo lo dolarizado y, al revés, lo
    que está en pesos (una devaluación sube la inflación y licúa la tasa)."""
    azar = random.Random(semilla)
    raiz = (meses / 12) ** 0.5
    filas = []
    for _ in range(n):
        fx = azar.gauss(0, s["sd_fx"] * raiz)
        if azar.random() < s["prob_salto"] * meses / 12:
            fx += s["salto"]
        mercado = azar.gauss(0, 0.16 * raiz)
        argentina = azar.gauss(0, 0.30 * raiz) - 0.4 * fx
        usd = {
            "mercado_amplio": mercado,
            "tecnologia_ia": 1.2 * mercado + azar.gauss(0, 0.10 * raiz),
            "energia": 0.8 * mercado + azar.gauss(0, 0.18 * raiz),
            "refugio": azar.gauss(0, 0.14 * raiz),
            "cripto": 1.5 * mercado + azar.gauss(0, 0.55 * raiz),
            "acciones_ar": 0.6 * mercado + argentina,
            "bonos_usd": 0.15 * mercado + 0.35 * argentina,
            "dolares": 0.0,
        }
        fila = {c: max(-0.95, (1 + v) * (1 + fx) - 1) for c, v in usd.items()}
        fila["pesos"] = -0.30 * fx + azar.gauss(0, 0.03 * raiz)
        fila["liquidez"] = -0.45 * fx + azar.gauss(0, 0.03 * raiz)
        fila["spy"] = fila["mercado_amplio"]
        fila["irx"] = (1 + 0.0) * (1 + fx) - 1
        filas.append(fila)
    return filas


def armar(s, meses):
    mu = esperados(s, meses)
    filas = escenarios(s, meses)
    columnas = {c: [f[c] for f in filas] for c in CLASES}
    h = meses / 12
    neutro = 1 / (1 + s["infl_eeuu"]) ** h
    rf = (1 + s["rf"]) ** h - 1
    extra = {
        "spy": ([f["spy"] for f in filas], [], mu["mercado_amplio"]),
        "irx": ([f["irx"] for f in filas], [], (1 + rf) * neutro - 1),
    }
    m = matriz(columnas, [str(i) for i in range(len(filas))], [], 0.0, mu, s["factor"], extra=extra)
    return m, [mu[c] for c in CLASES]


def elegir_corregido(curva, tope, robustez, p_max, probs, piso):
    """Como `pl.elegir`, pero si ningún reparto cumple la chance máxima de perder no la ignora: no hay plan."""
    admisibles = [p for p in curva if p[2] <= tope + 1e-9 and (piso is None or p[1] >= piso - 1e-9)]
    if p_max is not None and probs:
        admisibles = [p for p in admisibles if probs.get(tuple(p[0]), 1.0) <= p_max + 1e-9]
    if not admisibles:
        return None
    maximo = admisibles[-1][1]
    return next(p for p in admisibles if p[1] >= maximo - robustez - 1e-12)


def correr(nombre, meses, cambios=None, cfg_cambios=None, corregido=False):
    s = {**BASE, **(cambios or {})}
    cfg = json.loads(json.dumps(CFG))
    for ruta, valor in (cfg_cambios or {}).items():
        nodo = cfg
        *camino, ultimo = ruta.split(".")
        for k in camino:
            nodo = nodo[k]
        nodo[ultimo] = valor
    m, mu = armar(s, meses)
    topes = {}
    for perfil, plan in cfg["perfiles"].items():
        partes = plan["referencia"]
        total = sum(partes.values())
        serie = [
            (partes.get("SPY", 0) * a + partes.get("^IRX", 0) * b) / total
            for a, b in zip(m["extra"]["spy"], m["extra"]["irx"], strict=True)
        ]
        topes[perfil] = cvar(serie, m["p"], NIVEL)
    preferido = tuple([0] * len(CLASES))
    salida = []
    for perfil, (_, _, curva, probs) in fronteras(m, mu, DENTRO, cfg, PERFIL, preferido, NIVEL, topes).items():
        p_max = (cfg["perfiles"][perfil].get("prob_perder_max_pct") or {}).get(str(meses))
        p_max = None if p_max is None else p_max / 100
        piso = pl.piso_de_rendimiento(mu, DENTRO)
        robustez = cfg["robustez_pp"] / 100 * meses / 12
        regla = elegir_corregido if corregido else pl.elegir
        elegido = regla(curva, topes[perfil], robustez, p_max, probs, piso)
        techo = max(e for _, e, _ in curva) if curva else None
        if elegido is None:
            salida.append((nombre, meses, perfil, None, None, None, None, None, techo))
            continue
        w = elegido[0]
        met = metricas(rendimientos(m["R"], [x / 100 for x in w]), m["p"], NIVEL)
        rv = sum(w[CLASES.index(c)] for c in pl.RENTA_VARIABLE)
        salida.append(
            (nombre, meses, perfil, met["esperado"], met["prob_perdida"], met["cvar"], w[CLASES.index("liquidez")],
             rv, techo)
        )
    return salida


def pct(x, d=1):
    return "s/d" if x is None else f"{x * 100:+.{d}f}%".replace(".", ",")


def anual(x, meses):
    return None if x is None else (1 + x) ** (12 / meses) - 1


EXPERIMENTOS = [
    ("E0 hoy (reglas actuales)", {}, {}, False),
    ("E1 escenarios ×2 (prueba histórica)", {"factor": 2.0}, {}, False),
    ("E2 regla corregida (no ignora la chance máx.)", {}, {}, True),
    ("E3 costos repartidos en 24 meses", {"amortizar_meses": 24}, {}, False),
    ("E4 sin chance máxima de perder", {}, {"perfiles.moderado.prob_perder_max_pct": {}, "perfiles.alto.prob_perder_max_pct": {}}, False),
    ("E5 régimen cambiario más calmo (desvío 10 %, saltos 5 %)", {"sd_fx": 0.10, "prob_salto": 0.05}, {}, False),
    ("E6 prima de acciones 6 % (histórica larga)", {"prima": 0.06}, {}, False),
    ("E7 letra en pesos rinde 5 % real", {"lecap_real": 0.05}, {}, False),
    ("E8 E3 + E5", {"amortizar_meses": 24, "sd_fx": 0.10, "prob_salto": 0.05}, {}, False),
]

if __name__ == "__main__":
    print("Supuestos base:", {k: v for k, v in BASE.items()})
    for meses in (3, 6):
        mu = esperados(BASE, meses)
        print(f"\nEsperado real por clase a {meses} meses (techo de cada clase al 100 %):")
        print("  " + "  ".join(f"{c} {pct(mu[c])}" for c in CLASES))
    print()
    cab = f"{'experimento':<58}{'plazo':>6} {'perfil':<9}{'esperado':>9}{'anual':>8}{'chance':>8}{'cola 5%':>9}{'liq':>6}{'RV':>6}{'techo':>8}"
    print(cab)
    print("-" * len(cab))
    for nombre, cambios, cfg_cambios, corregido in EXPERIMENTOS:
        for meses in (3, 6):
            for fila in correr(nombre, meses, cambios, cfg_cambios, corregido):
                n, me, perfil, e, p, c, liq, rv, techo = fila
                print(
                    f"{n:<58}{me:>5}m {perfil:<9}{pct(e):>9}{pct(anual(e, me)):>8}"
                    f"{'s/d' if p is None else f'{p * 100:.0f}%':>8}{pct(None if c is None else -c):>9}"
                    f"{'s/d' if liq is None else f'{liq:.0f}%':>6}{'s/d' if rv is None else f'{rv:.0f}%':>6}{pct(techo):>8}"
                )
    print("\nHorizonte más largo (reglas de 6 meses aplicadas a 12 y 24, chance máxima como en 6):")
    for meses in (12, 24):
        cfg_c = {f"perfiles.{p}.prob_perder_max_pct": {str(meses): CFG['perfiles'][p]['prob_perder_max_pct']['6']} for p in CFG["perfiles"]}
        for fila in correr("E9 mismo plan, más plazo", meses, {}, cfg_c, False):
            n, me, perfil, e, p, c, liq, rv, techo = fila
            print(
                f"{n:<58}{me:>5}m {perfil:<9}{pct(e):>9}{pct(anual(e, me)):>8}"
                f"{'s/d' if p is None else f'{p * 100:.0f}%':>8}{pct(None if c is None else -c):>9}"
                f"{'s/d' if liq is None else f'{liq:.0f}%':>6}{'s/d' if rv is None else f'{rv:.0f}%':>6}{pct(techo):>8}"
            )
