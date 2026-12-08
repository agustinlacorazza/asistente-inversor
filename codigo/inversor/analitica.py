"""Métricas determinísticas a partir de la base: renta variable, bonos, pesos, fondos y tablero macro."""

import statistics
from datetime import timedelta

from . import comun, db, renta_fija
from .comun import valor_en, variacion


def metricas_serie(serie):
    """Serie diaria [(fecha, precio)]. Devuelve None si hay menos de un año de historia útil."""
    if len(serie) < 60:
        return None
    ultima, precio = serie[-1]
    precios = [p for _, p in serie]
    anio = [p for d, p in serie if (ultima - d).days <= 365]
    pico, caida = anio[0], 0.0
    for p in anio:
        pico = max(pico, p)
        caida = min(caida, p / pico - 1)
    diarios = [b / a - 1 for a, b in zip(precios[-127:], precios[-126:])]
    vol = statistics.stdev(diarios) * 252**0.5 if len(diarios) > 2 else None
    cierre_previo = valor_en(serie, ultima.replace(month=1, day=1) - timedelta(days=1))
    m = {
        "precio": precio,
        "fecha": ultima.isoformat(),
        "r1m": variacion(serie, 30),
        "r3m": variacion(serie, 91),
        "r6m": variacion(serie, 182),
        "r12m": variacion(serie, 365),
        "ytd": precio / cierre_previo - 1 if cierre_previo else None,
        "vol": vol,
        "caida": caida,
        "desde_max": precio / max(anio) - 1,
        "tendencia": precio > sum(precios[-200:]) / len(precios[-200:]),
    }
    m["puntaje"] = (m["r6m"] + m["r12m"]) / 2 / vol if vol and m["r6m"] is not None and m["r12m"] is not None else None
    return m


def en_dolares(serie, ccl):
    return [(d, p / valor_en(ccl, d)) for d, p in serie if valor_en(ccl, d)]


def _ccl_del_cedear(cedears, ticker):
    """Precio en pesos / precio en dólar cable; solo si la especie en dólares operó de verdad."""
    pesos, cable = cedears.get(ticker), cedears.get(f"{ticker}C")
    return pesos["c"] / cable["c"] if pesos and cable and cable["v"] >= 500 else None


def renta_variable(base):
    universo = comun.config("universo")["renta_variable"]
    cedears, _ = db.leer_foto(base, "arg_cedears")
    implicitos, _ = db.leer_foto(base, "ccl_implicito")
    referencia = statistics.median(implicitos.values()) if implicitos else None
    salida = []
    for ticker, (nombre, tema) in universo.items():
        m = metricas_serie(db.leer_serie(base, f"px:{ticker}"))
        if not m:
            continue
        local = (cedears or {}).get(ticker)
        implicito = (implicitos or {}).get(ticker) or _ccl_del_cedear(cedears or {}, ticker)
        salida.append(
            {
                "ticker": ticker,
                "nombre": nombre,
                "tema": tema,
                **m,
                "cedear": local["c"] if local else None,
                "prima_ccl": implicito / referencia - 1 if implicito and referencia else None,
            }
        )
    return salida


def acciones_argentinas(base):
    universo = comun.config("universo")
    ccl = db.leer_serie(base, "dolar:ccl")
    panel, _ = db.leer_foto(base, "arg_stocks")
    salida = []
    for ticker, (nombre, tema) in universo["acciones_ar"].items():
        if ticker in universo["adr_usd"]:  # sin historia local: se usa el ADR en dólares
            m = metricas_serie(db.leer_serie(base, f"adr:{ticker}"))
        else:
            m = metricas_serie(en_dolares(db.leer_serie(base, f"ar:{ticker}"), ccl))
        if m:
            local = (panel or {}).get(ticker)
            salida.append(
                {"ticker": ticker, "nombre": nombre, "tema": tema, **m, "precio_ars": local["c"] if local else None}
            )
    return salida


def curva_tesoro(base):
    puntos = []
    for plazo, serie in ((0.25, "px:^IRX"), (5, "px:^FVX"), (10, "px:^TNX")):
        datos = db.leer_serie(base, serie)
        if datos:
            puntos.append((plazo, datos[-1][1] / 100))
    return puntos


