"""Arma los planes (moderado y alto, a 3 y 6 meses) y el paquete que usa el inicio interactivo.

El paquete trae escenarios, límites y frontera. `calcular` es la función de la que salen todos los números de
un plan, del sugerido y de un ajuste a mano; `software/web/motor.js` la repite para la vista previa.
"""

import hashlib
import json
import math

from . import cartera, comun, mercado_plan, planes_config, renta_fija, riesgo
from . import planificador as pl
from .cartera import LIQUIDEZ
from .comun import num, pct
from .escenarios import CLASES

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


def _dentro_largo(dia, filas):
    """Los instrumentos del plan mensual, con su parte dentro de cada clase."""
    bonos = {b["ticker"]: b for b in dia.bonos if b["precio_ars"]}
    letras = {letra["ticker"]: letra for letra in dia.pesos["letras"] if letra["precio"]}
    dentro = {}
    for f in filas:
        t, peso = f["ticker"], f["peso"]
        if peso <= 0:
            continue
        if t == LIQUIDEZ:
            if dia.tna_caucion is not None:
                dentro["liquidez"] = [
                    {
                        "ticker": t,
                        "q": peso,
                        "precio_ars": None,
                        "volumen_ars": None,
                        "unidad": "pesos",
                        "tna": dia.tna_caucion,
                    }
                ]
        elif t in bonos:
            dentro.setdefault("bonos_usd", []).append(dia.instrumento_bono(bonos[t], peso))
        elif t in letras:
            dentro.setdefault("pesos", []).append(dia.instrumento_letra(letras[t], peso))
        elif dia.serie(f"px:{t}"):
            local = dia.paneles["arg_cedears"].get(t)
            dentro.setdefault(f["clase"], []).append(
                {
                    "ticker": t,
                    "q": peso,
                    "precio_ars": local["c"] if local else None,
                    "unidad": "CEDEAR",
                    "volumen_ars": dia.volumen_ars("arg_cedears", t, 1),
                }
            )
    for lista in dentro.values():
        total = sum(i["q"] for i in lista)
        for i in lista:
            i["q"] /= total
    return dentro


def inclinaciones(dia, dentro, meses, validacion):
    """{ticker: ajuste al rendimiento esperado}, solo con reglas que aprobaron la prueba a este plazo."""
    reglas = (validacion.get("reglas") or {}).get(str(meses)) or {}
    if validacion.get("inclinaciones_apagadas") or not any(r.get("aprobada") for r in reglas.values()):
        return {}
    from . import backtest
    from .analitica import metricas_serie

    cfg = dia.cfg["inclinacion"]
    anios = meses / 12
    tope = cfg["maximo_pp_anual"] / 100 * anios
    lideres = None
    if reglas.get("momentum_sectores", {}).get("aprobada"):
        historia = {s: dia.serie(f"px:{s}") for s in backtest.SECTORES}
        lideres = set(backtest.momentum_sectores(historia, {}))
    salida = {}
    for clase in ("mercado_amplio", "tecnologia_ia", "energia", "refugio"):
        for i in dentro.get(clase, []):
            t, total = i["ticker"], 0.0
            m = metricas_serie(dia.serie(f"px:{t}"))
            if reglas.get("tendencia", {}).get("aprobada") and m:
                total += cfg["fraccion"] * reglas["tendencia"]["exceso_anual"] * anios * (1 if m["tendencia"] else -1)
            sector = {"tecnologia_ia": "XLK", "energia": "XLE"}.get(clase)
            if lideres is not None and sector:
                signo = 1 if sector in lideres else -1
                total += cfg["fraccion"] * reglas["momentum_sectores"]["exceso_anual"] * anios * signo
            if total:
                salida[t] = max(-tope, min(tope, total))
    return salida


def _horizonte(dia, dentro, faltan, meses, validacion):
    tau = inclinaciones(dia, dentro, meses, validacion)
    esperados = {
        i["ticker"]: dia.esperado(c, i, meses, tau.get(i["ticker"], 0.0)) for c, lista in dentro.items() for i in lista
    }
    mu = {c: sum(i["q"] * esperados[i["ticker"]]["mu"] for i in lista) for c, lista in dentro.items()}
    factor = (validacion.get("factor") or {}).get(str(meses), 1.0)
    m = dia.matriz(dentro, meses, mu, factor)
    m["R"] = [[round(x, 6) for x in fila] for fila in m["R"]]
    return {
        "meses": meses,
        "dentro": dentro,
        "faltan": faltan,
        "esperados": esperados,
        "m": m,
        "mu": [round(mu.get(c, 0.0), 8) for c in CLASES],
        "tau": tau,
    }


