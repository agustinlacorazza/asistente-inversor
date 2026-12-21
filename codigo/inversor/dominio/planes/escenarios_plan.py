"""Construcción de precios diarios en dólares y matriz histórica/estrés para planes."""

from datetime import date, timedelta

from inversor.dominio.proyecciones.expectativas import (
    accion,
    beta,
    perdida_esperada,
    pesos_en_dolares,
    tasa_libre,
)
from inversor.dominio.reglas.backtest import fines_de_mes
from inversor.dominio.renta_fija.rendimiento import hpr
from inversor.dominio.renta_variable.metricas import en_dolares
from inversor.dominio.riesgo.escenarios import CLASES, cambio, empalmar, ventanas
from inversor.dominio.riesgo.escenarios import matriz as construir_matriz_base
from inversor.nucleo.fechas import sumar_meses, valor_en
from inversor.nucleo.formato import num, pct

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


def costo_de(dia, clase, instrumento, meses):
    """Costo de operar un instrumento en el plan. Una letra que se tiene hasta el vencimiento no paga la venta."""
    costo = dia.costos[GRUPO_COSTO[clase]]
    if clase == "pesos":
        plazo = (sumar_meses(dia.hoy, meses) - dia.hoy).days
        if instrumento["dias"] <= plazo:
            return costo / 2
    return costo


def factor_tenencia(cfg, meses):
    """Parte del costo de comprar y vender que carga un plazo de `meses`: `meses / tenencia`, a lo sumo entero.

    Quien aporta y mantiene no vende al terminar el plazo del plan: el ida y vuelta se reparte en el tiempo que
    declara tener cada compra (`tenencia_costo_meses`). Sin ese dato, se carga entero."""
    tenencia = cfg.get("tenencia_costo_meses")
    return 1.0 if not tenencia else min(1.0, meses / tenencia)


def costo_del_plazo(dia, clase, instrumento, meses):
    """Lo que el costo le resta al rendimiento esperado del plazo.

    Sin `tenencia_costo_meses` es el costo de operar. Con tenencia, lo que no vence reparte el ida y vuelta en esos
    meses. Las letras y los bonos CER no se venden: pagan la compra, entera si vencen dentro del plazo (la siguiente se
    compra de nuevo) y repartida hasta el vencimiento si vencen después."""
    costo = costo_de(dia, clase, instrumento, meses)
    if not dia.cfg.get("tenencia_costo_meses"):
        return costo
    if clase != "pesos":
        return costo * factor_tenencia(dia.cfg, meses)
    plazo = (sumar_meses(dia.hoy, meses) - dia.hoy).days
    if instrumento["dias"] <= plazo:
        return costo
    return dia.costos["pesos"] / 2 * plazo / instrumento["dias"]


def pesos_de_estres(dia, meses, episodios_n):
    """Peso de cada fila de estrés al plazo: los episodios (en conjunto `peso_estres_pct` por año) y el impago.

    Una crisis es menos probable en 3 meses que en 12: la probabilidad anual se lleva al plazo. El impago pesa lo
    que dice el perfil (`probabilidad_default_anual_pct`), que es lo mismo que se descuenta de los bonos."""
    anios = meses / 12
    episodios = 1 - (1 - dia.cfg["peso_estres_pct"] / 100) ** anios
    impago = 1 - (1 - dia.perfil["proyecciones"]["probabilidad_default_anual_pct"] / 100) ** anios
    return [episodios / episodios_n] * episodios_n + [impago] if episodios_n else [impago]


def backtest_clases():
    """Clases cuya historia fija desde cuándo hay escenarios (las acciones argentinas se promedian)."""
    return ("mercado_amplio", "tecnologia_ia", "energia", "refugio", "cripto")


def precios_usd(serie, universo, cfg, ticker, clase):
    """Precio diario en dólares, con el sustituto declarado antes de que existiera.

    `serie(nombre)` devuelve [(fecha, valor)]. La usan los planes de hoy y su seguimiento."""
    if clase == "acciones_ar":
        if ticker in universo["adr_usd"]:
            return serie(f"adr:{ticker}")
        return en_dolares(serie(f"ar:{ticker}"), serie("dolar:ccl"))
    sustituto = cfg["sustitutos"].get(ticker)
    propia = serie(f"px:{ticker}")
    return empalmar(propia, serie(f"px:{sustituto}")) if sustituto else propia


def inicio_comun(dia, dentro):
    if dia.cfg["inicio_comun"]:
        from inversor.nucleo.fechas import a_fecha

        return a_fecha(dia.cfg["inicio_comun"])
    series = [dia.spy, dia.ccl, dia.riesgo_pais]
    series += [dia.serie_usd(i["ticker"], c) for c, lista in dentro.items() if c in backtest_clases() for i in lista]
    return max(s[0][0] for s in series if s)


