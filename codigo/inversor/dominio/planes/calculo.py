"""Cálculo de un plan concreto, evaluación de riesgo y armado de seguimiento."""

import hashlib
import json
import math

from inversor.dominio.cartera.asignacion import LIQUIDEZ, compras
from inversor.dominio.planes import planificador as pl
from inversor.dominio.renta_fija.flujos import flujos as flujos_bono
from inversor.dominio.renta_fija.rendimiento import hpr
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
    spy, p = h["m"]["extra"]["spy"], h["m"]["p"]
    rf = (1 + dia.irx / 100) ** (h["meses"] / 12) - 1
    salida = []
    for nombre, plan in cfg["perfiles"].items():
        partes = plan["referencia"]
        total = sum(partes.values())
        r = [(partes.get("SPY", 0) * x + partes.get("^IRX", 0) * rf) / total for x in spy]
        m = metricas(r, p, nivel)
        texto = " + ".join(
            f"{num(v)}% {'S&P 500' if t == 'SPY' else 'letra del Tesoro de EE.UU.'}" for t, v in partes.items()
        )
        salida.append({"clave": nombre, "nombre": texto, "esperado": m["esperado"], "cvar": m["cvar"]})
    if all(not w or c in h["dentro"] for c, w in zip(CLASES, largo)):
        m = evaluar(h["m"], largo, nivel)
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


def real_por_clase(paquete, h):
    """Rendimiento esperado de cada clase en pesos y sobre la inflación del plazo: (lista por CLASES, macro) o None.

    Un activo en dólares rinde en pesos `(1 + r) × (1 + suba del dólar)`; uno en pesos no depende del dólar y se
    mide con su tasa en pesos. Todo se deflacta con la inflación esperada del plazo.

    Conservador: el dólar a lo sumo acompaña a la inflación (tipo de cambio real constante). Desde 2021 el peso se
    apreció en términos reales; suponer que el dólar le gana a la inflación inflaría lo que se muestra."""
    macro = (paquete.get("macro") or {}).get(h)
    if not macro:
        return None
    inf = macro["inflacion"]
    dolar = min(macro["dolar"], inf)
    mu = paquete["esperado"][h]
    r_pesos = paquete.get("r_pesos", {}).get(h, {})
    salida = []
    for k, c in enumerate(CLASES):
        if c in ("pesos", "liquidez"):
            tickers = next((d.get(c) for d in _dentro_de_algun_plan(paquete["dentro_de_clase"], h) if d.get(c)), {})
            tasas = [(q, r_pesos[t]) for t, q in tickers.items() if t in r_pesos]
            total = sum(q for q, _ in tasas)
            if total:
                bruto = sum(q * r for q, r in tasas) / total
                salida.append((1 + bruto) / (1 + inf) - 1)
                continue
        salida.append((1 + mu[k]) * (1 + dolar) / (1 + inf) - 1)
    return salida, {"inflacion": inf, "dolar": dolar, "supuesto": "el dólar acompaña a la inflación"}


def en_pesos_reales(paquete, h, w, esperado_usd, escenarios):
    """El plan medido contra la inflación: {esperado, prob_perder, inflacion, dolar, supuesto} en pesos reales.

    Es una estimación: se ignora la correlación entre el dólar y los activos. None si falta la macro del plazo."""
    base = real_por_clase(paquete, h)
    if base is None:
        return None
    por_clase, macro = base
    wf = [x / 100 for x in w]  # los repartos viajan en puntos porcentuales
    esperado = sum(wf[k] * por_clase[k] for k in range(len(wf)))
    rets = [sum(wf[k] * fila[k] for k in range(len(wf))) for fila in escenarios["R"]]
    perder = sum(p for r, p in zip(rets, escenarios["p"]) if r - esperado_usd + esperado < 0)
    return {"esperado": esperado, "prob_perder": perder, **macro}


def _dentro_de_algun_plan(dentro, h):
    for plan in dentro.values():
        if h in plan:
            yield plan[h]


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
        curva = [(p["w"], p["esperado"], p["cvar"]) for p in paquete["frontera"][plan][h]]
        elegido = pl.elegir(curva, tope, paquete["robustez"]) if curva else None
        if elegido is None:
            motivo = paquete["plan"][plan][h]["motivo"] or "Ningún reparto cumple el riesgo pedido."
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
        w = elegido[0]
    escenarios = paquete["escenarios"][h]
    met = evaluar(escenarios, w, paquete["nivel"])
    infracciones = [] if plan == "largo" and manual is None else pl.cumple(w, limites)
    if tope is not None and met["cvar"] > tope + 1e-9:
        infracciones.append(
            {
                "clave": "cvar",
                "valor": met["cvar"],
                "limite": tope,
                "texto": f"Pérdida en el peor 5% de {pct(met['cvar'])}: el máximo es {pct(tope)}.",
            }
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