def _evaluar(m, w, nivel):
    """Métricas de un reparto en % sobre los escenarios."""
    fracciones = [x / 100 for x in w]
    r = riesgo.rendimientos(m["R"], fracciones)
    salida = riesgo.metricas(r, m["p"], nivel)
    i = salida["peor"]
    salida["peor"] = {"nombre": m["nombres"][i], "valor": r[i]}
    aporte = riesgo.contribuciones(m["R"], m["p"], fracciones, nivel)
    salida["contribuciones"] = {c: aporte[k] for k, c in enumerate(CLASES) if w[k]}
    return salida


def _referencias(dia, h, cfg, largo, nivel):
    """Carteras conocidas, medidas con los mismos escenarios del plazo."""
    spy, p = h["m"]["extra"]["spy"], h["m"]["p"]
    rf = (1 + dia.irx / 100) ** (h["meses"] / 12) - 1
    salida = []
    for nombre, plan in cfg["perfiles"].items():
        partes = plan["referencia"]
        total = sum(partes.values())
        r = [(partes.get("SPY", 0) * x + partes.get("^IRX", 0) * rf) / total for x in spy]
        m = riesgo.metricas(r, p, nivel)
        texto = " + ".join(
            f"{num(v)}% {'S&P 500' if t == 'SPY' else 'letra del Tesoro de EE.UU.'}" for t, v in partes.items()
        )
        salida.append({"clave": nombre, "nombre": texto, "esperado": m["esperado"], "cvar": m["cvar"]})
    if all(not w or c in h["dentro"] for c, w in zip(CLASES, largo)):
        m = _evaluar(h["m"], largo, nivel)
        salida.append(
            {"clave": "largo", "nombre": "Tu plan de largo plazo", "esperado": m["esperado"], "cvar": m["cvar"]}
        )
    return salida


