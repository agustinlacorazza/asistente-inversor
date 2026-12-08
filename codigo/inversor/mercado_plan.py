"""Lo que los planes necesitan saber del día: instrumentos de cada clase, cuánto se espera de cada uno y
cómo se movieron juntos en la historia. No decide pesos: eso es de `planificador.py`.
"""

import statistics
from datetime import date, timedelta

from . import analitica, backtest, comun, db, escenarios, expectativas, renta_fija
from .cartera import LIQUIDEZ, elegir_bonos
from .comun import num, pct, valor_en

DIAS_POR_MES = 365 / 12
DOLARES = "DOLARES"
GRUPO_COSTO = {
    "mercado_amplio": "cedear",
    "tecnologia_ia": "cedear",
    "energia": "cedear",
    "refugio": "cedear",
    "cripto": "cedear",
    "acciones_ar": "acciones_ar",
    "bonos_usd": "bonos_usd",
    "pesos": "pesos",
    "dolares": "bonos_usd",
    "liquidez": "liquidez",
}  # los dólares MEP se compran operando un bono
SIN_FLUJOS = ("refugio", "cripto")  # no generan ingresos: sin prima


def precios_usd(serie, universo, cfg, ticker, clase):
    """Precio diario en dólares, con el sustituto declarado antes de que existiera.

    `serie(nombre)` devuelve [(fecha, valor)]. La usan los planes de hoy y su seguimiento."""
    if clase == "acciones_ar":
        if ticker in universo["adr_usd"]:
            return serie(f"adr:{ticker}")
        return analitica.en_dolares(serie(f"ar:{ticker}"), serie("dolar:ccl"))
    sustituto = cfg["sustitutos"].get(ticker)
    propia = serie(f"px:{ticker}")
    return escenarios.empalmar(propia, serie(f"px:{sustituto}")) if sustituto else propia