def bonos(base, liq=None):
    """(analizados, sin_cronograma)."""
    precios, _ = db.leer_foto(base, "arg_bonds")
    if not precios:
        return [], []
    datos = comun.config("bonos")
    liq = liq or renta_fija.liquidacion(comun.hoy(), datos["feriados_fijos"])
    curva = curva_tesoro(base)
    # La fuente pone el volumen en 0 al empezar cada día: en feriados, fines de semana y antes de la apertura
    # no dice nada sobre la liquidez de cada bono.
    hubo_operaciones = any((precios.get(f"{t}D") or {}).get("v") for t in datos["bonos"])
    salida = []
    for ticker in datos["bonos"]:
        cotizacion = precios.get(f"{ticker}D")
        if not cotizacion:
            continue
        m = renta_fija.analizar(ticker, cotizacion["c"], liq, datos)
        tesoro = renta_fija.tasa_tesoro(m["duracion"], curva)
        salida.append(
            {
                "ticker": ticker,
                "precio": cotizacion["c"],
                "volumen": cotizacion["v"] if hubo_operaciones else None,
                "precio_ars": (precios.get(ticker) or {}).get("c"),
                "spread": m["tir"] - tesoro if tesoro is not None else None,
                **m,
            }
        )
    sin = sorted(
        t
        for t, f in precios.items()
        if t[:2] in ("AO", "AN", "BP") and t[-1] not in "CD" and (f["v"] or not hubo_operaciones)
    )
    return salida, sin


def inflacion_mensual_esperada(base):
    rem = db.leer_serie(base, "bcra:rem_12m", hasta=comun.hoy())
    return (1 + rem[-1][1] / 100) ** (1 / 12) - 1 if rem else None


def banda_en(base, dia):
    """Techo de la banda cambiaria en `dia`; extrapola con el ritmo de los últimos 30 datos publicados."""
    banda = db.leer_serie(base, "bcra:banda_superior")
    if not banda:
        return None
    ultima, valor = banda[-1]
    if dia <= ultima:
        return valor_en(banda, dia)
    desde, anterior = banda[-min(30, len(banda))]
    diario = (valor / anterior) ** (1 / max((ultima - desde).days, 1))
    return valor * diario ** (dia - ultima).days


def pesos(base):
    foto, _ = db.leer_foto(base, "letras")
    precios_n, _ = db.leer_foto(base, "arg_notes")
    precios_b, _ = db.leer_foto(base, "arg_bonds")
    precios = {**(precios_b or {}), **(precios_n or {})}
    ccl = db.leer_serie(base, "dolar:ccl")
    esperada = inflacion_mensual_esperada(base)
    letras = []
    for letra in (foto or {}).get("letras", []):
        vence = comun.a_fecha(letra["fechaVencimiento"])
        dias = (vence - comun.hoy()).days
        if not 0 < dias <= 400:
            continue
        tem, tea = letra["temPorcentaje"] / 100, letra["teaPorcentaje"] / 100
        equilibrio = ccl[-1][1] * (1 + tea) ** (dias / 365) if ccl else None
        banda = banda_en(base, vence)
        letras.append(
            {
                "ticker": letra["ticker"],
                "vence": vence.isoformat(),
                "dias": dias,
                "tem": tem,
                "tea": tea,
                "tna": letra["tnaPorcentaje"] / 100,
                "volumen": letra.get("volumenEfectivoArs") or 0,
                "real": (1 + tem) / (1 + esperada) - 1 if esperada is not None else None,
                "equilibrio": equilibrio,
                "banda_al_vencimiento": banda,
                "precio": (precios.get(letra["ticker"]) or {}).get("c"),
            }
        )
    caucion, fecha_caucion = db.leer_foto(base, "caucion")
    plazos, _ = db.leer_foto(base, "plazo_fijo")
    return {
        "letras": sorted(letras, key=lambda x: x["dias"]),
        "datos_al": (foto or {}).get("fechaActualizacion", "")[:10],
        "inflacion_esperada_mensual": esperada,
        "caucion": [{"dias": d, "tna": t / 100} for d, t in (caucion or [])[:6]],
        "caucion_fecha": fecha_caucion,
        "plazo_fijo": sorted(plazos or [], key=lambda x: -x["tna"])[:10],
    }


def fondos(base):
    """Rendimientos a 1, 3 y 12 meses, llevados al largo exacto del período."""
    foto, _ = db.leer_foto(base, "fci")
    salida = []
    for f in foto or []:
        hoy = comun.a_fecha(f["fecha"])
        fila = {"fondo": f["fondo"], "categoria": f["categoria"], "patrimonio": f["patrimonio"], "fecha": f["fecha"]}
        for periodo, largo in (("1m", 30), ("3m", 91), ("12m", 365)):
            antes = f.get("antes", {}).get(periodo)
            dias = (hoy - comun.a_fecha(antes[1])).days if antes else 0
            fila[f"r{periodo}"] = (f["vcp"] / antes[0]) ** (largo / dias) - 1 if dias >= largo * 0.6 else None
        salida.append(fila)
    return sorted(salida, key=lambda x: (x["categoria"], -x["patrimonio"]))


