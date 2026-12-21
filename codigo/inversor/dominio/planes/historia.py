"""Historia pura para la prueba histórica walk-forward del planificador."""

import math
from bisect import bisect_right
from datetime import date, timedelta

from inversor.dominio.planes import planificador as pl
from inversor.dominio.planes.calculo import prob_maxima, robustez_del_plazo
from inversor.dominio.planes.eleccion import no_menos_riesgoso
from inversor.dominio.planes.escenarios_plan import GRUPO_COSTO, factor_tenencia, pesos_de_estres
from inversor.dominio.planes.escenarios_reales import VENTANAS_MINIMAS, a_real, mensual
from inversor.dominio.planes.frontera import fronteras
from inversor.dominio.planes.historia_bonos import canasta_en
from inversor.dominio.planes.historia_real import (
    con_inflacion,
    conocida,
    estres_real,
    factor_neutro,
    inflacion_esperada,
    pasar_a_reales,
    realizado_real,
)
from inversor.dominio.proyecciones.expectativas import (
    accion,
    beta,
    ccl_escenarios,
    perdida_esperada,
    pesos_en_dolares,
    rendimiento_caucion,
)
from inversor.dominio.reglas.backtest import fines_de_mes
from inversor.dominio.renta_fija.flujos import flujos as flujos_bono
from inversor.dominio.renta_variable.metricas import en_dolares
from inversor.dominio.riesgo.escenarios import CLASES, cambio, empalmar, matriz, ventanas
from inversor.dominio.riesgo.medidas import cvar, metricas, rendimientos
from inversor.nucleo.fechas import a_fecha, sumar_meses, valor_en

MINIMO_DECISIONES = 12
RENTA = ("mercado_amplio", "tecnologia_ia", "energia", "refugio", "cripto")