class Dia:
    """Foto de la base a una fecha. Las series se leen una sola vez."""

    def __init__(self, base, perfil, cfg):
        self.base, self.perfil, self.cfg = base, perfil, cfg
        self.hoy = comun.hoy()
        self.universo = comun.config("universo")
        self.datos_bonos = comun.config("bonos")
        self.liq = renta_fija.liquidacion(self.hoy, self.datos_bonos["feriados_fijos"])
        self.avisos = []
        self._series = {}
        self.ccl = self.serie("dolar:ccl")
        self.riesgo_pais = self.serie("riesgo_pais")
        self.spy = self.serie("px:SPY")
        irx = self.serie("px:^IRX")
        self.irx = irx[-1][1] if irx else None
        self.bonos = analitica.bonos(base, self.liq)[0]
        self.pesos = analitica.pesos(base)
        self.paneles = {
            n: db.leer_foto(base, n)[0] or {} for n in ("arg_cedears", "arg_stocks", "arg_bonds", "arg_notes")
        }
        self.costos = self._costos()
        prima = cfg["prima_acciones"]
        self.prima = None if prima["valor_anual_pct"] is None else prima["valor_anual_pct"] / 100
        if self.prima is None:
            self.avisos.append(
                "Falta la prima de las acciones con fuente: se las toma rindiendo solo la tasa del "
                "Tesoro, así que los planes las eligen menos de lo que podrían."
            )
        self.tna_caucion, self.fuente_caucion = self._caucion()
        esperada = self.pesos["inflacion_esperada_mensual"]
        if esperada is None:
            esperada = (1 + perfil["proyecciones"]["inflacion_largo_plazo_pct"] / 100) ** (1 / 12) - 1
            self.avisos.append("Sin el REM del BCRA: se usa la inflación de largo plazo del perfil.")
        self.inflacion_mensual = esperada
        if any(not b["verificado"] for b in self.bonos):
            self.avisos.append("Algunos cronogramas de bonos no están verificados contra el prospecto.")

    def avisar(self, texto):
        if texto not in self.avisos:
            self.avisos.append(texto)

    def serie(self, nombre):
        if nombre not in self._series:
            self._series[nombre] = db.leer_serie(self.base, nombre, hasta=self.hoy)
        return self._series[nombre]

    def faltantes_criticos(self):
        faltan = [
            n
            for n, v in (
                ("el dólar CCL", self.ccl),
                ("el S&P 500", self.spy),
                ("la tasa del Tesoro", self.irx),
                ("el riesgo país", self.riesgo_pais),
                ("los precios de bonos", self.bonos),
            )
            if not v
        ]
        return f"Faltan datos críticos: {', '.join(faltan)}." if faltan else ""

    def _costos(self):
        propio = self.cfg["costos_ida_y_vuelta_pct"]
        respaldo = 2 * self.perfil["backtest"]["costo_por_operacion_pct"]
        salida = {}
        for clave in ("cedear", "bonos_usd", "pesos", "acciones_ar", "liquidez"):
            salida[clave] = (respaldo if propio.get(clave) is None else propio[clave]) / 100
        if any(propio.get(c) is None for c in salida):
            self.avisos.append(
                f"Costos de compra y venta sin fuente propia: se descuenta {num(respaldo, 1)}% "
                "ida y vuelta (el del perfil, dos veces)."
            )
        return salida

    def _caucion(self):
        plazos = self.pesos["caucion"]
        if plazos:
            return min(plazos, key=lambda c: abs(c["dias"] - 7))[
                "tna"
            ], f"BYMA, caución al {self.pesos['caucion_fecha']}"
        badlar = self.serie("bcra:badlar")
        if badlar:
            self.avisos.append("Sin tasas de caución (mercado cerrado): se usa la BADLAR del BCRA.")
            return badlar[-1][1] / 100, f"BCRA, BADLAR al {badlar[-1][0]:%d/%m/%Y}"
        return None, None

    def serie_usd(self, ticker, clase):
        """`precios_usd` a la fecha de la foto, calculado una sola vez."""
        clave = f"usd:{clase == 'acciones_ar'}:{ticker}"
        if clave not in self._series:
            self._series[clave] = precios_usd(self.serie, self.universo, self.cfg, ticker, clase)
        return self._series[clave]

    def volumen_ars(self, panel, ticker, por_unidad):
        """Promedio operado en pesos en las últimas 20 fotos guardadas con operaciones. None si no hay."""
        montos = [
            f[ticker]["v"] * f[ticker]["c"] / por_unidad
            for f in db.ultimas_fotos(self.base, panel, 20)
            if f.get(ticker, {}).get("v")
        ]
        return statistics.mean(montos) if montos else None

    # ---------- instrumentos de cada clase ----------

    def instrumentos(self, meses):
        """({clase: [instrumento]}, {clase: por qué no hay}). Cada instrumento lleva su parte `q` de la clase."""
        dentro, faltan = {}, {}
        for clase, vehiculos in self.perfil["vehiculos"].items():
            self._agregar(dentro, faltan, clase, {t: p for t, p in vehiculos.items() if p > 0})
        self._agregar(dentro, faltan, "cripto", {"IBIT": 1})
        self._acciones_ar(dentro, faltan)
        self._bonos(dentro, faltan, meses)
        self._letra(dentro, faltan, meses)
        self._dolares(dentro, faltan)
        if self.tna_caucion is None:
            faltan["liquidez"] = "No hay tasa de caución ni BADLAR."
        else:
            dentro["liquidez"] = [
                {
                    "ticker": LIQUIDEZ,
                    "q": 1.0,
                    "precio_ars": None,
                    "volumen_ars": None,
                    "unidad": "pesos",
                    "tna": self.tna_caucion,
                }
            ]
        return dentro, faltan

    def _dolares(self, dentro, faltan):
        """La reserva que no se mueve en dólares: comprarlos como MEP y no invertirlos."""
        if not self.cfg["permitir_dolares"]:
            faltan["dolares"] = "Apagado en la configuración."
            return
        mep = self.serie("dolar:mep") or self.ccl
        if mep:
            dentro["dolares"] = [
                {"ticker": DOLARES, "q": 1.0, "precio_ars": mep[-1][1], "volumen_ars": None, "unidad": "US$"}
            ]

    def _agregar(self, dentro, faltan, clase, partes):
        """CEDEARs: entran los que tienen precio local e historia; las partes se reparten entre ellos."""
        panel = self.paneles["arg_cedears"]
        # La fuente pone el volumen en 0 al empezar cada día: si nadie operó, no hay dato para descartar.
        hubo_operaciones = any(f.get("v") for f in panel.values())
        listos = []
        for ticker, parte in partes.items():
            local = panel.get(ticker)
            if local and (local.get("v") or not hubo_operaciones) and self.serie(f"px:{ticker}"):
                listos.append(
                    {
                        "ticker": ticker,
                        "q": parte,
                        "precio_ars": local["c"],
                        "unidad": "CEDEAR",
                        "volumen_ars": self.volumen_ars("arg_cedears", ticker, 1),
                    }
                )
        total = sum(i["q"] for i in listos)
        if not total:
            faltan[clase] = f"Sin CEDEAR con precio de {', '.join(partes) or 'ningún instrumento'}."
            return
        for i in listos:
            i["q"] /= total
        dentro[clase] = listos

    def _acciones_ar(self, dentro, faltan):
        panel = self.paneles["arg_stocks"]
        if not any(f.get("v") for f in panel.values()):  # feriado o sin apertura: la última foto con operaciones
            anteriores = [
                f for f in db.ultimas_fotos(self.base, "arg_stocks", 20) if any(x.get("v") for x in f.values())
            ]
            if anteriores:
                panel = anteriores[0]
            else:
                self.avisar("Sin volumen de acciones argentinas: se toman en el orden del universo.")
        candidatas = []
        for ticker in self.universo["acciones_ar"]:
            serie = self.serie_usd(ticker, "acciones_ar")
            if ticker in self.paneles["arg_stocks"] and serie and (serie[-1][0] - serie[0][0]).days >= 3 * 365:
                candidatas.append(ticker)
        candidatas.sort(key=lambda t: -panel.get(t, {}).get("v", 0) * panel.get(t, {}).get("c", 0))
        elegidas = candidatas[: self.cfg["acciones_ar_cantidad"]]
        if not elegidas:
            faltan["acciones_ar"] = "Ninguna acción argentina con precio y tres años de historia."
            return
        dentro["acciones_ar"] = [
            {
                "ticker": t,
                "q": 1 / len(elegidas),
                "unidad": "acción",
                "precio_ars": self.paneles["arg_stocks"][t]["c"],
                "volumen_ars": self.volumen_ars("arg_stocks", t, 1),
            }
            for t in elegidas
        ]

    def _bonos(self, dentro, faltan, meses):
        reglas = dict(self.perfil["bonos"])
        reglas["duracion_maxima"] = self.cfg["duracion_maxima_bonos"].get(str(meses), reglas["duracion_maxima"])
        elegidos = elegir_bonos([b for b in self.bonos if b["precio_ars"]], reglas)
        if not elegidos:
            faltan["bonos_usd"] = f"Ningún bono con duración de hasta {num(reglas['duracion_maxima'], 1)} años."
            return
        dentro["bonos_usd"] = [self.instrumento_bono(b, 1 / len(elegidos)) for b in elegidos]

    def instrumento_bono(self, bono, q):
        return {
            "ticker": bono["ticker"],
            "q": q,
            "unidad": "nominal",
            "precio_ars": bono["precio_ars"] / 100,
            "precio_usd": bono["precio"],
            "tir": bono["tir"],
            "duracion": bono["duracion"],
            "volumen_ars": self.volumen_ars("arg_bonds", bono["ticker"], 100),
        }

    def _letra(self, dentro, faltan, meses):
        """Inmunización: la letra que vence entre H − 30 días y H con la mayor tasa; si no, la más cercana antes."""
        plazo = (comun.sumar_meses(self.hoy, meses) - self.hoy).days
        aptas = [
            letra
            for letra in self.pesos["letras"]
            if letra["precio"]
            and letra["volumen"] >= self.perfil["pesos"]["volumen_minimo_ars"]
            and letra["dias"] <= plazo
        ]
        justas = [letra for letra in aptas if letra["dias"] >= plazo - 30]
        letra = max(justas, key=lambda item: item["tem"], default=None) or max(
            aptas, key=lambda item: item["dias"], default=None
        )
        if not letra:
            faltan["pesos"] = "Ninguna letra líquida vence dentro del plazo."
            return
        dentro["pesos"] = [self.instrumento_letra(letra, 1.0)]

    def instrumento_letra(self, letra, q):
        return {
            "ticker": letra["ticker"],
            "q": q,
            "unidad": "nominal",
            "precio_ars": letra["precio"] / 100,
            "volumen_ars": letra["volumen"] or None,
            "tem": letra["tem"],
            "tea": letra["tea"],
            "dias": letra["dias"],
            "vence": letra["vence"],
        }

    # ---------- supuestos del dólar y de las tasas en pesos ----------

    def escenarios_dolar(self, meses):
        banda = analitica.banda_en(self.base, comun.sumar_meses(self.hoy, meses))
        techo = banda / self.ccl[-1][1] - 1 if banda else (1 + self.inflacion_mensual) ** meses - 1
        return expectativas.ccl_escenarios(
            self.perfil["proyecciones"]["escenarios_pesos"],
            meses,
            self.inflacion_mensual,
            techo,
            self.perfil["proyecciones"]["salto_cambiario_pct"] / 100,
        )

    def rendimiento_en_pesos(self, instrumento, meses):
        """Lo que rinde en pesos hasta el horizonte una letra (más caución después) o la caución sola."""
        if instrumento["ticker"] == LIQUIDEZ:
            return expectativas.rendimiento_caucion(self.tna_caucion, meses)
        plazo = (comun.sumar_meses(self.hoy, meses) - self.hoy).days
        dias = instrumento["dias"]
        if dias > plazo:  # vence después: se supone la misma tasa al vender
            return (1 + instrumento["tea"]) ** (plazo / 365) - 1
        r = (1 + instrumento["tea"]) ** (dias / 365) - 1
        resto = (plazo - dias) / DIAS_POR_MES
        if resto > 0 and self.tna_caucion is not None:
            r = (1 + r) * (1 + expectativas.rendimiento_caucion(self.tna_caucion, resto)) - 1
        return r

    # ---------- rendimiento esperado ----------

    def esperado(self, clase, instrumento, meses, inclinacion=0.0):
        """{mu, componentes, confianza, fuentes, texto} del instrumento al horizonte, en dólares."""
        ticker, costo = instrumento["ticker"], self.costos[GRUPO_COSTO[clase]]
        rf = expectativas.tasa_libre(self.irx, meses)
        fecha_irx = self.serie("px:^IRX")[-1][0]
        base_irx = f"Tesoro de EE.UU. a 3 meses ({num(self.irx, 2)}% al {fecha_irx:%d/%m/%Y}), Yahoo"
        if clase == "bonos_usd":
            p = self.perfil["proyecciones"]
            carry = renta_fija.hpr(
                ticker, instrumento["precio_usd"], instrumento["tir"], self.liq, meses, self.datos_bonos
            )
            perdida = expectativas.perdida_esperada(
                p["probabilidad_default_anual_pct"] / 100, p["recupero_pct"] / 100, meses
            )
            return {
                "mu": carry - perdida - costo,
                "confianza": "alta",
                "componentes": {"carry": carry, "perdida_esperada": -perdida, "costo": -costo},
                "fuentes": [
                    "data912 (precio)",
                    "cronograma de config/bonos.json",
                    "probabilidad de incumplimiento y recupero: supuestos del perfil",
                ],
                "texto": f"TIR {pct(instrumento['tir'])} anual en dólares: en {meses} meses rinde {pct(carry)} "
                f"si el precio acompaña esa tasa; se descuentan {pct(perdida)} de riesgo de "
                f"incumplimiento y {pct(costo)} de costos.",
            }
        if clase == "dolares":
            return {
                "mu": -costo,
                "confianza": "alta",
                "componentes": {"costo": -costo},
                "fuentes": ["ArgentinaDatos (dólar MEP)"],
                "texto": f"No rinde: es la reserva que no se mueve en dólares. Se descuenta {pct(costo)} de "
                "comprarlos como MEP.",
            }
        if clase in ("pesos", "liquidez"):
            r = self.rendimiento_en_pesos(instrumento, meses)
            dolar = self.escenarios_dolar(meses)
            mu = expectativas.pesos_en_dolares(r, dolar, costo)
            equilibrio = self.ccl[-1][1] * (1 + r)
            fuente = self.fuente_caucion if clase == "liquidez" else "ArgentinaDatos (letras), data912 (precio)"
            return {
                "mu": mu,
                "confianza": "media" if clase == "liquidez" else "alta",
                "componentes": {"carry_en_pesos": r, "efecto_dolar": mu + costo - r, "costo": -costo},
                "fuentes": [fuente, "REM e inflación y banda del BCRA", "probabilidades del dólar: perfil"],
                "equilibrio": equilibrio,
                "r_pesos": r,
                "texto": f"Rinde {pct(r)} en pesos en {meses} meses; en dólares gana si el CCL queda por "
                f"debajo de ${num(equilibrio)}.",
            }
        if clase in SIN_FLUJOS:
            return {
                "mu": rf - costo,
                "confianza": "baja",
                "componentes": {"tasa_sin_riesgo": rf, "costo": -costo},
                "fuentes": [base_irx],
                "texto": f"No genera ingresos: se espera la tasa sin riesgo ({pct(rf)}) menos costos. Está "
                "para diversificar.",
            }
        crudo = expectativas.beta(self.serie_usd(ticker, clase), self.spy, self.hoy)
        b = 1.0 if crudo is None else crudo
        mu = expectativas.accion(rf, b, self.prima, meses, costo, inclinacion)
        premio = mu - rf - inclinacion + costo
        fuentes = [
            base_irx,
            f"beta de 3 años contra SPY (Yahoo): {num(b, 2)}"
            + (" (sin historia suficiente, se usa 1)" if crudo is None else ""),
        ]
        prima = self.cfg["prima_acciones"]
        fuentes.append(
            f"prima de mercado: {prima['fuente']} ({prima['fecha']})"
            if self.prima is not None
            else "prima de mercado: s/d"
        )
        return {
            "mu": mu,
            "confianza": "baja",
            "beta": b,
            "componentes": {"tasa_sin_riesgo": rf, "prima": premio, "inclinacion": inclinacion, "costo": -costo},
            "fuentes": fuentes,
            "texto": f"Tasa sin riesgo {pct(rf)}"
            + (
                f" más {pct(premio)} de prima (beta {num(b, 2)})"
                if self.prima is not None
                else ", sin prima porque falta su fuente"
            )
            + (f", {pct(inclinacion, signo=True)} por una regla aprobada" if inclinacion else "")
            + f", menos {pct(costo)} de costos.",
        }

    def esperado_spy(self, meses):
        return expectativas.accion(
            expectativas.tasa_libre(self.irx, meses), 1.0, self.prima, meses, self.costos["cedear"]
        )

    # ---------- historia ----------

    def inicio_comun(self, dentro):
        if self.cfg["inicio_comun"]:
            return comun.a_fecha(self.cfg["inicio_comun"])
        series = [self.spy, self.ccl, self.riesgo_pais]
        series += [
            self.serie_usd(i["ticker"], c) for c, lista in dentro.items() if c in backtest_clases() for i in lista
        ]
        return max(s[0][0] for s in series if s)

    def matriz(self, dentro, meses, mu, factor=1.0):
        """Escenarios de `meses` meses: ventanas reales, episodios de estrés y un incumplimiento."""
        inicio = self.inicio_comun(dentro)
        fines = [d for d in backtest.fines_de_mes(self.spy) if d >= inicio]
        r_pesos = {c: self.rendimiento_en_pesos(dentro[c][0], meses) for c in ("pesos", "liquidez") if c in dentro}
        filas = []
        for desde, hasta in escenarios.ventanas(fines, meses):
            fila = self._ventana(dentro, desde, hasta, meses, r_pesos)
            if fila:
                filas.append((f"{desde:%m/%Y} a {hasta:%m/%Y}", fila))
        if not filas:
            raise ValueError("No hay historia suficiente para armar escenarios.")
        clases = [c for c in escenarios.CLASES if c in dentro]
        columnas = {c: [f[c] for _, f in filas] for c in clases}
        spy = [f["spy"] for _, f in filas]
        estres = self._estres(dentro, meses, r_pesos, {**columnas, "spy": spy})
        m = escenarios.matriz(
            columnas,
            [n for n, _ in filas],
            estres,
            self.cfg["peso_estres_pct"] / 100,
            mu,
            factor,
            extra={"spy": (spy, [f["spy"] for _, f in estres], self.esperado_spy(meses))},
        )
        m["historicos"] = len(filas)
        m["independientes"] = len(filas) / meses
        m["desde"] = filas[0][0][:7]
        return m

    def _ventana(self, dentro, desde, hasta, meses, r_pesos):
        riesgo0, riesgo1 = valor_en(self.riesgo_pais, desde), valor_en(self.riesgo_pais, hasta)
        dolar = escenarios.cambio(self.ccl, desde, hasta)
        spy = escenarios.cambio(self.spy, desde, hasta)
        if riesgo0 is None or riesgo1 is None or dolar is None or spy is None:
            return None
        fila = {"spy": spy}
        for clase, lista in dentro.items():
            if clase == "dolares":
                fila[clase] = 0.0
            elif clase == "bonos_usd":
                salto = (riesgo1 - riesgo0) / 10000
                fila[clase] = sum(
                    i["q"]
                    * renta_fija.hpr(
                        i["ticker"], i["precio_usd"], max(i["tir"] + salto, 0.005), self.liq, meses, self.datos_bonos
                    )
                    for i in lista
                )
            elif clase in r_pesos:
                fila[clase] = (1 + r_pesos[clase]) / (1 + dolar) - 1
            else:
                valor = self._canasta(clase, lista, desde, hasta)
                if valor is None:
                    return None
                fila[clase] = valor
        return fila

    def _canasta(self, clase, lista, desde, hasta):
        cambios = [(i["q"], escenarios.cambio(self.serie_usd(i["ticker"], clase), desde, hasta)) for i in lista]
        con_dato = [(q, c) for q, c in cambios if c is not None]
        if not con_dato or (clase != "acciones_ar" and len(con_dato) < len(cambios)):
            return None
        return sum(q * c for q, c in con_dato) / sum(q for q, _ in con_dato)

    def _estres(self, dentro, meses, r_pesos, columnas):
        peores = {c: min(v) for c, v in columnas.items()}
        p = self.perfil["proyecciones"]
        fines = backtest.fines_de_mes(self.spy)
        salida = []
        for e in p.get("estres", []):
            anio, mes = int(e["desde"][:4]), int(e["desde"][5:7])
            desde = date(anio, mes, 1) - timedelta(days=1)
            hasta = comun.sumar_meses(date(int(e["hasta"][:4]), int(e["hasta"][5:7]), 1), 1) - timedelta(days=1)
            nombre = e["nombre"]
            # El riesgo se mide al plazo del plan: de un episodio largo se toman sus peores `meses` para el S&P 500.
            dentro_del_episodio = [d for d in fines if desde - timedelta(days=7) <= d <= hasta]
            tramos = [
                t
                for t in escenarios.ventanas(dentro_del_episodio, meses)
                if escenarios.cambio(self.spy, *t) is not None
            ]
            if tramos:
                desde, hasta = min(tramos, key=lambda t: escenarios.cambio(self.spy, *t))
                nombre = f"{nombre} (peores {meses} meses)"
            fila = {"spy": escenarios.cambio(self.spy, desde, hasta)}
            for clase, lista in dentro.items():
                if clase == "dolares":
                    fila[clase] = 0.0
                elif clase == "bonos_usd":
                    fila[clase] = e["bonos_pct"] / 100
                elif clase in r_pesos:
                    fila[clase] = e["pesos_pct"] / 100
                else:
                    fila[clase] = self._canasta(clase, lista, desde, hasta)
            salida.append((nombre, {c: peores[c] if v is None else v for c, v in fila.items()}))
        caida = {"spy": peores["spy"]}
        for clase in dentro:
            if clase == "dolares":
                caida[clase] = 0.0
            elif clase == "bonos_usd":
                caida[clase] = p["recupero_pct"] / 100 - 1
            elif clase in r_pesos:
                caida[clase] = (1 + r_pesos[clase]) / (1 + p["salto_cambiario_pct"] / 100) - 1
            else:
                caida[clase] = peores[clase]
        salida.append(("Incumplimiento de la deuda y salto del dólar", caida))
        return salida


def backtest_clases():
    """Clases cuya historia fija desde cuándo hay escenarios (las acciones argentinas se promedian)."""
    return ("mercado_amplio", "tecnologia_ia", "energia", "refugio", "cripto")
