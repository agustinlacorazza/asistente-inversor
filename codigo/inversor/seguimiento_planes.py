"""Qué pasó con los planes guardados: cierre al vencer, acierto acumulado y disparadores de revisión.

El resultado de un plan es en dólares y neto del costo estimado al armarlo, para compararlo con su rango:
- acciones y oro: precio en dólares de la fecha de los datos contra el del fin;
- bonos: precio en dólares más cupones y amortizaciones cobrados;
- letras: la tasa en pesos fijada al armar el plan, pasada a dólares con el CCL del fin;
- liquidez: BADLAR día por día, pasada a dólares; dólares sin invertir: 0.
Si falta un precio, el plan queda abierto: nunca se completa con un número inventado.
"""

from datetime import timedelta

from . import comun, db, mercado_plan, planes_config, renta_fija
from .comun import valor_en

DATOS_AL_DIA = 4  # el CCL tiene que llegar hasta (fin − estos días): fines de semana y feriados
ESPERADO = {"dentro_del_rango": 0.80, "supero_var": 0.05}


class _Mercado:
    """Series de la base, leídas una sola vez."""

    def __init__(self, base):
        self.base = base
        self.universo = comun.config("universo")
        self.bonos = comun.config("bonos")
        self.cfg = planes_config.cargar()
        self._series = {}

    def serie(self, nombre):
        if nombre not in self._series:
            self._series[nombre] = db.leer_serie(self.base, nombre)
        return self._series[nombre]

    def rendimiento(self, posicion, plan, desde, hasta, fin):
        """Rendimiento en dólares de una posición entre `desde` y `hasta` (≤ `fin`), o None si falta un dato."""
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
                # La tasa de la letra queda fijada al comprar: antes del fin se devenga en proporción.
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
                f["interes"] + f["capital"]
                for f in renta_fija.flujos(ticker, self.bonos)
                if desde < f["fecha"] <= hasta
            )
            return (precio + cobrado) / posicion["precio"] - 1
        serie = mercado_plan.precios_usd(self.serie, self.universo, self.cfg, ticker, clase)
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


def _abiertos(base):
    """(registro, desde, fin) de los planes sin resultado."""
    for registro in db.planes_abiertos(base):
        desde = comun.a_fecha(registro["plan"]["fecha"])
        yield registro, desde, comun.sumar_meses(desde, registro["plan"]["horizonte"])


def cerrar_vencidos(base):
    """Guarda el resultado de los planes cuyo plazo ya pasó. Cada plan se cierra una sola vez."""
    mercado, cerrados = _Mercado(base), 0
    ccl = mercado.serie("dolar:ccl")
    for registro, desde, fin in _abiertos(base):
        if fin >= comun.hoy() or not ccl or ccl[-1][0] < fin - timedelta(days=DATOS_AL_DIA):
            continue
        plan = registro["plan"]
        posiciones = db.posiciones_de_plan(base, registro["id"])
        resultado = mercado.resultado(plan, posiciones, desde, fin, fin) if posiciones else None
        if resultado is None:
            continue
        m = plan["metricas"]
        db.guardar_resultado_plan(
            base,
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
        cerrados += 1
    return cerrados


def acierto(base):
    """Cuántas veces el resultado real cayó en el rango y cuántas superó el VaR, contra lo esperado.

    Cuenta un plan del sistema por perfil, plazo y mes (el primero): volver a generar no infla la muestra."""
    vistos, grupos = set(), {}
    for r in db.resultados_de_planes(base):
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


def disparadores(base):
    """Motivos para revisar antes de tiempo, de cada plan en curso, con los datos de hoy."""
    mercado, hoy = _Mercado(base), comun.hoy()
    ccl = [p for p in mercado.serie("dolar:ccl") if p[0] <= hoy]
    riesgo = [p for p in mercado.serie("riesgo_pais") if p[0] <= hoy]
    vigente = db.ultima_validacion(base)
    salida = []
    for registro, desde, fin in _abiertos(base):
        if fin <= hoy:
            continue
        plan = registro["plan"]
        activos = []
        for d in plan.get("disparadores", []):
            if d["tipo"] == "ccl":
                activo = bool(ccl) and ccl[-1][1] > d["valor"]
            elif d["tipo"] == "riesgo_pais":
                activo = bool(riesgo) and riesgo[-1][1] > d["valor"]
            elif d["tipo"] == "vencimiento":
                activo = comun.a_fecha(d["valor"]) <= hoy and comun.a_fecha(d["valor"]) < fin
            elif d["tipo"] == "caida" and d["valor"] > 0 and ccl and ccl[-1][0] > desde:
                actual = mercado.resultado(plan, db.posiciones_de_plan(base, registro["id"]), desde, ccl[-1][0], fin)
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


def avisos(base):
    """Una línea por cada plan que el usuario guardó y que tiene motivos para revisarse."""
    grupos = {}
    for d in disparadores(base):
        if d["elegido"]:
            grupos.setdefault((d["plan_id"], d["plan"], d["horizonte"], d["fecha"]), []).append(d["texto"])
    return [
        f"Revisa tu plan {plan} a {horizonte} meses del {comun.a_fecha(fecha):%d/%m/%Y}: {' '.join(textos)}"
        for (_, plan, horizonte, fecha), textos in sorted(grupos.items())
    ]
