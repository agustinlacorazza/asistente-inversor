"""Tablero macroeconómico y series semanales para gráficos."""

from datetime import timedelta

from inversor.nucleo.fechas import valor_en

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
SERIES_GRAFICOS = {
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


def tablero_desde_series(series_por_nombre):
    salida = {}
    for region, indicadores in INDICADORES.items():
        salida[region] = []
        for clave, nombre, serie, formato, tipo, mejora in indicadores:
            datos = series_por_nombre.get(serie, [])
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


def reducir(serie, hoy, anios=5):
    """Un punto por semana (los datos mensuales quedan igual) para los gráficos."""
    desde = hoy - timedelta(days=365 * anios)
    por_semana = {}
    for d, v in serie:
        if d >= desde:
            por_semana[d.isocalendar()[:2]] = (d, v)
    return [[d.isoformat(), round(v, 4)] for d, v in por_semana.values()]


def series_graficos_desde_datos(series_por_nombre, hoy):
    return {clave: reducir(series_por_nombre.get(serie, []), hoy) for clave, serie in SERIES_GRAFICOS.items()}
