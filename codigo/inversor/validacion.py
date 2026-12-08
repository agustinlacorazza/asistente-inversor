"""Prueba histórica del planificador completo (doc 12 §8).

En cada fin de mes del pasado decide solo con datos hasta esa fecha, con las mismas funciones que el plan de
hoy, y mide qué pasó en los meses siguientes. Lo que no tiene historia se sustituye y se dice:

- bonos: uno sintético (Tesoro de EE.UU. a 5 años más riesgo país, con la duración de los de hoy); el resultado
  usa los precios reales de los bonos de hoy cuando existen;
- letras y caución: la BADLAR de esa fecha;
- volumen y precios locales: no hacen falta, se mide en dólares.

Los parámetros están fijados en la configuración antes de correr la prueba: no se eligen mirando el resultado.
"""

import math
from bisect import bisect_right
from datetime import date, timedelta

from . import (
    analitica,
    backtest,
    cartera,
    comun,
    db,
    escenarios,
    expectativas,
    mercado_plan,
    planes,
    planes_config,
    renta_fija,
    riesgo,
)
from . import planificador as pl
from .comun import num, pct, valor_en
from .escenarios import CLASES

CHI2_95 = 3.841  # un grado de libertad
MINIMO_INDEPENDIENTES = 20
MINIMO_DECISIONES = 12
FACTORES = [round(1 + i / 10, 1) for i in range(21)]  # 1,0 a 3,0
RENTA = ("mercado_amplio", "tecnologia_ia", "energia", "refugio", "cripto")
REGLAS = ("tendencia", "momentum_sectores")


def kupiec(excesos, n, p=0.05):
    """Razón de verosimilitud: ¿la proporción de excesos es compatible con p?"""
    if not n:
        return 0.0
    observada = excesos / n

    def log(prob):
        total = 0.0
        if excesos:
            total += excesos * math.log(prob)
        if n - excesos:
            total += (n - excesos) * math.log(1 - prob)
        return total

    return -2 * (log(p) - log(observada))


def pasa_kupiec(excesos, n, p=0.05):
    """Solo se corrige si hubo de más: menos excesos que los previstos es errar del lado prudente."""
    return not n or excesos / n <= p or kupiec(excesos, n, p) <= CHI2_95


def _caida(rendimientos):
    valor, pico, peor = 1.0, 1.0, 0.0
    for r in rendimientos:
        valor *= 1 + r
        pico = max(pico, valor)
        peor = min(peor, valor / pico - 1)
    return peor


