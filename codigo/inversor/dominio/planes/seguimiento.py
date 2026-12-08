"""Evaluación pura de cierre de planes vencidos, acierto acumulado y disparadores de revisión."""

from datetime import timedelta

from inversor.dominio.planes.escenarios_plan import precios_usd
from inversor.dominio.renta_fija.flujos import flujos as flujos_bono
from inversor.nucleo.fechas import a_fecha, sumar_meses, valor_en

DATOS_AL_DIA = 4
ESPERADO = {"dentro_del_rango": 0.80, "supero_var": 0.05}


class MercadoSeguimiento:
    """Lectura cacheada de series para seguimiento de planes (sin importar DB ni config)."""

    def __init__(self, leer_serie, universo, datos_bonos, cfg):
        self._leer_serie = leer_serie
        self.universo = universo
        self.bonos = datos_bonos
        self.cfg = cfg
        self._series = {}

    def serie(self, nombre):
        if nombre not in self._series:
            self._series[nombre] = self._leer_serie(nombre)
        return self._series[nombre]

    def rendimiento(self, posicion, plan, desde, hasta, fin):
        """Rendimiento en dólares de una posición entre `desde` y `hasta` (<= `fin`), o None si falta un dato."""
        ticker, clase = posicion["ticker"], posicion["clase"]
        if clase == "dolares":
            return 0.0
        if clase in ("pesos", "liquidez"):
            ccl = valor_en(self.serie("dolar:ccl"), hasta)
            if not ccl or not posicion["ccl"]:
                return None
            if clase == "pesos":
                total = plan.get("r_pesos", {}).get(ticker)
                if total is None:
                    return None
                crecimiento = (1 + total) ** ((hasta - desde).days / (fin - desde).days)
            else:
                crecimiento = 1.0
                badlar = self.serie("bcra:badlar")
                for i in range(1, (hasta - desde).days + 1):
                    tasa = valor_en(badlar, desde + timedelta(days=i), 15)
                    if tasa is None:
                        return None
                    crecimiento *= 1 + tasa / 100 / 365
            return crecimiento * posicion["ccl"] / ccl - 1
        if clase == "bonos_usd":
            precio = valor_en(self.serie(f"bono:{ticker}"), hasta)
            if not precio or not posicion["precio"] or ticker not in self.bonos["bonos"]:
                return None
            cobrado = sum(
                f["interes"] + f["capital"] for f in flujos_bono(ticker, self.bonos) if desde < f["fecha"] <= hasta
            )
            return (precio + cobrado) / posicion["precio"] - 1
        serie = precios_usd(self.serie, self.universo, self.cfg, ticker, clase)
        antes, despues = valor_en(serie, desde), valor_en(serie, hasta)
        return despues / antes - 1 if antes and despues else None

    def resultado(self, plan, posiciones, desde, hasta, fin):
        """Resultado del plan entero, neto del costo estimado, o None si falta algún precio."""
        total = 0.0
        for p in posiciones:
            r = self.rendimiento(p, plan, desde, hasta, fin)
            if r is None:
                return None
            total += p["peso"] * r
        return total - plan.get("costo_estimado", 0) / plan["monto"]


def evaluar_vencidos(abiertos_con_posiciones, mercado, hoy):
    """Devuelve [(plan_id, resultado_dict)] para los planes cuyo plazo ya pasó."""
    ccl = mercado.serie("dolar:ccl")
    cierres = []
    for registro, posiciones in abiertos_con_posiciones:
        plan = registro["plan"]
        desde = a_fecha(plan["fecha"])
        fin = sumar_meses(desde, plan["horizonte"])
        if fin >= hoy or not ccl or ccl[-1][0] < fin - timedelta(days=DATOS_AL_DIA):
            continue
        resultado = mercado.resultado(plan, posiciones, desde, fin, fin) if posiciones else None
        if resultado is None:
            continue
        m = plan["metricas"]
        cierres.append(
            (
                registro["id"],
                {
                    "fecha_cierre": fin.isoformat(),
                    "resultado_usd": resultado,
                    "esperado_usd": m["esperado"],
                    "p10": m["p10"],
                    "p90": m["p90"],
                    "var": m["var"],
                    "dentro_del_rango": int(m["p10"] <= resultado <= m["p90"]),
                    "supero_var": int(-resultado > m["var"]),
                },
            )
        )
    return cierres


