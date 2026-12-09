"""Simulación Monte Carlo vectorizada con bootstrap estacionario (NumPy + PCG64) y estrés."""

from __future__ import annotations

from datetime import timedelta

import numpy as np

from inversor.dominio.pesos.calculos import banda_en
from inversor.dominio.reglas.backtest import fines_de_mes
from inversor.dominio.riesgo.bootstrap import bootstrap_estacionario_indices

RIESGO = ("mercado_amplio", "tecnologia_ia", "energia", "refugio")


def retornos_mensuales_desde_series(series_px, perfil):
    """Meses comunes a todos los vehículos: [{clase: r, 'mes': 'AAAA-MM'}]."""
    por_ticker = {}
    for vehiculos in perfil["vehiculos"].values():
        for t in vehiculos:
            serie = series_px.get(t, [])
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


def simular(
    historia,
    supuestos,
    pesos,
    aporte,
    inicial=0.0,
    anios=5,
    meta=None,
    caminos=3000,
    semilla=7,
    *,
    bloque_medio=6.0,
    incertidumbre_parametros=False,
):
    """Simulación en dólares vectorizada con bootstrap estacionario (Politis y Romano)."""
    total = sum(max(0.0, float(v)) for v in pesos.values())
    if total <= 0:
        raise ValueError("La asignación está vacía.")
    w = {k: max(0.0, float(v)) / total for k, v in pesos.items()}
    if not historia and any(w.get(c) for c in RIESGO):
        raise ValueError("No hay historia de precios para simular.")

    meses = int(anios * 12)
    rng = np.random.Generator(np.random.PCG64(semilla + 31))
    bono_mensual = (1.0 + float(supuestos["tir_bonos"])) ** (1.0 / 12.0) - 1.0
    prob_mensual = 1.0 - (1.0 - float(supuestos["prob_default"])) ** (1.0 / 12.0)
    nombres = list(supuestos["escenarios_pesos"])
    chances = np.array([float(supuestos["escenarios_pesos"][n]) for n in nombres], dtype=np.float64)
    chances = chances / float(np.sum(chances))
    real = float(supuestos["tem_real"])
    techo = (1.0 + float(supuestos["tem"])) / (1.0 + float(supuestos["deval_techo"])) - 1.0
    salto_rp = (1.0 + real) / (1.0 + float(supuestos["salto"])) - 1.0

    r_total = np.zeros((caminos, meses), dtype=np.float64)
    if historia:
        matriz_riesgo = np.array(
            [[float(fila.get(c, 0.0)) for c in RIESGO] for fila in historia],
            dtype=np.float64,
        )
        w_riesgo = np.array([w.get(c, 0.0) for c in RIESGO], dtype=np.float64)
        serie_riesgo = matriz_riesgo @ w_riesgo
        idx = bootstrap_estacionario_indices(
            len(serie_riesgo),
            meses,
            caminos,
            bloque_medio=float(bloque_medio),
            semilla=semilla,
        )
        r_riesgo = serie_riesgo[idx]
        if incertidumbre_parametros and len(serie_riesgo) >= 2:
            idx_m = bootstrap_estacionario_indices(
                len(serie_riesgo),
                len(serie_riesgo),
                caminos,
                bloque_medio=float(bloque_medio),
                semilla=semilla + 1009,
            )
            medias = np.mean(serie_riesgo[idx_m], axis=1, keepdims=True)
            r_riesgo = r_riesgo + (medias - float(np.mean(serie_riesgo)))
        r_total += r_riesgo

    w_bonos = w.get("bonos_usd", 0.0)
    if w_bonos:
        if prob_mensual > 0:
            u_def = rng.random((caminos, meses))
            hits = u_def < prob_mensual
            primer_default = hits & (np.cumsum(hits, axis=1) == 1)
            rb = np.where(primer_default, float(supuestos["recupero"]) - 1.0, bono_mensual)
        else:
            rb = np.full((caminos, meses), bono_mensual, dtype=np.float64)
        r_total += w_bonos * rb

    w_pesos = w.get("pesos", 0.0)
    if w_pesos:
        n_anios = max(1, (meses + 11) // 12)
        esc = rng.choice(len(nombres), size=(caminos, n_anios), p=chances)
        salto_en = rng.integers(0, 12, size=(caminos, n_anios))
        esc_m = np.repeat(esc, 12, axis=1)[:, :meses]
        salto_m = np.repeat(salto_en, 12, axis=1)[:, :meses]
        mes_mod = (np.arange(meses) % 12)[None, :]
        idx_techo = nombres.index("va_al_techo_de_banda") if "va_al_techo_de_banda" in nombres else -1
        idx_salto = nombres.index("salto_cambiario") if "salto_cambiario" in nombres else -1
        rp = np.full((caminos, meses), real, dtype=np.float64)
        if idx_techo >= 0:
            rp = np.where(esc_m == idx_techo, techo, rp)
        if idx_salto >= 0:
            rp = np.where((esc_m == idx_salto) & (mes_mod == salto_m), salto_rp, rp)
        r_total += w_pesos * rp

    valores = np.empty((caminos, meses + 1), dtype=np.float64)
    valores[:, 0] = float(inicial)
    aporte_f = float(aporte)
    for m in range(meses):
        valores[:, m + 1] = (valores[:, m] + aporte_f) * (1.0 + r_total[:, m])

    cuantiles = np.percentile(valores, [10, 25, 50, 75, 90], axis=0)
    p10, p25, p50, p75, p90 = [q.tolist() for q in cuantiles]
    aportado = [float(inicial) + aporte_f * m for m in range(meses + 1)]
    final = valores[:, -1]

    tabla = [
        {
            "anios": a,
            "aportado": aportado[a * 12],
            "p10": float(p10[a * 12]),
            "p50": float(p50[a * 12]),
            "p90": float(p90[a * 12]),
        }
        for a in (1, 3, 5, 10)
        if a * 12 <= meses
    ]

    peor_anio = None
    if meses >= 12:
        log_idx = np.concatenate(
            [np.zeros((caminos, 1), dtype=np.float64), np.cumsum(np.log1p(np.maximum(r_total, -0.999999)), axis=1)],
            axis=1,
        )
        roll12 = np.expm1(log_idx[:, 12:] - log_idx[:, :-12])
        peor_anio = float(np.percentile(np.min(roll12, axis=1), 5))

    return {
        "meses": list(range(meses + 1)),
        "aportado": aportado,
        "p10": p10,
        "p25": p25,
        "p50": p50,
        "p75": p75,
        "p90": p90,
        "tabla": tabla,
        "prob_perdida": float(np.mean(final < aportado[-1])),
        "prob_meta": float(np.mean(final >= float(meta))) if meta else None,
        "peor_anio": peor_anio,
        "historia_desde": historia[0].get("mes") if historia else None,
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


def supuestos_actuales_desde_datos(hoy, ccl, banda_serie, perfil, bonos, letras_info, filas):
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
    techo = banda_en(banda_serie, hoy + timedelta(days=365))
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
