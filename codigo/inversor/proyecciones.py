"""Proyecciones en dólares. Son escenarios construidos con supuestos, no pronósticos.

Acciones y oro: se repiten bloques de 12 meses reales elegidos al azar (conserva cómo se mueven juntos).
Bonos: rinden la TIR actual, con una probabilidad anual de reestructuración.
Pesos: la tasa actual contra tres caminos posibles del dólar.
"""

import random

from . import comun, db
from .backtest import fines_de_mes

RIESGO = ("mercado_amplio", "tecnologia_ia", "energia", "refugio")


def retornos_mensuales(base, perfil):
    """Meses comunes a todos los vehículos: [{clase: r, 'mes': 'AAAA-MM'}]."""
    por_ticker = {}
    for vehiculos in perfil["vehiculos"].values():
        for t in vehiculos:
            serie = db.leer_serie(base, f"px:{t}")
            if not serie:
                return []
            fines = set(fines_de_mes(serie))
            cierres = [(d, p) for d, p in serie if d in fines]
            por_ticker[t] = {f"{d:%Y-%m}": p / previo - 1 for (_, previo), (d, p) in zip(cierres, cierres[1:])}
    comunes = sorted(set.intersection(*(set(v) for v in por_ticker.values()))) if por_ticker else []
    salida = []
    for mes in comunes:
        fila = {"mes": mes}
        for clase, vehiculos in perfil["vehiculos"].items():
            total = sum(vehiculos.values())
            fila[clase] = sum(p * por_ticker[t][mes] for t, p in vehiculos.items()) / total if total else 0.0
        salida.append(fila)
    return salida


def percentil(ordenados, q):
    i = (len(ordenados) - 1) * q
    abajo = int(i)
    arriba = min(abajo + 1, len(ordenados) - 1)
    return ordenados[abajo] + (ordenados[arriba] - ordenados[abajo]) * (i - abajo)


def simular(historia, supuestos, pesos, aporte, inicial=0.0, anios=5, meta=None, caminos=3000, semilla=7):
    """`pesos`: {clase: %}. `supuestos`: tir_bonos, prob_default, recupero, tem_real, deval_techo,
    tem, salto, escenarios_pesos {nombre: probabilidad}. Valores en dólares."""
    total = sum(max(0, v) for v in pesos.values())
    if total <= 0:
        raise ValueError("La asignación está vacía.")
    w = {k: max(0, v) / total for k, v in pesos.items()}
    if not historia and any(w.get(c) for c in RIESGO):
        raise ValueError("No hay historia de precios para simular.")
    meses = int(anios * 12)
    azar = random.Random(semilla)
    bono_mensual = (1 + supuestos["tir_bonos"]) ** (1 / 12) - 1
    prob_mensual = 1 - (1 - supuestos["prob_default"]) ** (1 / 12)
    nombres = list(supuestos["escenarios_pesos"])
    chances = [supuestos["escenarios_pesos"][n] for n in nombres]
    real = supuestos["tem_real"]
    techo = (1 + supuestos["tem"]) / (1 + supuestos["deval_techo"]) - 1

    valores = [[] for _ in range(meses + 1)]
    peores = []
    for _ in range(caminos):
        valor, indice = inicial, [1.0]
        valores[0].append(valor)
        cayo = False
        bloque = escenario = salto_en = None
        for m in range(meses):
            if m % 12 == 0:
                bloque = azar.randrange(len(historia)) if historia else 0
                escenario = azar.choices(nombres, chances)[0]
                salto_en = azar.randrange(12)
            r = 0.0
            if historia:
                fila = historia[(bloque + m % 12) % len(historia)]
                for c in RIESGO:
                    r += w.get(c, 0) * fila.get(c, 0.0)
            rb = bono_mensual
            if not cayo and azar.random() < prob_mensual:
                rb, cayo = supuestos["recupero"] - 1, True
            r += w.get("bonos_usd", 0) * rb
            if escenario == "va_al_techo_de_banda":
                rp = techo
            else:
                rp = real
                if escenario == "salto_cambiario" and m % 12 == salto_en:
                    rp = (1 + real) / (1 + supuestos["salto"]) - 1
            r += w.get("pesos", 0) * rp
            valor = (valor + aporte) * (1 + r)
            indice.append(indice[-1] * (1 + r))
            valores[m + 1].append(valor)
        if meses >= 12:
            peores.append(min(indice[i + 12] / indice[i] - 1 for i in range(len(indice) - 12)))

    for v in valores:
        v.sort()
    aportado = [inicial + aporte * m for m in range(meses + 1)]
    final = valores[-1]
    tabla = []
    for a in (1, 3, 5, 10):
        if a * 12 <= meses:
            v = valores[a * 12]
            tabla.append(
                {
                    "anios": a,
                    "aportado": aportado[a * 12],
                    "p10": percentil(v, 0.1),
                    "p50": percentil(v, 0.5),
                    "p90": percentil(v, 0.9),
                }
            )
    peores.sort()
    return {
        "meses": list(range(meses + 1)),
        "aportado": aportado,
        "p10": [percentil(v, 0.1) for v in valores],
        "p50": [percentil(v, 0.5) for v in valores],
        "p90": [percentil(v, 0.9) for v in valores],
        "tabla": tabla,
        "prob_perdida": sum(v < aportado[-1] for v in final) / len(final),
        "prob_meta": sum(v >= meta for v in final) / len(final) if meta else None,
        "peor_anio": percentil(peores, 0.05) if peores else None,
        "historia_desde": historia[0]["mes"] if historia else None,
    }