class Historia:
    """Todo lo que la prueba necesita, recibido por callbacks sin acceso a DB ni disco."""

    def __init__(self, perfil, cfg, hoy, universo, datos_bonos, analizados, leer_serie):
        self.perfil, self.cfg = perfil, cfg
        self.universo = universo
        self.datos_bonos = datos_bonos
        self._leer_serie = leer_serie
        self.spy = leer_serie("px:SPY", hasta=hoy)
        self.irx = leer_serie("px:^IRX")
        self.fvx = leer_serie("px:^FVX")
        self.ccl = leer_serie("dolar:ccl")
        self.riesgo_pais = leer_serie("riesgo_pais")
        self.badlar = leer_serie("bcra:badlar")
        self.rem = leer_serie("bcra:rem_12m")
        self.banda = leer_serie("bcra:banda_superior")
        self.inflacion = mensual(leer_serie("bcra:inflacion_mensual"))
        self.badlar_mes = mensual(self.badlar)
        # Con inflación histórica la prueba se hace en pesos reales, como los planes en vivo; sin ella, en dólares.
        self.real = len(self.inflacion) >= VENTANAS_MINIMAS
        self.canastas = {}
        for clase, vehiculos in perfil["vehiculos"].items():
            self.canastas[clase] = [(p, self._usd(t)) for t, p in vehiculos.items() if p > 0]
        self.canastas["cripto"] = [(1, self._usd("IBIT"))]
        acciones = []
        for ticker in universo["acciones_ar"]:
            if ticker in universo["adr_usd"]:
                serie = leer_serie(f"adr:{ticker}")
            else:
                serie = en_dolares(leer_serie(f"ar:{ticker}"), self.ccl)
            if serie:
                acciones.append((1, serie))
        self.canastas["acciones_ar"] = acciones
        self.canastas = {c: [(p, s) for p, s in lista if s] for c, lista in self.canastas.items()}
        self.canastas = {c: lista for c, lista in self.canastas.items() if lista}
        for clase, lista in self.canastas.items():
            total = sum(p for p, _ in lista)
            self.canastas[clase] = [(p / total, s) for p, s in lista]
        self.fines = fines_de_mes(self.spy)
        # La canasta de bonos se elige cada día con los precios de ese día (historia_bonos).
        self.tnx = leer_serie("px:^TNX")
        self.volumen_de = {b["ticker"]: b["volumen"] for b in analizados}
        self.series_bonos = {t: s for t in self.volumen_de if (s := leer_serie(f"bono:{t}"))}
        self._bonos_del_dia = {}
        costo = cfg["costos_ida_y_vuelta_pct"]
        respaldo = 2 * perfil["backtest"]["costo_por_operacion_pct"]
        self.costo = {c: (respaldo if costo.get(g) is None else costo[g]) / 100 for c, g in GRUPO_COSTO.items()}
        prima = cfg["prima_acciones"]["valor_anual_pct"]
        self.prima = None if prima is None else prima / 100
        self._ventanas, self._betas = {}, {}

    def _usd(self, ticker):
        propia = self._leer_serie(f"px:{ticker}")
        sustituto = self.cfg["sustitutos"].get(ticker)
        return empalmar(propia, self._leer_serie(f"px:{sustituto}")) if sustituto else propia

    def inicio(self):
        if self.cfg["inicio_comun"]:
            return a_fecha(self.cfg["inicio_comun"])
        series = [self.spy, self.ccl, self.riesgo_pais]
        series += [s for c in RENTA for _, s in self.canastas.get(c, [])]
        return max(s[0][0] for s in series if s)

    def canasta(self, clase, desde, hasta):
        cambios = [(q, cambio(s, desde, hasta)) for q, s in self.canastas[clase]]
        con_dato = [(q, c) for q, c in cambios if c is not None]
        if not con_dato or (clase != "acciones_ar" and len(con_dato) < len(cambios)):
            return None
        return sum(q * c for q, c in con_dato) / sum(q for q, _ in con_dato)

    def ventana(self, desde, hasta):
        """Lo que pasó entre dos fines de mes. No depende de la fecha de decisión."""
        clave = desde, hasta
        if clave not in self._ventanas:
            fila = {c: self.canasta(c, desde, hasta) for c in self.canastas}
            fila["spy"] = cambio(self.spy, desde, hasta)
            fila["dolar"] = cambio(self.ccl, desde, hasta)
            antes, despues = valor_en(self.riesgo_pais, desde), valor_en(self.riesgo_pais, hasta)
            fila["rp"] = None if antes is None or despues is None else (despues - antes) / 10000
            self._ventanas[clave] = fila
        return self._ventanas[clave]

    def beta(self, clase, t):
        if (clase, t) not in self._betas:
            total = 0.0
            for q, serie in self.canastas[clase]:
                b = beta(serie[: bisect_right(serie, (t, math.inf))], self.spy, t)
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
        if conocida:
            desde, anterior = conocida[-min(30, len(conocida))]
            ultima, valor = conocida[-1]
            diario = (valor / anterior) ** (1 / max((ultima - desde).days, 1))
            techo = valor * diario ** (sumar_meses(t, meses) - ultima).days / valor_en(self.ccl, t) - 1
        else:
            subas = sorted(
                f["dolar"]
                for f in (
                    self.ventana(a, b) for a, b in ventanas([d for d in self.fines if d >= self.inicio()], meses, t)
                )
                if f["dolar"] is not None
            )
            techo = subas[int(0.8 * (len(subas) - 1))] if subas else (1 + mensual) ** meses - 1
        return ccl_escenarios(p["escenarios_pesos"], meses, mensual, techo, p["salto_cambiario_pct"] / 100)

    def costo_esperado(self, meses):
        """El costo que resta al esperado, igual que en vivo: repartido en la tenencia, salvo la letra. Lo que de verdad
        rindió (`realizado`) sigue pagando el ida y vuelta entero: el juez de la regla no se ablanda."""
        parte = factor_tenencia(self.cfg, meses)
        return {c: v if c == "pesos" else v * parte for c, v in self.costo.items()}

    def decidir(self, t, meses, preferido):
        """El plan que habría salido el día `t` para `meses` meses, o None si faltan datos."""
        h = meses / 12
        irx, fvx = valor_en(self.irx, t), valor_en(self.fvx, t)
        rp, badlar = valor_en(self.riesgo_pais, t), valor_en(self.badlar, t, 20)
        if irx is None or valor_en(self.ccl, t) is None:
            return None
        inicio = self.inicio()
        fines = [d for d in self.fines if inicio <= d <= t]
        tramos = [(a, b, self.ventana(a, b)) for a, b in ventanas(fines, meses)]
        rf = (1 + irx / 100) ** h - 1
        costo = self.costo_esperado(meses)
        clases = [
            c
            for c in RENTA
            if c in self.canastas
            and all(valor_en(s, t) is not None and s[0][0] <= inicio + timedelta(days=40) for _, s in self.canastas[c])
        ]
        if "acciones_ar" in self.canastas:
            clases.append("acciones_ar")
        mu, dentro, columnas = {}, {}, {}
        bonos = canasta_en(self, t, meses) if fvx is not None and rp is not None else None
        r_pesos = None if badlar is None else rendimiento_caucion(badlar / 100, meses)
        filas = [
            (a, b, f)
            for a, b, f in tramos
            if f["spy"] is not None
            and f["dolar"] is not None
            and f["rp"] is not None
            and all(f[c] is not None for c in clases)
        ]
        publicada = conocida(self.inflacion, t) if self.real else None
        if self.real:
            filas = con_inflacion(filas, publicada, self.badlar_mes, r_pesos is not None)
        if len(filas) < MINIMO_DECISIONES:
            return None
        for clase in clases:
            columnas[clase] = [f[clase] for _, _, f in filas]
            if clase in ("refugio", "cripto") or self.prima is None:
                mu[clase] = rf - costo[clase]
            else:
                mu[clase] = rf + self.beta(clase, t) * self.prima * h - costo[clase]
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
            perdida = perdida_esperada(p["probabilidad_default_anual_pct"] / 100, p["recupero_pct"] / 100, meses)
            columnas["bonos_usd"] = [max(-1.0, carry - duracion * f["rp"]) for _, _, f in filas]
            mu["bonos_usd"] = carry - perdida - costo["bonos_usd"]
            dentro["bonos_usd"] = [{"q": 1 / len(bonos[1])}] * len(bonos[1])
        if r_pesos is not None:
            dolar = self.dolar_esperado(t, meses)
            for clase in ("pesos", "liquidez"):
                columnas[clase] = [(1 + r_pesos) / (1 + f["dolar"]) - 1 for _, _, f in filas]
                mu[clase] = pesos_en_dolares(r_pesos, dolar, costo[clase])
                dentro[clase] = [{"q": 1.0}]
        if self.cfg["permitir_dolares"]:
            columnas["dolares"] = [0.0] * len(filas)
            mu["dolares"] = -costo["dolares"]
            dentro["dolares"] = [{"q": 1.0}]
        spy = [f["spy"] for _, _, f in filas]
        mu_spy = accion(rf, 1.0, self.prima, meses, costo["mercado_amplio"])
        if self.real:
            esperada = inflacion_esperada(self, publicada, meses)
            columnas, mu, spy, irx = pasar_a_reales(self, meses, filas, columnas, mu, r_pesos, rf, esperada)
            estres = estres_real(self, t, meses, columnas, spy, rf, esperada, publicada)
            neutro = factor_neutro(self.cfg, meses)
            extra = {
                "spy": (spy, [f["spy"] for _, f in estres], a_real(mu_spy, neutro)),
                "irx": (irx, [f["irx"] for _, f in estres], a_real(rf, neutro)),
            }
        else:
            estres = self._estres(t, meses, columnas, spy, r_pesos)
            extra = {"spy": (spy, [f["spy"] for _, f in estres], mu_spy)}
        m = matriz(
            columnas,
            [f"{a:%m/%Y}" for a, _, _ in filas],
            estres,
            self.cfg["peso_estres_pct"] / 100,
            mu,
            extra=extra,
            pesos_estres=pesos_de_estres(self, meses, len(estres) - 1),
        )
        vector = [mu.get(c, 0.0) for c in CLASES]
        nivel = self.cfg["nivel_cvar"]
        letra = m["extra"]["irx"] if self.real else [rf] * len(m["extra"]["spy"])
        topes = {}
        for nombre, plan in self.cfg["perfiles"].items():
            partes = plan["referencia"]
            total = sum(partes.values())
            serie_ref = [
                (partes.get("SPY", 0) * x + partes.get("^IRX", 0) * y) / total for x, y in zip(m["extra"]["spy"], letra)
            ]
            topes[nombre] = cvar(serie_ref, m["p"], nivel)
        resultados = fronteras(m, vector, dentro, self.cfg, self.perfil, preferido, nivel, topes)
        piso = pl.piso_de_rendimiento(vector, dentro)
        elegidos = {
            nombre: pl.elegir(
                curva,
                topes[nombre],
                robustez_del_plazo(self.cfg, meses),
                prob_maxima(self.cfg, nombre, meses),
                probs,
                piso,
            )
            for nombre, (_, _, curva, probs) in resultados.items()
        }
        if "alto" in resultados and "moderado" in resultados:  # la misma regla que en vivo
            elegidos["alto"] = no_menos_riesgoso(
                elegidos["alto"],
                elegidos["moderado"],
                topes["alto"],
                prob_maxima(self.cfg, "alto", meses),
                {**resultados["moderado"][3], **resultados["alto"][3]},
                piso,
                resultados["alto"][0],
            )
        salida = {}
        for nombre, elegido in elegidos.items():
            tope = topes[nombre]
            if elegido is None:
                salida[nombre] = {"w": None, "tope": tope}
                continue
            w = elegido[0]
            met = metricas(rendimientos(m["R"], [x / 100 for x in w]), m["p"], nivel)
            salida[nombre] = {
                "w": w,
                "tope": tope,
                **{k: met[k] for k in ("esperado", "var", "cvar", "p10", "p90")},
            }
        return {"fecha": t, "planes": salida, "rf": rf, "r_pesos": r_pesos, "carry": carry, "canasta": bonos}

    def episodios(self, t, meses):
        """[(episodio, desde, hasta)] de los ya terminados en `t`, en la ventana del plazo donde peor le fue."""
        salida = []
        for e in self.perfil["proyecciones"].get("estres", []):
            anio, mes = int(e["desde"][:4]), int(e["desde"][5:7])
            desde = date(anio, mes, 1) - timedelta(days=1)
            hasta = sumar_meses(date(int(e["hasta"][:4]), int(e["hasta"][5:7]), 1), 1) - timedelta(days=1)
            if hasta > t:
                continue
            fines = [d for d in self.fines if desde - timedelta(days=7) <= d <= hasta]
            tramos = [x for x in ventanas(fines, meses) if cambio(self.spy, *x) is not None]
            if tramos:
                desde, hasta = min(tramos, key=lambda x: cambio(self.spy, *x))
            salida.append((e, desde, hasta))
        return salida

    def _estres(self, t, meses, columnas, spy, r_pesos):
        """Solo los episodios ya terminados en `t`, más el incumplimiento."""
        p = self.perfil["proyecciones"]
        peores = {c: min(v) for c, v in columnas.items()}
        salida = []
        for e, desde, hasta in self.episodios(t, meses):
            fila = {"spy": cambio(self.spy, desde, hasta)}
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

    def realizado(self, decision, meses, fin):
        """({clase: rendimiento neto en dólares}, ¿bonos reales?) entre la decisión y `fin`."""
        t = decision["fecha"]
        f = self.ventana(t, fin)
        bruto = {c: f[c] for c in self.canastas}
        bruto["spy"] = f["spy"]
        bruto["dolares"] = 0.0
        reales = False
        if decision["carry"] is not None:
            duracion, precios = decision["canasta"]
            propios = []
            for ticker, serie in precios.items():
                antes, despues = valor_en(serie, t), valor_en(serie, fin)
                if antes and despues:
                    cobrado = sum(
                        x["interes"] + x["capital"]
                        for x in flujos_bono(ticker, self.datos_bonos)
                        if t < x["fecha"] <= fin
                    )
                    propios.append((despues + cobrado) / antes - 1)
            reales = len(propios) == len(precios)
            if reales:
                bruto["bonos_usd"] = sum(propios) / len(propios)
            elif f["rp"] is not None:
                bruto["bonos_usd"] = max(-1.0, decision["carry"] - duracion * f["rp"])
        if self.real:
            return realizado_real(self, decision, bruto, f, t, fin), reales
        if decision["r_pesos"] is not None and f["dolar"] is not None:
            bruto["pesos"] = bruto["liquidez"] = (1 + decision["r_pesos"]) / (1 + f["dolar"]) - 1
        neto = {c: None if v is None else v - self.costo.get(c, 0) for c, v in bruto.items()}
        neto["spy"] = None if f["spy"] is None else f["spy"] - self.costo["mercado_amplio"]
        return neto, reales
