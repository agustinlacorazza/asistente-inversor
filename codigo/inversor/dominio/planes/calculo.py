"""Cálculo de un plan concreto, evaluación de riesgo y armado de seguimiento."""

import hashlib
import json
import math

import numpy as np

from inversor.dominio.cartera.asignacion import LIQUIDEZ, compras
from inversor.dominio.planes import planificador as pl
from inversor.dominio.planes.real import en_pesos_reales
from inversor.dominio.renta_fija.flujos import flujos as flujos_bono
from inversor.dominio.renta_fija.rendimiento import hpr
from inversor.dominio.riesgo.bootstrap import remuestrear_estacionario
from inversor.dominio.riesgo.escenarios import CLASES
from inversor.dominio.riesgo.medidas import contribuciones, metricas, rendimientos
from inversor.nucleo.fechas import a_fecha, sumar_meses
from inversor.nucleo.formato import num, pct

AVISO = (
    "Sugerencia generada por reglas con los datos del día. No es asesoramiento financiero. "
    "Los rangos son escenarios, no promesas."
)
NOMBRE_PLAN = {"largo": "Largo plazo", "moderado": "Moderado", "alto": "Alto"}
MESES_LARGO = 12
MONTO_MAXIMO = 1e10
REGLAS_CLASE = {
    "mercado_amplio": "Vehículos de tu perfil, en sus proporciones",
    "tecnologia_ia": "Vehículos de tu perfil",
    "energia": "Vehículos de tu perfil",
    "refugio": "Vehículos de tu perfil",
    "cripto": "CEDEAR de bitcoin",
    "acciones_ar": "Entre las más operadas, en partes iguales",
    "bonos_usd": "Mejor spread por unidad de duración, con duración acorde al plazo",
    "pesos": "Letra que vence dentro del plazo: su resultado en pesos queda fijado hoy",
    "dolares": "Dólares comprados como MEP, sin invertir",
    "liquidez": "Caución o fondo money market",
}


def huella(datos):
    texto = json.dumps(datos, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:16]


def pesos_por_clase(filas):
    """Reparto por clase (en el orden de CLASES) del plan mensual."""
    suma = {}
    for f in filas:
        clase = "liquidez" if f["ticker"] == LIQUIDEZ else f["clase"]
        suma[clase] = suma.get(clase, 0) + f["peso"]
    return [suma.get(c, 0) for c in CLASES]


def evaluar(m, w, nivel):
    """Métricas de un reparto en % sobre los escenarios."""
    fracciones = [x / 100 for x in w]
    r = rendimientos(m["R"], fracciones)
    salida = metricas(r, m["p"], nivel)
    i = salida["peor"]
    salida["peor"] = {"nombre": m["nombres"][i], "valor": r[i]}
    aporte = contribuciones(m["R"], m["p"], fracciones, nivel)
    salida["contribuciones"] = {c: aporte[k] for k, c in enumerate(CLASES) if w[k]}
    return salida


def referencias(dia, h, cfg, largo, nivel):
    """Carteras conocidas, medidas con los mismos escenarios del plazo."""
    base = h["real"]["m"] if h["real"] else h["m"]
    spy, p = base["extra"]["spy"], base["p"]
    rf = (1 + dia.irx / 100) ** (h["meses"] / 12) - 1
    letra = base["extra"].get("irx") or [rf] * len(spy)  # en pesos reales la letra también cambia con el dólar
    salida = []
    for nombre, plan in cfg["perfiles"].items():
        partes = plan["referencia"]
        total = sum(partes.values())
        r = [(partes.get("SPY", 0) * x + partes.get("^IRX", 0) * y) / total for x, y in zip(spy, letra, strict=True)]
        m = metricas(r, p, nivel)
        texto = " + ".join(
            f"{num(v)}% {'S&P 500' if t == 'SPY' else 'letra del Tesoro de EE.UU.'}" for t, v in partes.items()
        )
        salida.append({"clave": nombre, "nombre": texto, "esperado": m["esperado"], "cvar": m["cvar"]})
    if all(not w or c in h["dentro"] for c, w in zip(CLASES, largo)):
        m = evaluar(base, largo, nivel)
        salida.append(
            {"clave": "largo", "nombre": "Tu plan de largo plazo", "esperado": m["esperado"], "cvar": m["cvar"]}
        )
    return salida