def _canasta(dia, clase, lista, desde, hasta):
    cambios = [(i["q"], cambio(dia.serie_usd(i["ticker"], clase), desde, hasta)) for i in lista]
    con_dato = [(q, c) for q, c in cambios if c is not None]
    if not con_dato or (clase != "acciones_ar" and len(con_dato) < len(cambios)):
        return None
    return sum(q * c for q, c in con_dato) / sum(q for q, _ in con_dato)


def _ventana(dia, dentro, desde, hasta, meses, r_pesos):
    riesgo0, riesgo1 = valor_en(dia.riesgo_pais, desde), valor_en(dia.riesgo_pais, hasta)
    dolar = cambio(dia.ccl, desde, hasta)
    spy = cambio(dia.spy, desde, hasta)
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
                * hpr(i["ticker"], i["precio_usd"], max(i["tir"] + salto, 0.005), dia.liq, meses, dia.datos_bonos)
                for i in lista
            )
        elif clase in r_pesos:
            fila[clase] = (1 + r_pesos[clase]) / (1 + dolar) - 1
        else:
            valor = _canasta(dia, clase, lista, desde, hasta)
            if valor is None:
                return None
            fila[clase] = valor
    return fila


def periodo_declarado(e):
    """(desde, hasta) del episodio de estrés tal como lo declara el perfil: del fin del mes anterior al del último."""
    desde = date(int(e["desde"][:4]), int(e["desde"][5:7]), 1) - timedelta(days=1)
    hasta = sumar_meses(date(int(e["hasta"][:4]), int(e["hasta"][5:7]), 1), 1) - timedelta(days=1)
    return desde, hasta


def episodios(dia, meses):
    """[(episodio del perfil, nombre, desde, hasta)] ajustados al plazo del plan."""
    fines = fines_de_mes(dia.spy)
    salida = []
    for e in dia.perfil["proyecciones"].get("estres", []):
        desde, hasta = periodo_declarado(e)
        nombre = e["nombre"]
        # El riesgo se mide al plazo del plan: de un episodio largo se toman sus peores `meses` para el S&P 500.
        dentro_del_episodio = [d for d in fines if desde - timedelta(days=7) <= d <= hasta]
        tramos = [t for t in ventanas(dentro_del_episodio, meses) if cambio(dia.spy, *t) is not None]
        if tramos:
            desde, hasta = min(tramos, key=lambda t: cambio(dia.spy, *t))
            nombre = f"{nombre} (peores {meses} meses)"
        salida.append((e, nombre, desde, hasta))
    return salida


def _estres(dia, dentro, meses, r_pesos, columnas):
    peores = {c: min(v) for c, v in columnas.items()}
    p = dia.perfil["proyecciones"]
    salida = []
    for e, nombre, desde, hasta in episodios(dia, meses):
        fila = {"spy": cambio(dia.spy, desde, hasta)}
        for clase, lista in dentro.items():
            if clase == "dolares":
                fila[clase] = 0.0
            elif clase == "bonos_usd":
                fila[clase] = e["bonos_pct"] / 100
            elif clase in r_pesos:
                fila[clase] = e["pesos_pct"] / 100
            else:
                fila[clase] = _canasta(dia, clase, lista, desde, hasta)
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


def matriz(dia, dentro, meses, mu, factor=1.0):
    """Escenarios de `meses` meses: ventanas reales, episodios de estrés y un incumplimiento."""
    inicio = inicio_comun(dia, dentro)
    fines = [d for d in fines_de_mes(dia.spy) if d >= inicio]
    r_pesos = {c: dia.rendimiento_en_pesos(dentro[c][0], meses) for c in ("pesos", "liquidez") if c in dentro}
    filas = []
    for desde, hasta in ventanas(fines, meses):
        fila = _ventana(dia, dentro, desde, hasta, meses, r_pesos)
        if fila:
            filas.append((f"{desde:%m/%Y} a {hasta:%m/%Y}", fila))
    if not filas:
        raise ValueError("No hay historia suficiente para armar escenarios.")
    clases = [c for c in CLASES if c in dentro]
    columnas = {c: [f[c] for _, f in filas] for c in clases}
    spy = [f["spy"] for _, f in filas]
    estres = _estres(dia, dentro, meses, r_pesos, {**columnas, "spy": spy})
    m = construir_matriz_base(
        columnas,
        [n for n, _ in filas],
        estres,
        dia.cfg["peso_estres_pct"] / 100,
        mu,
        factor,
        extra={"spy": (spy, [f["spy"] for _, f in estres], dia.esperado_spy(meses))},
        pesos_estres=pesos_de_estres(dia, meses, len(estres) - 1),
    )
    m["historicos"] = len(filas)
    m["independientes"] = len(filas) / meses
    m["desde"] = filas[0][0][:7]
    return m