class Historia:
    """Todo lo que la prueba necesita, leído una sola vez. Cada decisión mira solo hasta su fecha."""

    def __init__(self, base, perfil, cfg):
        self.perfil, self.cfg = perfil, cfg
        universo = comun.config("universo")
        self.datos_bonos = comun.config("bonos")
        self.spy = db.leer_serie(base, "px:SPY", hasta=comun.hoy())
        self.irx = db.leer_serie(base, "px:^IRX")
        self.fvx = db.leer_serie(base, "px:^FVX")
        self.ccl = db.leer_serie(base, "dolar:ccl")
        self.riesgo_pais = db.leer_serie(base, "riesgo_pais")
        self.badlar = db.leer_serie(base, "bcra:badlar")
        self.rem = db.leer_serie(base, "bcra:rem_12m")
        self.banda = db.leer_serie(base, "bcra:banda_superior")
        # {clase: [(parte, serie en dólares)]}
        self.canastas = {}
        for clase, vehiculos in perfil["vehiculos"].items():
            self.canastas[clase] = [(p, self._usd(base, t)) for t, p in vehiculos.items() if p > 0]
        self.canastas["cripto"] = [(1, self._usd(base, "IBIT"))]
        acciones = []
        for ticker in universo["acciones_ar"]:
            if ticker in universo["adr_usd"]:
                serie = db.leer_serie(base, f"adr:{ticker}")
            else:
                serie = analitica.en_dolares(db.leer_serie(base, f"ar:{ticker}"), self.ccl)
            if serie:
                acciones.append((1, serie))
        self.canastas["acciones_ar"] = acciones
        self.canastas = {c: [(p, s) for p, s in lista if s] for c, lista in self.canastas.items()}
        self.canastas = {c: lista for c, lista in self.canastas.items() if lista}
        for clase, lista in self.canastas.items():
            total = sum(p for p, _ in lista)
            self.canastas[clase] = [(p / total, s) for p, s in lista]
        self.fines = backtest.fines_de_mes(self.spy)
        liq = renta_fija.liquidacion(comun.hoy(), self.datos_bonos["feriados_fijos"])
        analizados = analitica.bonos(base, liq)[0]
        self.bonos = {}  # horizonte -> (duración promedio, {ticker: precios históricos})
        for h in cfg["horizontes"]:
            reglas = dict(perfil["bonos"], duracion_maxima=cfg["duracion_maxima_bonos"][str(h)])
            elegidos = cartera.elegir_bonos(analizados, reglas)
            if elegidos:
                self.bonos[h] = (
                    sum(b["duracion"] for b in elegidos) / len(elegidos),
                    {b["ticker"]: db.leer_serie(base, f"bono:{b['ticker']}") for b in elegidos},
                )
        costo = cfg["costos_ida_y_vuelta_pct"]
        respaldo = 2 * perfil["backtest"]["costo_por_operacion_pct"]
        self.costo = {
            c: (respaldo if costo.get(g) is None else costo[g]) / 100 for c, g in mercado_plan.GRUPO_COSTO.items()
        }
        prima = cfg["prima_acciones"]["valor_anual_pct"]
        self.prima = None if prima is None else prima / 100
        self._ventanas, self._betas = {}, {}

    def _usd(self, base, ticker):
        propia = db.leer_serie(base, f"px:{ticker}")
        sustituto = self.cfg["sustitutos"].get(ticker)
        return escenarios.empalmar(propia, db.leer_serie(base, f"px:{sustituto}")) if sustituto else propia

    def inicio(self):
        if self.cfg["inicio_comun"]:
            return comun.a_fecha(self.cfg["inicio_comun"])
        series = [self.spy, self.ccl, self.riesgo_pais]
        series += [s for c in RENTA for _, s in self.canastas.get(c, [])]
        return max(s[0][0] for s in series if s)

    def canasta(self, clase, desde, hasta):
        cambios = [(q, escenarios.cambio(s, desde, hasta)) for q, s in self.canastas[clase]]
        con_dato = [(q, c) for q, c in cambios if c is not None]
        if not con_dato or (clase != "acciones_ar" and len(con_dato) < len(cambios)):
            return None
        return sum(q * c for q, c in con_dato) / sum(q for q, _ in con_dato)

    def ventana(self, desde, hasta):
        """Lo que pasó entre dos fines de mes. No depende de la fecha de decisión."""
        clave = desde, hasta
        if clave not in self._ventanas:
            fila = {c: self.canasta(c, desde, hasta) for c in self.canastas}
            fila["spy"] = escenarios.cambio(self.spy, desde, hasta)
            fila["dolar"] = escenarios.cambio(self.ccl, desde, hasta)
            antes, despues = valor_en(self.riesgo_pais, desde), valor_en(self.riesgo_pais, hasta)
            fila["rp"] = None if antes is None or despues is None else (despues - antes) / 10000
            self._ventanas[clave] = fila
        return self._ventanas[clave]

    def beta(self, clase, t):
        if (clase, t) not in self._betas:
            total = 0.0
            for q, serie in self.canastas[clase]:
                b = expectativas.beta(serie[: bisect_right(serie, (t, math.inf))], self.spy, t)
                total += q * (1.0 if b is None else b)
            self._betas[clase, t] = total
        return self._betas[clase, t]

    def dolar_esperado(self, t, meses):
        """Escenarios del CCL como se habrían armado en `t`."""
        p = self.perfil["proyecciones"]
        publicado = valor_en(self.rem, t - timedelta(days=7), 70)
        anual = valor_en(self.ccl, t - timedelta(days=365))
        if publicado is not None:
            mensual = (1 + publicado / 100) ** (1 / 12) - 1
        else:
            mensual = (valor_en(self.ccl, t) / anual) ** (1 / 12) - 1 if anual else 0.02
        conocida = self.banda[: bisect_right(self.banda, (t, math.inf))]
        if conocida:  # solo lo publicado hasta `t`, extrapolado con su ritmo
            desde, anterior = conocida[-min(30, len(conocida))]
            ultima, valor = conocida[-1]
            diario = (valor / anterior) ** (1 / max((ultima - desde).days, 1))
            techo = valor * diario ** (comun.sumar_meses(t, meses) - ultima).days / valor_en(self.ccl, t) - 1
        else:  # sin banda en esa época: el percentil 80 de las subas pasadas del plazo
            subas = sorted(
                f["dolar"]
                for f in (
                    self.ventana(a, b)
                    for a, b in escenarios.ventanas([d for d in self.fines if d >= self.inicio()], meses, t)
                )
                if f["dolar"] is not None
            )
            techo = subas[int(0.8 * (len(subas) - 1))] if subas else (1 + mensual) ** meses - 1
        return expectativas.ccl_escenarios(p["escenarios_pesos"], meses, mensual, techo, p["salto_cambiario_pct"] / 100)

    # ---------- una decisión ----------

    def decidir(self, t, meses, preferido):
        """El plan que habría salido el día `t` para `meses` meses, o None si faltan datos."""
        h = meses / 12
        irx, fvx = valor_en(self.irx, t), valor_en(self.fvx, t)
        rp, badlar = valor_en(self.riesgo_pais, t), valor_en(self.badlar, t, 20)
        if irx is None or valor_en(self.ccl, t) is None:
            return None
        inicio = self.inicio()
        fines = [d for d in self.fines if inicio <= d <= t]
        ventanas = [(a, b, self.ventana(a, b)) for a, b in escenarios.ventanas(fines, meses)]
        rf = (1 + irx / 100) ** h - 1
        clases = [
            c
            for c in RENTA
            if c in self.canastas
            and all(valor_en(s, t) is not None and s[0][0] <= inicio + timedelta(days=40) for _, s in self.canastas[c])
        ]
        if "acciones_ar" in self.canastas:
            clases.append("acciones_ar")
        mu, dentro, columnas = {}, {}, {}
        bonos = self.bonos.get(meses) if fvx is not None and rp is not None else None
        r_pesos = None if badlar is None else expectativas.rendimiento_caucion(badlar / 100, meses)
        filas = [
            (a, b, f)
            for a, b, f in ventanas
            if f["spy"] is not None
            and f["dolar"] is not None
            and f["rp"] is not None
            and all(f[c] is not None for c in clases)
        ]
        if len(filas) < MINIMO_DECISIONES:
            return None
        for clase in clases:
            columnas[clase] = [f[clase] for _, _, f in filas]
            if clase in ("refugio", "cripto") or self.prima is None:
                mu[clase] = rf - self.costo[clase]
            else:
                mu[clase] = rf + self.beta(clase, t) * self.prima * h - self.costo[clase]
            partes = self.perfil["vehiculos"].get(clase)
            if clase == "acciones_ar":
                n = self.cfg["acciones_ar_cantidad"]
                dentro[clase] = [{"q": 1 / n}] * n
            elif partes:
                total = sum(partes.values())
                dentro[clase] = [{"q": p / total} for p in partes.values() if p > 0]
            else:
                dentro[clase] = [{"q": 1.0}]
        carry = None
        if bonos:
            duracion = bonos[0]
            carry = (1 + fvx / 100 + rp / 10000) ** h - 1
            p = self.perfil["proyecciones"]
            perdida = expectativas.perdida_esperada(
                p["probabilidad_default_anual_pct"] / 100, p["recupero_pct"] / 100, meses
            )
            columnas["bonos_usd"] = [max(-1.0, carry - duracion * f["rp"]) for _, _, f in filas]
            mu["bonos_usd"] = carry - perdida - self.costo["bonos_usd"]
            dentro["bonos_usd"] = [{"q": 1 / len(bonos[1])}] * len(bonos[1])
        if r_pesos is not None:
            dolar = self.dolar_esperado(t, meses)
            for clase in ("pesos", "liquidez"):
                columnas[clase] = [(1 + r_pesos) / (1 + f["dolar"]) - 1 for _, _, f in filas]
                mu[clase] = expectativas.pesos_en_dolares(r_pesos, dolar, self.costo[clase])
                dentro[clase] = [{"q": 1.0}]
        if self.cfg["permitir_dolares"]:
            columnas["dolares"] = [0.0] * len(filas)
            mu["dolares"] = -self.costo["dolares"]
            dentro["dolares"] = [{"q": 1.0}]
        spy = [f["spy"] for _, _, f in filas]
        estres = self._estres(t, meses, columnas, spy, r_pesos)
        mu_spy = expectativas.accion(rf, 1.0, self.prima, meses, self.costo["mercado_amplio"])
        m = escenarios.matriz(
            columnas,
            [f"{a:%m/%Y}" for a, _, _ in filas],
            estres,
            self.cfg["peso_estres_pct"] / 100,
            mu,
            extra={"spy": (spy, [f["spy"] for _, f in estres], mu_spy)},
        )
        vector = [mu.get(c, 0.0) for c in CLASES]
        nivel = self.cfg["nivel_cvar"]
        resultados = planes.fronteras(m, vector, dentro, self.cfg, self.perfil, preferido, nivel)
        salida = {}
        for nombre, (_, _, curva) in resultados.items():
            partes = self.cfg["perfiles"][nombre]["referencia"]
            total = sum(partes.values())
            serie_ref = [(partes.get("SPY", 0) * x + partes.get("^IRX", 0) * rf) / total for x in m["extra"]["spy"]]
            tope = riesgo.cvar(serie_ref, m["p"], nivel)
            elegido = pl.elegir(curva, tope, self.cfg["robustez_pp"] / 100)
            if elegido is None:
                salida[nombre] = {"w": None, "tope": tope}
                continue
            w = elegido[0]
            metricas = riesgo.metricas(riesgo.rendimientos(m["R"], [x / 100 for x in w]), m["p"], nivel)
            salida[nombre] = {
                "w": w,
                "tope": tope,
                **{k: metricas[k] for k in ("esperado", "var", "cvar", "p10", "p90")},
            }
        return {"fecha": t, "planes": salida, "rf": rf, "r_pesos": r_pesos, "carry": carry}

    def _estres(self, t, meses, columnas, spy, r_pesos):
        """Solo los episodios ya terminados en `t`, más el incumplimiento."""
        p = self.perfil["proyecciones"]
        peores = {c: min(v) for c, v in columnas.items()}
        salida = []
        for e in p.get("estres", []):
            anio, mes = int(e["desde"][:4]), int(e["desde"][5:7])
            desde = date(anio, mes, 1) - timedelta(days=1)
            hasta = comun.sumar_meses(date(int(e["hasta"][:4]), int(e["hasta"][5:7]), 1), 1) - timedelta(days=1)
            if hasta > t:
                continue
            fines = [d for d in self.fines if desde - timedelta(days=7) <= d <= hasta]
            tramos = [x for x in escenarios.ventanas(fines, meses) if escenarios.cambio(self.spy, *x) is not None]
            if tramos:
                desde, hasta = min(tramos, key=lambda x: escenarios.cambio(self.spy, *x))
            fila = {"spy": escenarios.cambio(self.spy, desde, hasta)}
            for clase in columnas:
                if clase == "dolares":
                    fila[clase] = 0.0
                elif clase == "bonos_usd":
                    fila[clase] = e["bonos_pct"] / 100
                elif clase in ("pesos", "liquidez"):
                    fila[clase] = e["pesos_pct"] / 100
                else:
                    fila[clase] = self.canasta(clase, desde, hasta)
            peor = {**peores, "spy": min(spy)}
            salida.append((e["nombre"], {c: peor[c] if v is None else v for c, v in fila.items()}))
        caida = {"spy": min(spy)}
        for clase in columnas:
            if clase == "dolares":
                caida[clase] = 0.0
            elif clase == "bonos_usd":
                caida[clase] = p["recupero_pct"] / 100 - 1
            elif clase in ("pesos", "liquidez"):
                caida[clase] = (1 + r_pesos) / (1 + p["salto_cambiario_pct"] / 100) - 1
            else:
                caida[clase] = peores[clase]
        salida.append(("Incumplimiento", caida))
        return salida

    # ---------- qué pasó ----------

    def realizado(self, decision, meses, fin):
        """({clase: rendimiento neto en dólares}, ¿bonos reales?) entre la decisión y `fin`."""
        t = decision["fecha"]
        f = self.ventana(t, fin)
        bruto = {c: f[c] for c in self.canastas}
        bruto["spy"] = f["spy"]
        bruto["dolares"] = 0.0
        reales = False
        if decision["carry"] is not None:
            duracion, precios = self.bonos[meses]
            propios = []
            for ticker, serie in precios.items():
                antes, despues = valor_en(serie, t), valor_en(serie, fin)
                if antes and despues:
                    cobrado = sum(
                        x["interes"] + x["capital"]
                        for x in renta_fija.flujos(ticker, self.datos_bonos)
                        if t < x["fecha"] <= fin
                    )
                    propios.append((despues + cobrado) / antes - 1)
            reales = len(propios) == len(precios)
            if reales:
                bruto["bonos_usd"] = sum(propios) / len(propios)
            elif f["rp"] is not None:
                bruto["bonos_usd"] = max(-1.0, decision["carry"] - duracion * f["rp"])
        if decision["r_pesos"] is not None and f["dolar"] is not None:
            bruto["pesos"] = bruto["liquidez"] = (1 + decision["r_pesos"]) / (1 + f["dolar"]) - 1
        neto = {c: None if v is None else v - self.costo.get(c, 0) for c, v in bruto.items()}
        neto["spy"] = None if f["spy"] is None else f["spy"] - self.costo["mercado_amplio"]
        return neto, reales