def _riesgo_pais_de_empate(dia, instrumento, meses):
    """Nivel de riesgo país al final del plazo con el que el bono no gana ni pierde."""
    costo = dia.costos["bonos_usd"]

    def resultado(salto):
        return (
            hpr(
                instrumento["ticker"],
                instrumento["precio_usd"],
                instrumento["tir"] + salto,
                dia.liq,
                meses,
                dia.datos_bonos,
            )
            - costo
        )

    if resultado(0) <= 0:
        return None
    bajo, alto = 0.0, 3.0
    for _ in range(60):
        medio = (bajo + alto) / 2
        bajo, alto = (medio, alto) if resultado(medio) > 0 else (bajo, medio)
    return dia.riesgo_pais[-1][1] + bajo * 10000


def perder_y_calendario(dia, h):
    """Por instrumento: qué tendría que pasar para perder y qué fechas importan."""
    meses, fin = h["meses"], sumar_meses(dia.hoy, h["meses"])
    perder, fechas = {}, {}
    for clase, lista in h["dentro"].items():
        for i in lista:
            t = i["ticker"]
            if clase in ("pesos", "liquidez"):
                nivel = h["esperados"][t]["equilibrio"]
                nombre = "La liquidez" if t == LIQUIDEZ else t
                perder[t] = {
                    "tipo": "ccl",
                    "valor": nivel,
                    "texto": f"{nombre} pierde en dólares si el CCL pasa de ${num(nivel)} "
                    f"(hoy ${num(dia.ccl[-1][1])}).",
                }
                if clase == "pesos":
                    vence = a_fecha(i["vence"])
                    if vence <= fin:
                        fechas[t] = [
                            {
                                "fecha": vence.isoformat(),
                                "texto": f"Vence {t}"
                                + (": pasarlo a caución hasta el fin del plan" if vence < fin else ""),
                            }
                        ]
            elif clase == "bonos_usd":
                nivel = _riesgo_pais_de_empate(dia, i, meses)
                if nivel is None:
                    perder[t] = {
                        "tipo": "riesgo_pais",
                        "valor": None,
                        "texto": f"{t}: con las tasas de hoy no llega a cubrir los costos.",
                    }
                else:
                    perder[t] = {
                        "tipo": "riesgo_pais",
                        "valor": nivel,
                        "texto": f"{t} pierde si el riesgo país pasa de {num(nivel)} puntos "
                        f"(hoy {num(dia.riesgo_pais[-1][1])}).",
                    }
                pagos = [f for f in flujos_bono(t, dia.datos_bonos) if dia.liq < f["fecha"] <= fin]
                fechas[t] = [
                    {
                        "fecha": f["fecha"].isoformat(),
                        "texto": f"{t} paga interés" + (" y capital" if f["capital"] else ""),
                    }
                    for f in pagos
                ]
    return perder, fechas


def seguimiento_de(paquete, horizonte, posiciones, met):
    """Calendario, "qué tendría que pasar para perder" y disparadores de revisión de un reparto."""
    h = str(horizonte)
    tickers = [p["ticker"] for p in posiciones]
    perder = [paquete["perder"][h][t] for t in tickers if t in paquete["perder"][h]]
    calendario = [e for t in tickers for e in paquete["calendario"][h].get(t, [])]
    hoy = a_fecha(paquete["fecha"])
    fin = sumar_meses(hoy, horizonte)
    calendario += [
        {"fecha": sumar_meses(hoy, m).isoformat(), "texto": "Revisión mensual del plan"} for m in range(1, horizonte)
    ]
    calendario.append({"fecha": fin.isoformat(), "texto": "Fin del plazo: comparar con lo previsto"})
    calendario.sort(key=lambda e: (e["fecha"], e["texto"]))
    disparadores = []
    niveles = [p["valor"] for p in perder if p["tipo"] == "ccl"]
    if niveles:
        disparadores.append({"tipo": "ccl", "valor": min(niveles), "texto": f"El CCL supera ${num(min(niveles))}."})
    niveles = [p["valor"] for p in perder if p["tipo"] == "riesgo_pais" and p["valor"] is not None]
    if niveles:
        disparadores.append(
            {
                "tipo": "riesgo_pais",
                "valor": min(niveles),
                "texto": f"El riesgo país supera {num(min(niveles))} puntos.",
            }
        )
    disparadores.append(
        {
            "tipo": "caida",
            "valor": met["var"],
            "texto": f"El plan acumula una pérdida en dólares mayor al {pct(max(met['var'], 0))}.",
        }
    )
    for t in tickers:
        for e in paquete["calendario"][h].get(t, []):
            if e["texto"].startswith("Vence"):
                disparadores.append({"tipo": "vencimiento", "valor": e["fecha"], "ticker": t, "texto": f"Venció {t}."})
    return {"perder": perder, "calendario": calendario, "disparadores": disparadores}