# (clave, nombre, serie, formato, cambio: "rel" porcentual | "dif" en puntos, mejora al: "sube" | "baja" | None)
INDICADORES = {
    "argentina": [
        ("inflacion", "Inflación mensual", "bcra:inflacion_mensual", "pct100", "dif", "baja"),
        ("inflacion_anual", "Inflación interanual", "bcra:inflacion_anual", "pct100", "dif", "baja"),
        ("rem", "Inflación esperada 12m (REM)", "bcra:rem_12m", "pct100", "dif", "baja"),
        ("ccl", "Dólar CCL", "dolar:ccl", "pesos", "rel", None),
        ("mep", "Dólar MEP", "dolar:mep", "pesos", "rel", None),
        ("oficial", "Dólar oficial", "dolar:oficial", "pesos", "rel", None),
        ("riesgo", "Riesgo país", "riesgo_pais", "pb", "dif", "baja"),
        ("reservas", "Reservas del BCRA (millones)", "bcra:reservas", "usd", "rel", "sube"),
        ("badlar", "Tasa BADLAR (TNA)", "bcra:badlar", "pct100", "dif", None),
        ("acciones", "Acciones argentinas en US$ (ARGT)", "px:ARGT", "usd2", "rel", "sube"),
    ],
    "mundo": [
        ("sp500", "S&P 500", "px:SPY", "usd2", "rel", "sube"),
        ("nasdaq", "Nasdaq 100", "px:QQQ", "usd2", "rel", "sube"),
        ("chips", "Semiconductores", "px:SMH", "usd2", "rel", "sube"),
        ("ia", "Robótica e IA", "px:BOTZ", "usd2", "rel", "sube"),
        ("wti", "Petróleo WTI", "px:CL=F", "usd2", "rel", None),
        ("brent", "Petróleo Brent", "px:BZ=F", "usd2", "rel", None),
        ("oro", "Oro (ETF GLD)", "px:GLD", "usd2", "rel", None),
        ("t10", "Tesoro EE.UU. 10 años", "px:^TNX", "pct100", "dif", "baja"),
        ("t3m", "Tesoro EE.UU. 3 meses", "px:^IRX", "pct100", "dif", None),
        ("dxy", "Índice dólar (DXY)", "px:DX-Y.NYB", "num", "rel", None),
        ("vix", "Volatilidad (VIX)", "px:^VIX", "num", "dif", "baja"),
        ("emergentes", "Emergentes", "px:EEM", "usd2", "rel", "sube"),
        ("brasil", "Brasil", "px:EWZ", "usd2", "rel", "sube"),
    ],
}
MENSUALES = {"bcra:inflacion_mensual", "bcra:inflacion_anual", "bcra:rem_12m"}


def serie_de(base, nombre):
    return db.leer_serie(base, nombre, hasta=comun.hoy())


def tablero(base):
    salida = {}
    for region, indicadores in INDICADORES.items():
        salida[region] = []
        for clave, nombre, serie, formato, tipo, mejora in indicadores:
            datos = serie_de(base, serie)
            if not datos:
                continue
            ultima, valor = datos[-1]
            tolerancia = 45 if serie in MENSUALES else 10
            fila = {
                "clave": clave,
                "nombre": nombre,
                "valor": valor,
                "fecha": ultima.isoformat(),
                "formato": formato,
                "tipo": tipo,
                "mejora": mejora,
            }
            for periodo, dias in (("mes", 30), ("anio", 365)):
                antes = valor_en(datos, ultima - timedelta(days=dias), tolerancia)
                fila[periodo] = None if antes is None else (valor / antes - 1 if tipo == "rel" else valor - antes)
            salida[region].append(fila)
    return salida


def reducir(serie, anios=5):
    """Un punto por semana (los datos mensuales quedan igual) para los gráficos."""
    desde = comun.hoy() - timedelta(days=365 * anios)
    por_semana = {}
    for d, v in serie:
        if d >= desde:
            por_semana[d.isocalendar()[:2]] = (d, v)
    return [[d.isoformat(), round(v, 4)] for d, v in por_semana.values()]


def series_graficos(base):
    ids = {
        "ccl": "dolar:ccl",
        "mep": "dolar:mep",
        "oficial": "dolar:oficial",
        "banda_superior": "bcra:banda_superior",
        "banda_inferior": "bcra:banda_inferior",
        "riesgo": "riesgo_pais",
        "reservas": "bcra:reservas",
        "inflacion": "bcra:inflacion_mensual",
        "badlar": "bcra:badlar",
        "tamar": "bcra:tamar",
        "argt": "px:ARGT",
        "spy": "px:SPY",
        "qqq": "px:QQQ",
        "iwm": "px:IWM",
        "smh": "px:SMH",
        "botz": "px:BOTZ",
        "xle": "px:XLE",
        "wti": "px:CL=F",
        "brent": "px:BZ=F",
        "oro": "px:GLD",
        "t10": "px:^TNX",
        "t3m": "px:^IRX",
        "dxy": "px:DX-Y.NYB",
        "vix": "px:^VIX",
        "eem": "px:EEM",
    }
    return {clave: reducir(serie_de(base, serie)) for clave, serie in ids.items()}