def acierto_desde_resultados(resultados):
    """Cuántas veces el resultado real cayó en el rango y cuántas superó el VaR, contra lo esperado."""
    vistos, grupos = set(), {}
    for r in resultados:
        clave = (r["plan"], r["horizonte"])
        mes = (*clave, r["fecha"][:7])
        if r["origen"] != "sistema" or r["plan"] == "largo" or mes in vistos:
            continue
        vistos.add(mes)
        g = grupos.setdefault(clave, {"cerrados": 0, "dentro_del_rango": 0, "supero_var": 0})
        g["cerrados"] += 1
        g["dentro_del_rango"] += r["dentro_del_rango"]
        g["supero_var"] += r["supero_var"]
    total = {k: sum(g[k] for g in grupos.values()) for k in ("cerrados", "dentro_del_rango", "supero_var")}
    return {
        "filas": [{"plan": p, "horizonte": h, **grupos[p, h]} for p, h in sorted(grupos)],
        "total": total,
        "esperado": ESPERADO,
    }


def disparadores_desde_datos(abiertos_con_posiciones, mercado, vigente, hoy):
    """Motivos para revisar antes de tiempo, de cada plan en curso, con los datos de hoy."""
    ccl = [p for p in mercado.serie("dolar:ccl") if p[0] <= hoy]
    riesgo = [p for p in mercado.serie("riesgo_pais") if p[0] <= hoy]
    salida = []
    for registro, posiciones in abiertos_con_posiciones:
        plan = registro["plan"]
        desde = a_fecha(plan["fecha"])
        fin = sumar_meses(desde, plan["horizonte"])
        if fin <= hoy:
            continue
        activos = []
        for d in plan.get("disparadores", []):
            if d["tipo"] == "ccl":
                activo = bool(ccl) and ccl[-1][1] > d["valor"]
            elif d["tipo"] == "riesgo_pais":
                activo = bool(riesgo) and riesgo[-1][1] > d["valor"]
            elif d["tipo"] == "vencimiento":
                activo = a_fecha(d["valor"]) <= hoy and a_fecha(d["valor"]) < fin
            elif d["tipo"] == "caida" and d["valor"] > 0 and ccl and ccl[-1][0] > desde:
                actual = mercado.resultado(plan, posiciones, desde, ccl[-1][0], fin)
                activo = actual is not None and -actual > d["valor"]
            else:
                activo = False
            if activo:
                activos.append({"tipo": d["tipo"], "texto": d["texto"]})
        antes = ((plan.get("validacion") or {}).get("reglas") or {}).get(str(plan["horizonte"])) or {}
        ahora = ((vigente or {}).get("reglas") or {}).get(str(plan["horizonte"])) or {}
        for nombre, regla in antes.items():
            if regla.get("aprobada") and nombre in ahora and not ahora[nombre].get("aprobada"):
                texto = "Una regla que inclinaba el plan dejó de aprobar la prueba histórica."
                activos.append({"tipo": "regla", "texto": texto})
        salida += [
            {
                "plan_id": registro["id"],
                "plan": plan["plan"],
                "horizonte": plan["horizonte"],
                "fecha": plan["fecha"],
                "elegido": bool(plan.get("elegido")),
                **a,
            }
            for a in activos
        ]
    return salida


def avisos_desde_disparadores(disparadores):
    """Una línea por cada plan que el usuario guardó y que tiene motivos para revisarse."""
    grupos = {}
    for d in disparadores:
        if d["elegido"]:
            grupos.setdefault((d["plan_id"], d["plan"], d["horizonte"], d["fecha"]), []).append(d["texto"])
    return [
        f"Revisa tu plan {plan} a {horizonte} meses del {a_fecha(fecha):%d/%m/%Y}: {' '.join(textos)}"
        for (_, plan, horizonte, fecha), textos in sorted(grupos.items())
    ]