def esperado_instrumento(dia, clase, instrumento, meses, inclinacion=0.0):
    """{mu, componentes, confianza, fuentes, texto} del instrumento al horizonte, en dólares."""
    ticker, costo = instrumento["ticker"], costo_del_plazo(dia, clase, instrumento, meses)
    repartido = ""
    if costo and costo < costo_de(dia, clase, instrumento, meses):
        hasta = "hasta el vencimiento" if clase == "pesos" else f"en {dia.cfg['tenencia_costo_meses']} meses"
        repartido = f" (repartido {hasta})"
    rf = tasa_libre(dia.irx, meses)
    fecha_irx = dia.serie("px:^IRX")[-1][0]
    base_irx = f"Tesoro de EE.UU. a 3 meses ({num(dia.irx, 2)}% al {fecha_irx:%d/%m/%Y}), Yahoo"
    if clase == "bonos_usd":
        p = dia.perfil["proyecciones"]
        carry = hpr(
            ticker,
            instrumento["precio_usd"],
            instrumento["tir"],
            dia.liq,
            meses,
            dia.datos_bonos,
            reinvertir_a=instrumento["tir"],
        )
        perdida = perdida_esperada(p["probabilidad_default_anual_pct"] / 100, p["recupero_pct"] / 100, meses)
        # El mercado también opina: del spread contra el Tesoro, una fracción paga el riesgo de impago y el
        # resto, liquidez y aversión. Se toma la mayor de las dos pérdidas: nunca menos que lo que el mercado ya
        # descuenta.
        fraccion = (dia.cfg.get("impago") or {}).get("fraccion_del_spread")
        spread = instrumento.get("spread")
        if fraccion is not None and spread is not None:
            perdida = max(perdida, fraccion * max(spread, 0.0) * meses / 12)
        return {
            "mu": carry - perdida - costo,
            "confianza": "alta",
            "componentes": {"carry": carry, "perdida_esperada": -perdida, "costo": -costo},
            "fuentes": [
                "data912 (precio)",
                "cronograma de config/bonos.json",
                "probabilidad de incumplimiento y recupero: supuestos del perfil; spread del mercado contra el Tesoro",
            ],
            "texto": f"TIR {pct(instrumento['tir'])} anual en dólares: en {meses} meses rinde {pct(carry)} "
            f"si el precio acompaña esa tasa; se descuentan {pct(perdida)} de riesgo de "
            f"incumplimiento y {pct(costo)} de costos{repartido}.",
        }
    if clase == "dolares":
        return {
            "mu": -costo,
            "confianza": "alta",
            "componentes": {"costo": -costo},
            "fuentes": ["ArgentinaDatos (dólar MEP)"],
            "texto": f"No rinde: es la reserva que no se mueve en dólares. Se descuenta {pct(costo)} de "
            f"comprarlos como MEP{repartido}.",
        }
    if clase in ("pesos", "liquidez"):
        r = dia.rendimiento_en_pesos(instrumento, meses)
        dolar = dia.escenarios_dolar(meses)
        mu = pesos_en_dolares(r, dolar, costo)
        equilibrio = dia.ccl[-1][1] * (1 + r)
        fuente = dia.fuente_caucion if clase == "liquidez" else "ArgentinaDatos (letras y bonos CER), data912 (precio)"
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
    crudo = beta(dia.serie_usd(ticker, clase), dia.spy, dia.hoy)
    b = 1.0 if crudo is None else crudo
    mu = accion(rf, b, dia.prima, meses, costo, inclinacion)
    premio = mu - rf - inclinacion + costo
    fuentes = [
        base_irx,
        f"beta de 3 años contra SPY (Yahoo): {num(b, 2)}"
        + (" (sin historia suficiente, se usa 1)" if crudo is None else ""),
    ]
    prima = dia.cfg["prima_acciones"]
    fuentes.append(
        f"prima de mercado: {prima['fuente']} ({prima['fecha']})" if dia.prima is not None else "prima de mercado: s/d"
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
            if dia.prima is not None
            else ", sin prima porque falta su fuente"
        )
        + (f", {pct(inclinacion, signo=True)} por una regla aprobada" if inclinacion else "")
        + f", menos {pct(costo)} de costos{repartido}.",
    }