def decisiones(base, perfil, cfg, meses, historia=None, hasta=None, log=None):
    """Un registro por fin de mes: qué habría decidido cada perfil y qué pasó."""
    historia = historia or Historia(base, perfil, cfg)
    if not historia.spy or not historia.ccl or not historia.riesgo_pais or not historia.irx:
        return []
    desde = comun.sumar_meses(historia.inicio(), 12 * cfg["inicio_validacion_anios_despues"])
    preferido = tuple(perfil["asignacion"].get(c, 0) for c in CLASES)
    fines = historia.fines
    salida = []
    for i, t in enumerate(fines):
        if t < desde or i + meses >= len(fines) or (hasta and t > hasta):
            continue
        if log and t.month == 1:
            log(f"  prueba de planes a {meses} meses: {t.year}…")
        decision = historia.decidir(t, meses, preferido)
        if not decision:
            continue
        neto, reales = historia.realizado(decision, meses, fines[i + meses])
        for nombre, plan in decision["planes"].items():
            fila = {"fecha": t, "perfil": nombre, "horizonte": meses, "bonos_reales": reales, **plan}
            if plan["w"] is not None:
                pesos = [(c, w / 100) for c, w in zip(CLASES, plan["w"]) if w]
                if any(neto.get(c) is None for c, _ in pesos) or neto["spy"] is None:
                    continue
                fila["realizado"] = sum(w * neto[c] for c, w in pesos)
                partes = cfg["perfiles"][nombre]["referencia"]
                fila["referencia"] = (
                    partes.get("SPY", 0) * neto["spy"] + partes.get("^IRX", 0) * decision["rf"]
                ) / sum(partes.values())
            salida.append(fila)
    return salida


