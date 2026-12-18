"""Armado del paquete de planes y fronteras de riesgo/rendimiento."""

import math

import numpy as np

from inversor.dominio.cartera.asignacion import LIQUIDEZ, construir
from inversor.dominio.planes import planificador as pl
from inversor.dominio.planes.calculo import (
    AVISO,
    MESES_LARGO,
    calcular,
    huella,
    perder_y_calendario,
    pesos_por_clase,
    referencias,
    seguimiento_de,
)
from inversor.dominio.planes.escenarios_plan import GRUPO_COSTO
from inversor.dominio.reglas.backtest import SECTORES, momentum_sectores
from inversor.dominio.renta_variable.metricas import metricas_serie
from inversor.dominio.riesgo.bootstrap import remuestrear_estacionario
from inversor.dominio.riesgo.escenarios import CLASES
from inversor.dominio.riesgo.medidas import rendimientos
from inversor.nucleo.formato import num, pct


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
    cfg = dia.cfg["inclinacion"]
    anios = meses / 12
    tope = cfg["maximo_pp_anual"] / 100 * anios
    lideres = None
    if reglas.get("momentum_sectores", {}).get("aprobada"):
        historia = {s: dia.serie(f"px:{s}") for s in SECTORES}
        lideres = set(momentum_sectores(historia, {}))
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


def _planes_del_plazo(h, cfg, perfil, refs, preferido, nivel):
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
        referencia = next(r for r in refs if r["clave"] == nombre)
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


def macro_del_plazo(dia, meses):
    """Inflación y suba del dólar que el modelo espera hasta el plazo: para medir contra la inflación."""
    inflacion = (1 + dia.inflacion_mensual) ** meses - 1
    escenarios = dia.escenarios_dolar(meses)
    return {
        "inflacion": inflacion,
        "dolar": sum(q * d for _, q, d in escenarios),
        "escenarios": [{"nombre": n, "p": q, "suba": d} for n, q, d in escenarios],
        "fuente": "REM del BCRA (inflación mensual esperada) y escenarios del dólar de planes.json y del perfil",
    }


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


def generar(dia, perfil, cfg, largo_filas=None, monto=None, validacion=None):
    """{"paquete", "planes"}. Con las mismas entradas el resultado es idéntico."""
    validacion = validacion or {"estado": "sin_validar"}
    monto = monto or perfil["aporte_mensual_ars"]
    motivo = dia.faltantes_criticos()
    if motivo:
        return _sin_datos(cfg, dia.hoy, motivo, monto)
    nivel = cfg["nivel_cvar"]
    if largo_filas is None:
        largo_filas = construir(perfil, dia.bonos, dia.pesos["letras"])[0]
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
        "macro": {},
    }
    for meses, h in horizontes.items():
        clave = str(meses)
        m = h["m"]
        paquete["macro"][clave] = macro_del_plazo(dia, meses)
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
        paquete["perder"][clave], paquete["calendario"][clave] = perder_y_calendario(dia, h)
        paquete["r_pesos"][clave] = {t: e["r_pesos"] for t, e in h["esperados"].items() if "r_pesos" in e}
        for clase, lista in h["dentro"].items():
            for i in lista:
                paquete["instrumentos"][i["ticker"]] = {
                    "clase": clase,
                    "precio": i["precio_ars"],
                    "unidad": i["unidad"],
                    "volumen_ars": i["volumen_ars"],
                    "costo": dia.costos[GRUPO_COSTO[clase]],
                }
                paquete["seguimiento"][i["ticker"]] = _precio_de_seguimiento(dia, clase, i)
        paquete["referencias"][clave] = referencias(dia, h, cfg, largo, nivel)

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
            rango_cal = None
            esc = paquete["escenarios"].get(clave)
            if r["metricas"] and esc and int(esc.get("historicos") or 0) >= 12:
                w_plan = [r["clases"].get(c, 0) / 100 for c in CLASES]
                r_hist = np.asarray(rendimientos(esc["R"][: esc["historicos"]], w_plan), dtype=np.float64)
                muestra = remuestrear_estacionario(
                    r_hist, n_meses=1, n_caminos=1200, bloque_medio=6.0, semilla=7, incertidumbre_parametros=True
                )[:, 0]
                despl = muestra + (float(r["metricas"]["esperado"]) - float(np.mean(r_hist)))
                rango_cal = {
                    "p10": float(np.percentile(despl, 10)),
                    "p90": float(np.percentile(despl, 90)),
                    "metodo": "bootstrap_estacionario_incertidumbre",
                }
            planes.append(
                {
                    "perfil": nombre,
                    **r,
                    "rango_calibrado": rango_cal,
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