def elegir_reparto(paquete, plan, h, tope):
    """El reparto de un plan de plazo: `(w, "")` o `(None, motivo)` si ninguno cumple.

    Es la única regla de elección: la usan «Planes» (`calcular`) y «Decidir hoy» (`decision.reparto_de_decision`),
    con el mismo riesgo aceptado, la misma chance máxima de perder (`prob_max`) y el mismo piso."""
    topes = paquete["topes"][plan][h]
    puntos = paquete["frontera"][plan][h]
    curva = [(p["w"], p["esperado"], p["cvar"]) for p in puntos]
    probs = {tuple(p["w"]): p["prob"] for p in puntos if "prob" in p}
    robustez = paquete.get("robustez_por_plazo", {}).get(h, paquete["robustez"])
    elegido = pl.elegir(curva, tope, robustez, topes.get("prob_max"), probs, topes.get("piso")) if curva else None
    if elegido is not None:
        return elegido[0], ""
    motivo = ((paquete.get("plan") or {}).get(plan) or {}).get(h, {}).get("motivo") or (
        "Ningún reparto cumple el riesgo pedido."
    )
    if curva and pl.elegir(curva, tope, robustez) is not None:
        motivo = (
            "Ningún reparto dentro del riesgo aceptado espera ganarle a la inflación ni rendir más que "
            "lo más seguro: hoy no hay una inversión que lo justifique."
        )
    return None, motivo