def resumir(filas, perfil_riesgo, meses, minimo_ganadas):
    """Los criterios del doc 12 §8 para un perfil y un plazo."""
    todas = [f for f in filas if f["perfil"] == perfil_riesgo]
    con = [f for f in todas if f["w"] is not None]
    r = {
        "perfil": perfil_riesgo,
        "horizonte": meses,
        "decisiones": len(con),
        "sin_plan": len(todas) - len(con),
        "avisos": [],
    }
    if len(con) < MINIMO_DECISIONES:
        r["estado"] = "sin_validar"
        r["avisos"].append("No hay historia suficiente para probar este plan.")
        return r
    sueltas = con[::meses]  # ventanas sin superponer

    def excesos(factor):
        # Agrandar los desvíos por `factor` mueve el VaR a factor · (VaR + E) − E.
        return sum(-f["realizado"] > factor * (f["var"] + f["esperado"]) - f["esperado"] for f in sueltas)

    factor = next((x for x in FACTORES if pasa_kupiec(excesos(x), len(sueltas))), FACTORES[-1])
    cobertura = sum(f["p10"] <= f["realizado"] <= f["p90"] for f in con) / len(con)
    ganadas = sum(f["realizado"] > f["referencia"] for f in con) / len(con)
    caida = _caida(f["realizado"] for f in sueltas)
    caida_referencia = _caida(f["referencia"] for f in sueltas)
    pasa_valor = ganadas * 100 >= minimo_ganadas and caida >= caida_referencia - 0.05
    r.update(
        independientes=len(sueltas),
        excesos_var=excesos(1.0),
        kupiec=kupiec(excesos(1.0), len(sueltas)),
        pasa_riesgo=factor == 1.0,
        factor=factor,
        cobertura=cobertura,
        pasa_cobertura=0.7 <= cobertura <= 0.9,
        ganadas=ganadas,
        pasa_valor=pasa_valor,
        caida=caida,
        caida_referencia=caida_referencia,
        medio=sum(f["realizado"] for f in con) / len(con),
        medio_referencia=sum(f["referencia"] for f in con) / len(con),
        peor=min(f["realizado"] for f in con),
        con_bonos_reales=sum(f["bonos_reales"] for f in con),
        desde=con[0]["fecha"].isoformat(),
        hasta=con[-1]["fecha"].isoformat(),
    )
    if factor != 1.0:
        r["avisos"].append(
            f"En la prueba histórica las pérdidas superaron lo previsto: los escenarios se agrandan "
            f"{num(factor, 1)} veces."
        )
    if not r["pasa_cobertura"]:
        r["avisos"].append(
            f"En la prueba, el rango del 10 al 90 acertó {pct(cobertura, 0)} de las veces (se espera entre 70% y 90%)."
        )
    if not pasa_valor:
        r["avisos"].append(
            f"En la prueba no mostró ventaja sobre su referencia (le ganó {pct(ganadas, 0)} de las "
            "veces): usalo como control de riesgo, no para ganar más."
        )
    if len(sueltas) < MINIMO_INDEPENDIENTES:
        r["avisos"].append(f"Solo {len(sueltas)} períodos independientes en la prueba: evidencia débil.")
    r["estado"] = (
        "inclinaciones_apagadas"
        if not pasa_valor
        else "evidencia_debil"
        if len(sueltas) < MINIMO_INDEPENDIENTES
        else "aprobado"
    )
    return r