def _riesgo_pais_de_empate(dia, instrumento, meses):
    """Nivel de riesgo país al final del plazo con el que el bono no gana ni pierde."""
    costo = dia.costos["bonos_usd"]

    def resultado(salto):
        return (
            renta_fija.hpr(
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


def _perder_y_calendario(dia, h):
    """Por instrumento: qué tendría que pasar para perder y qué fechas importan."""
    meses, fin = h["meses"], comun.sumar_meses(dia.hoy, h["meses"])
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
                    vence = comun.a_fecha(i["vence"])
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
                pagos = [f for f in renta_fija.flujos(t, dia.datos_bonos) if dia.liq < f["fecha"] <= fin]
                fechas[t] = [
                    {
                        "fecha": f["fecha"].isoformat(),
                        "texto": f"{t} paga interés" + (" y capital" if f["capital"] else ""),
                    }
                    for f in pagos
                ]
    return perder, fechas


def seguimiento_de(paquete, horizonte, posiciones, metricas):
    """Calendario, "qué tendría que pasar para perder" y disparadores de revisión de un reparto."""
    h = str(horizonte)
    tickers = [p["ticker"] for p in posiciones]
    perder = [paquete["perder"][h][t] for t in tickers if t in paquete["perder"][h]]
    calendario = [e for t in tickers for e in paquete["calendario"][h].get(t, [])]
    hoy = comun.a_fecha(paquete["fecha"])
    fin = comun.sumar_meses(hoy, horizonte)
    calendario += [
        {"fecha": comun.sumar_meses(hoy, m).isoformat(), "texto": "Revisión mensual del plan"}
        for m in range(1, horizonte)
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
            "valor": metricas["var"],
            "texto": f"El plan acumula una pérdida en dólares mayor al {pct(max(metricas['var'], 0))}.",
        }
    )
    for t in tickers:
        for e in paquete["calendario"][h].get(t, []):
            if e["texto"].startswith("Vence"):
                disparadores.append({"tipo": "vencimiento", "valor": e["fecha"], "ticker": t, "texto": f"Venció {t}."})
    return {"perder": perder, "calendario": calendario, "disparadores": disparadores}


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
    metricas = _evaluar(escenarios, w, paquete["nivel"])
    infracciones = [] if plan == "largo" and manual is None else pl.cumple(w, limites)
    if tope is not None and metricas["cvar"] > tope + 1e-9:
        infracciones.append(
            {
                "clave": "cvar",
                "valor": metricas["cvar"],
                "limite": tope,
                "texto": f"Pérdida en el peor 5% de {pct(metricas['cvar'])}: el máximo es {pct(tope)}.",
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
    compras, sin_asignar = cartera.compras(posiciones, monto, {p["ticker"]: p["precio"] for p in posiciones})
    limite_orden = paquete["liquidez_orden_pct"] / 100
    for c in compras:
        volumen = paquete["instrumentos"][c["ticker"]]["volumen_ars"]
        if volumen and c["monto"] > limite_orden * volumen:
            salida["avisos"].append(f"Orden grande para la liquidez de {c['ticker']}: conviene dividirla.")
    con_unidades = [c for c in compras if c["ticker"] != LIQUIDEZ]
    if con_unidades and not any(c["cantidad"] for c in con_unidades):
        salida["avisos"].append("El monto no alcanza para ninguna unidad: queda líquido.")
    costo = sum(p["peso"] / 100 * paquete["instrumentos"][p["ticker"]]["costo"] for p in posiciones)
    return {
        **salida,
        "estado": "ok",
        "motivo": "",
        "clases": {c: w[k] for k, c in enumerate(CLASES) if w[k] > 0},
        "infracciones": infracciones,
        "metricas": metricas,
        "posiciones": posiciones,
        "compras": compras,
        "sin_asignar": sin_asignar,
        "costo_estimado": costo * monto,
    }


def _union(limites):
    """Límites más laxos de todos los planes: la grilla se evalúa una vez por plazo."""
    return {
        "max_clase": {c: max(x["max_clase"][c] for x in limites) for c in CLASES},
        "renta_variable": max(x["renta_variable"] for x in limites),
        "argentina": max(x["argentina"] for x in limites),
        "tesoro": max(x["tesoro"] for x in limites),
        "liquidez_minima": min(x["liquidez_minima"] for x in limites),
    }


def fronteras(m, mu, dentro, cfg, perfil, preferido, nivel):
    """{perfil de riesgo: (límites, repartos evaluados que los cumplen, frontera)} de un plazo.

    La usan los planes de hoy y la prueba histórica: las dos deciden exactamente igual."""
    ev = pl.Evaluador(m, mu, nivel)
    limites = {n: pl.limites(p["limites"], perfil, dentro) for n, p in cfg["perfiles"].items()}
    grilla = cfg["grilla"]
    puntos = pl.grilla(ev, _union(list(limites.values())), grilla["paso_grueso"])
    salida = {}
    for nombre, lim in limites.items():
        propios = {w: v for w, v in puntos.items() if not pl.cumple(w, lim)}
        curva = pl.refinar(propios, ev, lim, preferido, grilla["paso_fino"], grilla["vueltas_max"])
        salida[nombre] = (lim, propios, pl.adelgazar(curva, grilla["puntos_frontera_max"]))
    return salida


def _planes_del_plazo(h, cfg, perfil, referencias, preferido, nivel):
    """Frontera, límites, topes y sensibilidad de cada perfil de riesgo para un plazo."""
    m = h["m"]
    deltas = []
    for k in range(len(CLASES)):
        media = sum(p * fila[k] for p, fila in zip(m["p"], m["R"]))
        desvio = math.sqrt(sum(p * (fila[k] - media) ** 2 for p, fila in zip(m["p"], m["R"])))
        deltas.append(desvio / math.sqrt(max(m["independientes"], 1)))
    robustez = cfg["robustez_pp"] / 100
    salida = {}
    for nombre, (lim, propios, curva) in fronteras(m, h["mu"], h["dentro"], cfg, perfil, preferido, nivel).items():
        referencia = next(r for r in referencias if r["clave"] == nombre)
        tope = referencia["cvar"]
        elegido = pl.elegir(curva, tope, robustez)
        motivo, sensibilidad = "", None
        if not curva:
            motivo = "Ningún reparto cumple los límites con los instrumentos disponibles hoy."
        elif elegido is None:
            motivo = (
                f"Ni el reparto menos riesgoso entra en el tope: pierde {pct(curva[0][2])} en el peor 5% y "
                f"el tope ({referencia['nombre']}) es {pct(tope)}."
            )
        else:
            sensibilidad = pl.sensibilidad(
                propios, tope, robustez, deltas, preferido, elegido[0], cfg["sensibilidad_pp"]
            )
        salida[nombre] = {
            "limites": lim,
            "motivo": motivo,
            "sensibilidad": sensibilidad,
            "frontera": [{"w": list(w), "esperado": e, "cvar": r} for w, e, r in curva],
            "topes": {
                "minimo": curva[0][2] if curva else None,
                "maximo": tope,
                "defecto": tope,
                "referencia": referencia["nombre"],
            },
        }
    return salida


def _avisos_del_plan(dia, h, nombre, cfg, datos, resultado, validacion):
    avisos = list(dia.avisos)
    permitido = cfg["perfiles"][nombre]["limites"]
    for clase, motivo in h["faltan"].items():
        if permitido.get(clase, 100) > 0:
            avisos.append(f"{pl.NOMBRES[clase]} quedó afuera: {motivo}")
    s = datos["sensibilidad"]
    if s and not s["estable"]:
        avisos.append(
            f"Plan sensible a los supuestos: si {s['por'][0].lower() + s['por'][1:]}, algún peso cambia "
            f"{num(s['mayor_cambio_pp'])} puntos."
        )
    if validacion["estado"] == "sin_validar":
        avisos.append("El planificador todavía no pasó la prueba histórica.")
    else:
        for r in validacion["resultados"]:
            if r["perfil"] == nombre and r["horizonte"] == h["meses"]:
                avisos += r["avisos"]
    if any(c in resultado["clases"] for c in pl.ARGENTINA):
        avisos.append("La parte argentina tiene poca historia y cambios de reglas: evidencia débil.")
    avisos.append("No se calculan impuestos.")
    return avisos + resultado["avisos"]


def _precio_de_seguimiento(dia, clase, instrumento):
    """Con qué precio se medirá después el resultado: en dólares, salvo lo que rinde en pesos."""
    t = instrumento["ticker"]
    if clase == "bonos_usd":
        return {"precio": instrumento["precio_usd"], "moneda": "USD"}
    if clase == "pesos":
        return {"precio": instrumento["precio_ars"], "moneda": "ARS"}
    if clase in ("liquidez", "dolares"):
        return {"precio": 1.0, "moneda": "ARS" if clase == "liquidez" else "USD"}
    serie = dia.serie_usd(t, clase)
    return {"precio": serie[-1][1] if serie else None, "moneda": "USD"}


def _sin_datos(cfg, hoy, motivo, monto):
    paquete = {"estado": "sin_plan", "motivo": motivo, "fecha": hoy.isoformat(), "version_motor": pl.VERSION_MOTOR}
    paquete["huella"] = huella(paquete)
    planes = [
        {
            "perfil": p,
            "plan": p,
            "horizonte": h,
            "monto": monto,
            "estado": "sin_plan",
            "motivo": motivo,
            "fecha": paquete["fecha"],
            "huella": paquete["huella"],
            "version_motor": pl.VERSION_MOTOR,
            "clases": {},
            "posiciones": [],
            "metricas": None,
            "avisos": [],
        }
        for p in cfg["perfiles"]
        for h in cfg["horizontes"]
    ]
    return {"paquete": paquete, "planes": planes}


def generar(base, perfil=None, cfg=None, largo_filas=None, monto=None, validacion=None):
    """{"paquete", "planes"}. Con las mismas entradas el resultado es idéntico."""
    perfil = perfil or comun.perfil()
    cfg = cfg or planes_config.cargar()
    validacion = validacion or {"estado": "sin_validar"}
    monto = monto or perfil["aporte_mensual_ars"]
    dia = mercado_plan.Dia(base, perfil, cfg)
    motivo = dia.faltantes_criticos()
    if motivo:
        return _sin_datos(cfg, dia.hoy, motivo, monto)
    nivel = cfg["nivel_cvar"]
    if largo_filas is None:
        largo_filas = cartera.construir(perfil, dia.bonos, dia.pesos["letras"])[0]
    largo = pesos_por_clase(largo_filas)
    try:
        horizontes = {h: _horizonte(dia, *dia.instrumentos(h), h, validacion) for h in cfg["horizontes"]}
        horizontes[MESES_LARGO] = _horizonte(dia, _dentro_largo(dia, largo_filas), {}, MESES_LARGO, {})
    except ValueError as e:
        return _sin_datos(cfg, dia.hoy, str(e), monto)

    paquete = {
        "estado": "ok",
        "motivo": "",
        "fecha": dia.hoy.isoformat(),
        "version_motor": pl.VERSION_MOTOR,
        "ccl": dia.ccl[-1][1],
        "monto": monto,
        "nivel": nivel,
        "robustez": cfg["robustez_pp"] / 100,
        "liquidez_orden_pct": cfg["liquidez_orden_pct_volumen"],
        "aviso": AVISO,
        "avisos": dia.avisos,
        "clases": [{"clave": c, "nombre": pl.NOMBRES[c]} for c in CLASES],
        "largo": largo,
        "validacion": validacion,
        "instrumentos": {},
        "dentro_de_clase": {},
        "escenarios": {},
        "esperado": {},
        "limites": {},
        "frontera": {},
        "topes": {},
        "referencias": {},
        "expectativas": {},
        "perder": {},
        "calendario": {},
        "plan": {},
        "seguimiento": {},
        "r_pesos": {},
    }
    for meses, h in horizontes.items():
        clave = str(meses)
        m = h["m"]
        paquete["escenarios"][clave] = {
            "R": m["R"],
            "p": m["p"],
            "nombres": m["nombres"],
            "historicos": m["historicos"],
            "desde": m["desde"],
        }
        paquete["esperado"][clave] = h["mu"]
        paquete["expectativas"][clave] = {
            t: {k: e[k] for k in ("mu", "componentes", "confianza", "fuentes", "texto")}
            for t, e in h["esperados"].items()
        }
        paquete["perder"][clave], paquete["calendario"][clave] = _perder_y_calendario(dia, h)
        paquete["r_pesos"][clave] = {t: e["r_pesos"] for t, e in h["esperados"].items() if "r_pesos" in e}
        for clase, lista in h["dentro"].items():
            for i in lista:
                paquete["instrumentos"][i["ticker"]] = {
                    "clase": clase,
                    "precio": i["precio_ars"],
                    "unidad": i["unidad"],
                    "volumen_ars": i["volumen_ars"],
                    "costo": dia.costos[mercado_plan.GRUPO_COSTO[clase]],
                }
                paquete["seguimiento"][i["ticker"]] = _precio_de_seguimiento(dia, clase, i)
        paquete["referencias"][clave] = _referencias(dia, h, cfg, largo, nivel)

    def dentro_de(h):
        return {c: {i["ticker"]: i["q"] for i in lista} for c, lista in h["dentro"].items()}

    preferido = tuple(largo)
    for meses in cfg["horizontes"]:
        h, clave = horizontes[meses], str(meses)
        for nombre, datos in _planes_del_plazo(h, cfg, perfil, paquete["referencias"][clave], preferido, nivel).items():
            paquete["dentro_de_clase"].setdefault(nombre, {})[clave] = dentro_de(h)
            for campo in ("limites", "frontera", "topes"):
                paquete[campo].setdefault(nombre, {})[clave] = datos[campo]
            paquete["plan"].setdefault(nombre, {})[clave] = {
                "motivo": datos["motivo"],
                "sensibilidad": datos["sensibilidad"],
            }
    h = horizontes[MESES_LARGO]
    clave = str(MESES_LARGO)
    paquete["dentro_de_clase"]["largo"] = {clave: dentro_de(h)}
    paquete["limites"]["largo"] = {clave: pl.limites({}, perfil, h["dentro"])}
    paquete["topes"]["largo"] = {clave: {"minimo": None, "maximo": None, "defecto": None, "referencia": ""}}

    planes = []
    for meses in cfg["horizontes"]:
        h, clave = horizontes[meses], str(meses)
        for nombre in cfg["perfiles"]:
            r = calcular(paquete, nombre, meses, monto)
            datos = paquete["plan"][nombre][clave]
            r["avisos"] = _avisos_del_plan(dia, h, nombre, cfg, datos, r, validacion)
            relevantes = [c for c in h["faltan"] if cfg["perfiles"][nombre]["limites"].get(c, 100) > 0]
            if r["estado"] == "ok" and relevantes:
                r["estado"] = "parcial"
            datos["estado"], datos["avisos"] = r["estado"], r["avisos"]
            if r["posiciones"]:
                r.update(seguimiento_de(paquete, meses, r["posiciones"], r["metricas"]))
                for p in r["posiciones"]:
                    p["motivo"] = f"{p['motivo']}. {paquete['expectativas'][clave][p['ticker']]['texto']}"
            planes.append(
                {
                    "perfil": nombre,
                    **r,
                    "fecha": paquete["fecha"],
                    "version_motor": pl.VERSION_MOTOR,
                    "r_pesos": {
                        p["ticker"]: paquete["r_pesos"][clave][p["ticker"]]
                        for p in r["posiciones"]
                        if p["ticker"] in paquete["r_pesos"][clave]
                    },
                    "expectativas": {p["ticker"]: paquete["expectativas"][clave][p["ticker"]] for p in r["posiciones"]},
                    "frontera": paquete["frontera"][nombre][clave],
                    "referencias": paquete["referencias"][clave],
                    "sensibilidad": datos["sensibilidad"],
                    "validacion": validacion,
                }
            )
    paquete["huella"] = huella(paquete)
    for p in planes:
        p["huella"] = paquete["huella"]
    return {"paquete": paquete, "planes": planes}
