"""Foto pura de mercado para los planes de un día (sin acceso directo a DB ni config)."""

import statistics
from decimal import Decimal

from inversor.dominio.cartera.asignacion import LIQUIDEZ, elegir_bonos
from inversor.dominio.costos import costos_grupos_para_planes
from inversor.dominio.pesos.calculos import banda_en
from inversor.dominio.pesos.cer import instrumento_cer
from inversor.dominio.planes.escenarios_plan import (
    DIAS_POR_MES,
    DOLARES,
    costo_del_plazo,
    esperado_instrumento,
    factor_tenencia,
    precios_usd,
)
from inversor.dominio.planes.escenarios_plan import (
    matriz as construir_matriz,
)
from inversor.dominio.planes.escenarios_reales import matriz_real as construir_matriz_real
from inversor.dominio.proyecciones.expectativas import (
    accion,
    ccl_escenarios,
    rendimiento_caucion,
    tasa_libre,
)
from inversor.dominio.renta_fija.flujos import liquidacion
from inversor.nucleo.fechas import a_fecha, sumar_meses
from inversor.nucleo.formato import num

HOLGURA_CER_DIAS = 30  # un bono CER puede vencer hasta 30 días después del plazo del plan


class Dia:
    """Foto de mercado a una fecha. Las series se leen una sola vez mediante callbacks puros."""

    def __init__(
        self,
        perfil,
        cfg,
        hoy,
        universo,
        datos_bonos,
        bonos,
        pesos,
        paneles,
        leer_serie,
        ultimas_fotos,
        banda_serie=None,
        catalogo_comisiones=None,
    ):
        self.perfil, self.cfg = perfil, cfg
        self.catalogo_comisiones = catalogo_comisiones
        self.hoy = hoy
        self.universo = universo
        self.datos_bonos = datos_bonos
        self.liq = liquidacion(self.hoy, self.datos_bonos["feriados_fijos"])
        self._leer_serie = leer_serie
        self._ultimas_fotos = ultimas_fotos
        self._banda_serie = banda_serie
        self.avisos = []
        self._series = {}
        self.ccl = self.serie("dolar:ccl")
        self.riesgo_pais = self.serie("riesgo_pais")
        self.spy = self.serie("px:SPY")
        irx = self.serie("px:^IRX")
        self.irx = irx[-1][1] if irx else None
        self.bonos = bonos
        self.pesos = pesos
        self.paneles = paneles
        self.costos = self._costos()
        prima = cfg["prima_acciones"]
        self.prima = None if prima["valor_anual_pct"] is None else prima["valor_anual_pct"] / 100
        if self.prima is None:
            self.avisos.append(
                "Falta la prima de las acciones con fuente: se las toma rindiendo solo la tasa del "
                "Tesoro, así que los planes las eligen menos de lo que podrían."
            )
        elif prima.get("fecha") and (hoy - a_fecha(prima["fecha"])).days > 60:
            self.avisos.append(
                f"La prima de las acciones es del {a_fecha(prima['fecha']):%d/%m/%Y}: tiene más de 60 días, "
                "actualizala en config/planes.json con su fuente."
            )
        self.tna_caucion, self.fuente_caucion = self._caucion()
        esperada = self.pesos["inflacion_esperada_mensual"]
        if esperada is None:
            esperada = (1 + perfil["proyecciones"]["inflacion_largo_plazo_pct"] / 100) ** (1 / 12) - 1
            self.avisos.append("Sin el REM del BCRA: se usa la inflación de largo plazo del perfil.")
        self.inflacion_mensual = esperada
        tipo_de_cambio = cfg.get("tipo_de_cambio_real") or {}
        eeuu = tipo_de_cambio.get("inflacion_eeuu_anual_pct")
        self.inflacion_eeuu = None if eeuu is None else eeuu / 100
        if self.inflacion_eeuu is None:
            self.avisos.append(
                "Sin la inflación esperada de EE. UU. (s/d): se supone que el dólar sube igual que la inflación "
                "argentina, así que lo que está en dólares sale levemente optimista contra la inflación."
            )
        if any(not b["verificado"] for b in self.bonos):
            self.avisos.append("Algunos cronogramas de bonos no están verificados contra el prospecto.")

    def avisar(self, texto):
        if texto not in self.avisos:
            self.avisos.append(texto)

    def serie(self, nombre):
        if nombre not in self._series:
            self._series[nombre] = self._leer_serie(nombre)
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
        brokers_cfg = self.perfil.get("brokers") or {}
        if self.catalogo_comisiones is not None and brokers_cfg.get("seleccionados"):
            monto_tipico = Decimal(str(self.perfil.get("aporte_mensual_ars") or 100000)) / Decimal("5")
            salida, avisos = costos_grupos_para_planes(
                self.catalogo_comisiones,
                brokers_cfg,
                monto_tipico,
                respaldo_por_operacion_pct=float(self.perfil["backtest"]["costo_por_operacion_pct"]),
            )
            for aviso in avisos:
                self.avisar(aviso)
            return salida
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
            for f in self._ultimas_fotos(panel, 20)
            if f.get(ticker, {}).get("v")
        ]
        return statistics.mean(montos) if montos else None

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
            anteriores = [f for f in self._ultimas_fotos("arg_stocks", 20) if any(x.get("v") for x in f.values())]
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
            "spread": bono.get("spread"),
            "duracion": bono["duracion"],
            "volumen_ars": self.volumen_ars("arg_bonds", bono["ticker"], 100),
        }

    def _volumen_letra(self, letra):
        """Pesos operados por día. El formato actual de ArgentinaDatos no lo trae: se toma de las fotos de data912
        (notas y bonos del Tesoro), con el mismo promedio de 20 fotos que los bonos. 0 si no hay en ningún lado."""
        if letra["volumen"]:
            return letra["volumen"]
        montos = [self.volumen_ars(panel, letra["ticker"], 100) for panel in ("arg_notes", "arg_bonds")]
        return max((m for m in montos if m), default=0)

    def _mejor_letra(self, plazo):
        """Inmunización: la letra que vence entre H − 30 días y H con la mayor tasa; si no, la más cercana antes."""
        con_volumen = [{**letra, "volumen": self._volumen_letra(letra)} for letra in self.pesos["letras"]]
        aptas = [
            letra
            for letra in con_volumen
            if letra["precio"]
            and letra["volumen"] >= self.perfil["pesos"]["volumen_minimo_ars"]
            and letra["dias"] <= plazo
        ]
        justas = [letra for letra in aptas if letra["dias"] >= plazo - 30]
        return max(justas, key=lambda item: item["tem"], default=None) or max(
            aptas, key=lambda item: item["dias"], default=None
        )

    def _real_al_plazo(self, instrumento, meses):
        """Rendimiento esperado sobre la inflación hasta el plazo, neto de costos (con la plata quieta o en caución
        después). Es el mismo que usa el plan: así se elige el que de verdad rinde más."""
        bruto = (1 + self.rendimiento_en_pesos(instrumento, meses)) / (1 + self.inflacion_mensual) ** meses - 1
        return bruto - costo_del_plazo(self, "pesos", instrumento, meses)

    def _mejor_cer(self, plazo, meses):
        """El bono CER líquido con mayor rendimiento real al plazo. Puede vencer hasta 30 días después: se vende con
        una duración sobrante chica. Uno que vence mucho después obligaría a asumir riesgo de precio."""
        minimo = self.perfil["pesos"]["volumen_minimo_ars"]
        aptos = [
            self.instrumento_cer(b, 1.0)
            for b in self.pesos.get("cer", [])
            if b["precio"] and b["volumen"] >= minimo and b["dias"] <= plazo + HOLGURA_CER_DIAS
        ]
        return max(aptos, key=lambda i: self._real_al_plazo(i, meses), default=None)

    def _letra(self, dentro, faltan, meses):
        """Clase «pesos»: la mejor letra o el mejor bono CER, el que más rinde sobre la inflación al plazo."""
        plazo = (sumar_meses(self.hoy, meses) - self.hoy).days
        letra = self._mejor_letra(plazo)
        candidatos = [self.instrumento_letra(letra, 1.0)] if letra else []
        cer = self._mejor_cer(plazo, meses)
        if cer:
            candidatos.append(cer)
        if not candidatos:
            faltan["pesos"] = "Ninguna letra ni bono CER líquido vence dentro del plazo."
            return
        dentro["pesos"] = [max(candidatos, key=lambda i: self._real_al_plazo(i, meses))]  # empate: la letra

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

    def instrumento_cer(self, bono, q):
        return instrumento_cer(bono, q, self.inflacion_mensual)

    def escenarios_dolar(self, meses):
        banda_serie = self._banda_serie if self._banda_serie is not None else self.serie("bcra:banda_superior")
        banda = banda_en(banda_serie, sumar_meses(self.hoy, meses))
        techo = banda / self.ccl[-1][1] - 1 if banda else (1 + self.inflacion_mensual) ** meses - 1
        return ccl_escenarios(
            self.perfil["proyecciones"]["escenarios_pesos"],
            meses,
            self.inflacion_mensual,
            techo,
            self.perfil["proyecciones"]["salto_cambiario_pct"] / 100,
        )

    def rendimiento_en_pesos(self, instrumento, meses):
        """Lo que rinde en pesos hasta el horizonte una letra (más caución después) o la caución sola."""
        if instrumento["ticker"] == LIQUIDEZ:
            return rendimiento_caucion(self.tna_caucion, meses)
        plazo = (sumar_meses(self.hoy, meses) - self.hoy).days
        dias = instrumento["dias"]
        if dias > plazo:  # vence después: se supone la misma tasa al vender
            return (1 + instrumento["tea"]) ** (plazo / 365) - 1
        r = (1 + instrumento["tea"]) ** (dias / 365) - 1
        resto = (plazo - dias) / DIAS_POR_MES
        if resto > 0 and self.tna_caucion is not None:
            r = (1 + r) * (1 + rendimiento_caucion(self.tna_caucion, resto)) - 1
        return r

    def esperado(self, clase, instrumento, meses, inclinacion=0.0):
        return esperado_instrumento(self, clase, instrumento, meses, inclinacion)

    def esperado_spy(self, meses):
        costo = self.costos["cedear"] * factor_tenencia(self.cfg, meses)
        return accion(tasa_libre(self.irx, meses), 1.0, self.prima, meses, costo)

    def matriz(self, dentro, meses, mu, factor=1.0):
        return construir_matriz(self, dentro, meses, mu, factor)

    def matriz_real(self, dentro, meses, mu, factor=1.0):
        """Escenarios en pesos reales con `mu` real por clase; None si falta la inflación histórica."""
        return construir_matriz_real(self, dentro, meses, mu, factor)
