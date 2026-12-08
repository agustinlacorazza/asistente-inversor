"""Textos de situación de mercado y señales a partir del tablero."""

from inversor.nucleo.fechas import a_fecha
from inversor.nucleo.formato import num, pct

MESES = (
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)
UMBRALES = {"inflacion": 0.15, "inflacion_anual": 0.5, "rem": 0.5, "riesgo": 30, "t10": 0.15, "vix": 2.0}


def mes_de(fecha):
    d = a_fecha(fecha)
    return f"{MESES[d.month - 1]} de {d.year}"


def valor_texto(fila, valor=None):
    v = fila["valor"] if valor is None else valor
    return {
        "pct100": f"{num(v, 1)}%",
        "pesos": f"${num(v)}",
        "pb": f"{num(v)} puntos",
        "usd": f"US${num(v)}",
        "usd2": f"US${num(v, 2)}",
        "num": num(v, 1),
    }[fila["formato"]]


def cambio_texto(fila, periodo):
    c = fila[periodo]
    if c is None:
        return "s/d"
    if fila["tipo"] == "rel":
        return pct(c, signo=True)
    unidad = " pp" if fila["formato"] == "pct100" else (" pb" if fila["formato"] == "pb" else "")
    return ("+" if c > 0 else "") + num(c, 0 if fila["formato"] == "pb" else 1) + unidad


def senal(fila, periodo="mes"):
    """'mejora' | 'estable' | 'empeora' | None (sin lectura buena o mala)."""
    c = fila[periodo]
    if fila["mejora"] is None or c is None:
        return None
    if abs(c) < UMBRALES.get(fila["clave"], 0.02):
        return "estable"
    return "mejora" if (c > 0) == (fila["mejora"] == "sube") else "empeora"


def _movimiento(fila, periodo, sujeto, subio="subió", bajo="bajó"):
    c = fila[periodo]
    if c is None:
        return None
    if abs(c) < (0.002 if fila["tipo"] == "rel" else 0.05):
        return f"{sujeto} se mantuvo en {valor_texto(fila)}"
    verbo = subio if c > 0 else bajo
    magnitud = pct(abs(c)) if fila["tipo"] == "rel" else cambio_texto({**fila, periodo: abs(c)}, periodo).lstrip("+")
    return f"{sujeto} {verbo} {magnitud}, a {valor_texto(fila)}"


def _frases(filas, periodo, pedidos):
    por_clave = {f["clave"]: f for f in filas}
    partes = [_movimiento(por_clave[c], periodo, *textos) for c, *textos in pedidos if c in por_clave]
    return [p for p in partes if p]


def situacion(tablero):
    ar, mundo = tablero["argentina"], tablero["mundo"]
    por_ar = {f["clave"]: f for f in ar}
    salida = {}
    for region, filas, bloques in (
        (
            "argentina",
            ar,
            (
                (
                    "Dólar y reservas",
                    (
                        ("ccl", "el dólar CCL"),
                        ("oficial", "el dólar oficial"),
                        ("reservas", "las reservas del BCRA", "subieron", "bajaron"),
                    ),
                ),
                (
                    "Deuda, acciones y tasas",
                    (
                        ("riesgo", "el riesgo país"),
                        ("acciones", "las acciones argentinas", "subieron", "bajaron"),
                        ("badlar", "la tasa BADLAR"),
                    ),
                ),
            ),
        ),
        (
            "mundo",
            mundo,
            (
                ("Bolsas", (("sp500", "el S&P 500"), ("emergentes", "el índice de emergentes"), ("brasil", "Brasil"))),
                (
                    "Tecnología e inteligencia artificial",
                    (
                        ("nasdaq", "el Nasdaq 100"),
                        ("chips", "el índice de semiconductores"),
                        ("ia", "el de robótica e IA"),
                    ),
                ),
                ("Energía y refugio", (("wti", "el petróleo WTI"), ("brent", "el Brent"), ("oro", "el oro"))),
                (
                    "Tasas y riesgo",
                    (
                        ("t10", "la tasa del Tesoro a 10 años"),
                        ("dxy", "el índice dólar"),
                        ("vix", "la volatilidad VIX"),
                    ),
                ),
            ),
        ),
    ):
        textos = {}
        for periodo, nombre in (("mes", "ultimo_mes"), ("anio", "ultimo_anio")):
            parrafos = []
            for titulo, pedidos in bloques:
                frases = _frases(filas, periodo, pedidos)
                if frases:
                    texto = "; ".join(frases)
                    parrafos.append({"titulo": titulo, "texto": texto[0].upper() + texto[1:] + "."})
            textos[nombre] = parrafos
        if region == "argentina" and "inflacion" in por_ar:
            inf = por_ar["inflacion"]
            precios = f"La inflación de {mes_de(inf['fecha'])} fue {valor_texto(inf)}"
            if "inflacion_anual" in por_ar:
                precios += f" ({valor_texto(por_ar['inflacion_anual'])} en un año)"
            if "rem" in por_ar:
                precios += f"; las consultoras esperan {valor_texto(por_ar['rem'])} para los próximos 12 meses"
            textos["ultimo_mes"].insert(0, {"titulo": "Precios", "texto": precios + "."})
        textos["senales"] = [
            {
                "nombre": f["nombre"],
                "senal": senal(f),
                "senal_anio": senal(f, "anio"),
                "valor": valor_texto(f),
                "mes": cambio_texto(f, "mes"),
                "anio": cambio_texto(f, "anio"),
                "fecha": f["fecha"],
            }
            for f in filas
        ]
        salida[region] = textos
    return salida