def probar_reglas(base, perfil, meses):
    """Tendencia y rotación a este plazo, contra la asignación fija (sin ver el futuro y con costos)."""
    pesos = backtest.pesos_base(perfil)
    series = {
        t: db.leer_serie(base, f"px:{t}", hasta=comun.hoy()) for t in set(pesos) | set(backtest.SECTORES) | {"SPY"}
    }
    series = {t: s for t, s in series.items() if s}
    efectivo = db.leer_serie(base, "px:^IRX")
    nada = {n: {"aprobada": False, "exceso_anual": None, "ventanas_ganadas": None} for n in REGLAS}
    if not pesos or any(t not in series for t in pesos) or "SPY" not in series:
        return nada
    inicio = max(series[t][0][0] for t in pesos)
    fechas = [d for d in backtest.fines_de_mes(series["SPY"]) if (d - inicio).days > 300]
    if len(fechas) < MINIMO_DECISIONES:
        return nada
    costo = perfil["backtest"]["costo_por_operacion_pct"] / 100
    minimo = perfil["backtest"]["minimo_ventanas_ganadas_pct"]
    fija = backtest.simular(series, efectivo, backtest.estrategica_fija, pesos, costo, fechas)
    base_fija = backtest.resumen(fija, efectivo)
    salida = {}
    for nombre in REGLAS:
        propia = backtest.simular(series, efectivo, backtest.ESTRATEGIAS[nombre][2], pesos, costo, fechas)
        datos = backtest.resumen(propia, efectivo)
        ganadas = backtest.ventanas_ganadas(propia, fija, meses)
        exceso = datos["cagr"] - base_fija["cagr"]
        salida[nombre] = {
            "ventanas_ganadas": ganadas,
            "exceso_anual": exceso,
            "aprobada": bool(
                ganadas is not None
                and ganadas * 100 >= minimo
                and exceso > 0
                and datos["caida"] >= base_fija["caida"] - 0.05
            ),
        }
    return salida