def calcular(paquete, plan, horizonte, monto, tope=None, manual=None):
    """Un plan concreto a partir del paquete: reparto, riesgo, compras e incumplimientos.

    `manual`: {clase: %} para un ajuste a mano. `tope`: CVaR aceptado, nunca mayor que el del plan."""
    if plan == "largo":
        horizonte = MESES_LARGO
    h = str(horizonte)
    if h not in paquete.get("limites", {}).get(plan, {}):
        raise ValueError(f"No hay un plan {plan} a {horizonte} meses.")
    if not isinstance(monto, (int, float)) or not 0 < monto < MONTO_MAXIMO or not math.isfinite(monto):
        raise ValueError("El monto tiene que ser mayor que cero y menor a 10.000 millones.")
    limites, topes = paquete["limites"][plan][h], paquete["topes"][plan][h]
    maximo = topes["maximo"]
    if tope is None:
        tope = topes["defecto"]
    elif maximo is None or not isinstance(tope, (int, float)) or not tope <= maximo + 1e-9:
        raise ValueError("El riesgo aceptado no puede superar el tope del plan.")
    salida = {
        "plan": plan,
        "horizonte": horizonte,
        "monto": monto,
        "manual": manual is not None,
        "tope": {"cvar": tope, "referencia": topes["referencia"]},
        "infracciones": [],
        "avisos": [],
    }
    if manual is not None:
        if set(manual) - set(CLASES) or not all(
            isinstance(v, (int, float)) and math.isfinite(v) for v in manual.values()
        ):
            raise ValueError("Ajuste a mano inválido.")
        w = [manual.get(c, 0) for c in CLASES]
    elif plan == "largo":
        w = paquete["largo"]
    else:
        w, motivo = elegir_reparto(paquete, plan, h, tope)
        if w is None:
            return {
                **salida,
                "estado": "sin_plan",
                "motivo": motivo,
                "clases": {},
                "posiciones": [],
                "compras": [],
                "sin_asignar": monto,
                "metricas": None,
            }
    escenarios = paquete["escenarios"][h]
    met = evaluar(escenarios, w, paquete["nivel"])  # en dólares: con esto se sigue el plan después
    reales = (paquete.get("escenarios_real") or {}).get(h)
    decide = evaluar(reales, w, paquete["nivel"]) if reales else met  # con esto se eligió y se compara con el tope
    infracciones = [] if plan == "largo" and manual is None else pl.cumple(w, limites)
    if tope is not None and decide["cvar"] > tope + 1e-9:
        infracciones.append(
            {
                "clave": "cvar",
                "valor": decide["cvar"],
                "limite": tope,
                "texto": f"Pérdida en el peor 5% de {pct(decide['cvar'])}: el máximo es {pct(tope)}.",
            }
        )
    piso = topes.get("piso")
    if plan != "largo" and piso is not None and decide["esperado"] < piso - 1e-9:
        salida["avisos"].append(
            f"Este reparto espera {pct(decide['esperado'], True)} real, menos que la inflación o que lo más seguro "
            f"({pct(piso, True)}): no conviene frente a quedarse quieto."
        )
    prob_max = topes.get("prob_max")
    if plan != "largo" and prob_max is not None and decide["prob_perdida"] > prob_max + 1e-9:
        salida["avisos"].append(
            f"La chance de quedar debajo de la inflación ({pct(decide['prob_perdida'], dec=0)}) supera el máximo de tu "
            f"perfil ({pct(prob_max, dec=0)}): ningún reparto de los evaluados dentro del riesgo aceptado llega a "
            "ese máximo."
        )

    dentro = paquete["dentro_de_clase"][plan][h]
    posiciones = [
        {
            "ticker": t,
            "clase": c,
            "peso": w[k] * q,
            "precio": paquete["instrumentos"][t]["precio"],
            "motivo": REGLAS_CLASE[c],
        }
        for k, c in enumerate(CLASES)
        if w[k] > 0
        for t, q in dentro.get(c, {}).items()
    ]
    lista_compras, sin_asignar = compras(posiciones, monto, {p["ticker"]: p["precio"] for p in posiciones})
    limite_orden = paquete["liquidez_orden_pct"] / 100
    for c in lista_compras:
        volumen = paquete["instrumentos"][c["ticker"]]["volumen_ars"]
        if volumen and c["monto"] > limite_orden * volumen:
            salida["avisos"].append(f"Orden grande para la liquidez de {c['ticker']}: conviene dividirla.")
    con_unidades = [c for c in lista_compras if c["ticker"] != LIQUIDEZ]
    if con_unidades and not any(c["cantidad"] for c in con_unidades):
        salida["avisos"].append("El monto no alcanza para ninguna unidad: queda líquido.")
    costo = sum(p["peso"] / 100 * paquete["instrumentos"][p["ticker"]]["costo"] for p in posiciones)
    return {
        **salida,
        "estado": "ok",
        "motivo": "",
        "clases": {c: w[k] for k, c in enumerate(CLASES) if w[k] > 0},
        "infracciones": infracciones,
        "metricas": met,
        "real": en_pesos_reales(paquete, h, w, met["esperado"], escenarios),
        "posiciones": posiciones,
        "compras": lista_compras,
        "sin_asignar": sin_asignar,
        "costo_estimado": costo * monto,
    }


def rango_calibrado(esc, plan):
    """Rango 10–90 % por remuestreo de las ventanas históricas, en dólares. None sin historia suficiente."""
    if not (plan["metricas"] and esc and int(esc.get("historicos") or 0) >= 12):
        return None
    w = [plan["clases"].get(c, 0) / 100 for c in CLASES]
    r_hist = np.asarray(rendimientos(esc["R"][: esc["historicos"]], w), dtype=np.float64)
    muestra = remuestrear_estacionario(
        r_hist, n_meses=1, n_caminos=1200, bloque_medio=6.0, semilla=7, incertidumbre_parametros=True
    )[:, 0]
    despl = muestra + (float(plan["metricas"]["esperado"]) - float(np.mean(r_hist)))
    return {
        "p10": float(np.percentile(despl, 10)),
        "p90": float(np.percentile(despl, 90)),
        "metodo": "bootstrap_estacionario_incertidumbre",
    }


def robustez_del_plazo(cfg, meses):
    """Diferencia de rendimiento que el modelo no distingue: `robustez_pp` es a 12 meses y crece con el plazo."""
    return cfg["robustez_pp"] / 100 * meses / 12


def prob_maxima(cfg, perfil_de_riesgo, meses):
    """Chance máxima de quedar debajo de la inflación que acepta el perfil a ese plazo (fracción), o None."""
    pct_max = cfg["perfiles"][perfil_de_riesgo].get("prob_perder_max_pct", {}).get(str(meses))
    return None if pct_max is None else pct_max / 100


def mundo(h):
    """(escenarios, esperado por clase) con los que se elige y se mide: pesos reales si hay inflación histórica."""
    return (h["real"]["m"], h["real"]["mu"]) if h["real"] else (h["m"], h["mu"])