def estres(historia, perfil, pesos):
    """Reproduce episodios históricos sobre la asignación. Bonos y pesos son supuestos editables."""
    salida = []
    total = sum(pesos.values()) or 1
    for e in perfil["proyecciones"].get("estres", []):
        tramo = [f for f in historia if e["desde"] <= f["mes"] <= e["hasta"]]
        if not tramo:
            continue
        crecimiento = {c: 1.0 for c in RIESGO}
        for f in tramo:
            for c in RIESGO:
                crecimiento[c] *= 1 + f.get(c, 0.0)
        r = sum(pesos.get(c, 0) / total * (crecimiento[c] - 1) for c in RIESGO)
        r += pesos.get("bonos_usd", 0) / total * e["bonos_pct"] / 100
        r += pesos.get("pesos", 0) / total * e["pesos_pct"] / 100
        salida.append(
            {
                "nombre": e["nombre"],
                "resultado": r,
                "desde": e["desde"],
                "hasta": e["hasta"],
                "bonos": e["bonos_pct"] / 100,
                "pesos": e["pesos_pct"] / 100,
            }
        )
    return salida


def supuestos_actuales(base, perfil, bonos, letras_info, filas):
    """Toma TIR y tasas de hoy para los supuestos de la simulación."""
    p = perfil["proyecciones"]
    elegidos = [b for f in filas if f["clase"] == "bonos_usd" for b in bonos if b["ticker"] == f["ticker"]]
    tir = sum(b["tir"] for b in elegidos) / len(elegidos) if elegidos else 0.08
    usada = next(
        (
            letra
            for f in filas
            if f["clase"] == "pesos"
            for letra in letras_info["letras"]
            if letra["ticker"] == f["ticker"]
        ),
        None,
    )
    esperada = letras_info["inflacion_esperada_mensual"] or (1 + p["inflacion_largo_plazo_pct"] / 100) ** (1 / 12) - 1
    tem = usada["tem"] if usada else esperada
    ccl = db.leer_serie(base, "dolar:ccl")
    from datetime import timedelta

    from .analitica import banda_en

    techo = banda_en(base, comun.hoy() + timedelta(days=365))
    deval = (techo / ccl[-1][1]) ** (1 / 12) - 1 if techo and ccl else esperada
    return {
        "tir_bonos": tir,
        "prob_default": p["probabilidad_default_anual_pct"] / 100,
        "recupero": p["recupero_pct"] / 100,
        "tem": tem,
        "tem_real": (1 + tem) / (1 + esperada) - 1,
        "deval_techo": max(deval, 0.0),
        "salto": p["salto_cambiario_pct"] / 100,
        "escenarios_pesos": p["escenarios_pesos"],
    }