def parametros(perfil, cfg):
    """Huella de todo lo que, si cambia, obliga a correr la prueba de nuevo."""
    return planes.huella(
        {
            "motor": pl.VERSION_MOTOR,
            "cfg": cfg,
            "perfil": {
                k: perfil.get(k) for k in ("asignacion", "vehiculos", "limites", "bonos", "backtest", "proyecciones")
            },
        }
    )


def correr(base, perfil=None, cfg=None, log=print):
    """La prueba completa. Tarda uno o dos minutos."""
    perfil = perfil or comun.perfil()
    cfg = cfg or planes_config.cargar()
    historia = Historia(base, perfil, cfg)
    resultados, reglas, factor = [], {}, {}
    for meses in cfg["horizontes"]:
        filas = decisiones(base, perfil, cfg, meses, historia, log=log)
        for nombre in cfg["perfiles"]:
            resultados.append(resumir(filas, nombre, meses, perfil["backtest"]["minimo_ventanas_ganadas_pct"]))
        reglas[str(meses)] = probar_reglas(base, perfil, meses)
        factor[str(meses)] = max([r.get("factor", 1.0) for r in resultados if r["horizonte"] == meses] or [1.0])
    estados = {r["estado"] for r in resultados}
    estado = next(e for e in ("sin_validar", "inclinaciones_apagadas", "evidencia_debil", "aprobado") if e in estados)
    return {
        "estado": estado,
        "fecha": comun.hoy().isoformat(),
        "version_motor": pl.VERSION_MOTOR,
        "parametros": parametros(perfil, cfg),
        "resultados": resultados,
        "reglas": reglas,
        "factor": factor,
        "inclinaciones_apagadas": any(not r.get("pasa_valor", False) for r in resultados),
        "prima": cfg["prima_acciones"]["valor_anual_pct"],
        "notas": [
            "La parte argentina tiene poca historia y cambios de reglas: evidencia débil.",
            "Antes de 2021 los bonos son sintéticos y las letras se toman a la tasa BADLAR.",
            "La prima de las acciones es la de hoy en todo el pasado: puede favorecer al resultado.",
        ],
    }
