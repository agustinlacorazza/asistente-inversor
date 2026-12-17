"""Cartera del mes: asignación del perfil, ajustes dentro de bandas y límites que nunca se violan."""

from decimal import Decimal

from inversor.nucleo.dinero import cantidad_lotes
from inversor.nucleo.fechas import a_fecha
from inversor.nucleo.formato import num, pct

CLASES = {
    "mercado_amplio": "Mercado amplio",
    "tecnologia_ia": "Tecnología e IA",
    "energia": "Energía",
    "refugio": "Refugio",
    "bonos_usd": "Bonos en dólares",
    "pesos": "Pesos",
}
LIQUIDEZ = "LIQUIDEZ"
TEMAS = ("tecnologia_ia", "energia")


def elegir_bonos(bonos, reglas):
    """Mejor spread por unidad de duración, con distintos vencimientos y al menos uno de ley NY."""
    aptos = [
        b for b in bonos if b["duracion"] <= reglas["duracion_maxima"] and b["volumen"] != 0 and b["spread"] is not None
    ]
    aptos.sort(key=lambda b: -b["spread"] / max(b["duracion"], 0.5))
    elegidos = []
    if reglas.get("al_menos_uno_ley_ny"):
        elegidos += [b for b in aptos if b["ley"] == "ny"][:1]
    for b in aptos:
        if len(elegidos) >= reglas["cantidad"]:
            break
        if all(b["ticker"][2:] != e["ticker"][2:] for e in elegidos):
            elegidos.append(b)
    return elegidos[: reglas["cantidad"]]


def elegir_letra(letras, reglas):
    aptas = [
        letra
        for letra in letras
        if reglas["dias_minimos"] <= letra["dias"] <= reglas["dias_maximos"]
        and letra["volumen"] >= reglas["volumen_minimo_ars"]
        and letra["real"] is not None
        and letra["real"] > 0
    ]
    return max(aptas, key=lambda letra: letra["tem"], default=None)


def construir(perfil, bonos, letras, tendencias=None, ajustes=None):
    """Devuelve (filas, recortes). Los pesos de las filas suman 100."""
    filas, recortes, _ = construir_detallado(perfil, bonos, letras, tendencias=tendencias, ajustes=ajustes)
    return filas, recortes


def construir_detallado(perfil, bonos, letras, tendencias=None, ajustes=None):
    """Devuelve `(filas, recortes, recortes_detalle)` sin alterar los textos de `recortes` (`v4` §2.4.2d)."""
    limites = perfil["limites"]
    recortes = []
    recortes_detalle = []
    estrategico = {t: p for v in perfil["vehiculos"].values() for t, p in v.items()}
    clase_de = {t: c for c, v in perfil["vehiculos"].items() for t in v}
    nombre_clase = CLASES
    pesos = dict(estrategico)
    motivos = {t: "Peso del perfil" for t in pesos}

    def anotar(texto):
        recortes.append(texto)

    for t in list(pesos):
        if tendencias and tendencias.get(t) is False:
            pesos[t] /= 2
            motivos[t] = "Reducido a la mitad: bajo su promedio de 200 días (filtro aprobado)"

    objetivo_clase = {c: perfil["asignacion"].get(c, 0) for c in ("bonos_usd", "pesos")}
    cambiado = {}
    for a in ajustes or []:
        objetivo, delta = a["objetivo"], float(a["delta_pp"])
        grupo = str(a.get("grupo") or "")
        if objetivo in pesos:
            banda = limites["banda_instrumento_pp"]
            tipo_banda = "banda_instrumento"
        elif objetivo in objetivo_clase or objetivo in perfil["vehiculos"]:
            banda = limites["banda_clase_pp"]
            tipo_banda = "banda_clase"
        else:
            anotar(f"Se ignoró un ajuste sobre '{objetivo}': no está en la cartera.")
            recortes_detalle.append(
                {
                    "tipo": "fuera_de_cartera",
                    "objetivo": objetivo,
                    "pedido_pp": delta,
                    "aplicado_pp": 0.0,
                    "limite": None,
                    "grupo": grupo,
                }
            )
            continue
        previo = cambiado.get(objetivo, 0)
        aplicado = max(-banda, min(banda, previo + delta)) - previo
        if abs(aplicado - delta) > 1e-9:
            anotar(f"Ajuste de {objetivo} recortado de {delta:+.1f} a {aplicado:+.1f} puntos (banda ±{banda}).")
            recortes_detalle.append(
                {
                    "tipo": tipo_banda,
                    "objetivo": objetivo,
                    "pedido_pp": delta,
                    "aplicado_pp": float(aplicado),
                    "limite": float(banda),
                    "grupo": grupo,
                }
            )
        cambiado[objetivo] = previo + aplicado
        if objetivo in pesos:
            pesos[objetivo] = max(0, pesos[objetivo] + aplicado)
            motivos[objetivo] = a.get("motivo") or "Ajuste táctico"
        elif objetivo in objetivo_clase:
            objetivo_clase[objetivo] = max(0, objetivo_clase[objetivo] + aplicado)
        else:
            tickers = list(perfil["vehiculos"][objetivo])
            for t in tickers:
                pesos[t] = max(0, pesos[t] + aplicado / len(tickers))
                motivos[t] = a.get("motivo") or "Ajuste táctico"

    for t in pesos:
        if pesos[t] > limites["max_por_instrumento"]:
            antes = float(pesos[t])
            anotar(f"{t} limitado al {limites['max_por_instrumento']}% por instrumento.")
            pesos[t] = limites["max_por_instrumento"]
            recortes_detalle.append(
                {
                    "tipo": "max_por_instrumento",
                    "objetivo": t,
                    "pedido_pp": antes,
                    "aplicado_pp": float(pesos[t]),
                    "limite": float(limites["max_por_instrumento"]),
                    "grupo": "",
                }
            )
    for tema in TEMAS:
        total = sum(p for t, p in pesos.items() if clase_de[t] == tema)
        if total > limites["max_por_tema"]:
            anotar(f"{nombre_clase[tema]} limitado al {limites['max_por_tema']}% por tema.")
            recortes_detalle.append(
                {
                    "tipo": "max_por_tema",
                    "objetivo": tema,
                    "pedido_pp": float(total),
                    "aplicado_pp": float(limites["max_por_tema"]),
                    "limite": float(limites["max_por_tema"]),
                    "grupo": "",
                }
            )
            for t in pesos:
                if clase_de[t] == tema:
                    pesos[t] *= limites["max_por_tema"] / total

    filas = [
        {"ticker": t, "clase": clase_de[t], "peso": p, "estrategico": estrategico[t], "motivo": motivos[t]}
        for t, p in pesos.items()
        if p > 0
    ]

    elegidos = elegir_bonos(bonos, perfil["bonos"]) if objetivo_clase["bonos_usd"] > 0 else []
    cupo_bonos = objetivo_clase["bonos_usd"] if elegidos else 0
    if objetivo_clase["bonos_usd"] > 0 and not elegidos:
        anotar(f"Ningún bono cumple las reglas: su {num(objetivo_clase['bonos_usd'])}% quedó en liquidez.")
    if elegidos:
        cada_uno = cupo_bonos / len(elegidos)
        tope = min(limites["max_por_instrumento"], limites["max_deuda_tesoro_ar"] / len(elegidos))
        if cada_uno > tope + 1e-9:
            anotar(f"Bonos limitados a {tope:.1f}% cada uno.")
            recortes_detalle.append(
                {
                    "tipo": "max_por_instrumento",
                    "objetivo": "bonos_usd",
                    "pedido_pp": float(cada_uno),
                    "aplicado_pp": float(tope),
                    "limite": float(tope),
                    "grupo": "",
                }
            )
            cada_uno = tope
        cupo_bonos = cada_uno * len(elegidos)
        for b in elegidos:
            filas.append(
                {
                    "ticker": b["ticker"],
                    "clase": "bonos_usd",
                    "peso": cada_uno,
                    "estrategico": perfil["asignacion"]["bonos_usd"] / len(elegidos),
                    "motivo": f"TIR {pct(b['tir'])}, duración {num(b['duracion'], 1)}, "
                    f"ley {'Nueva York' if b['ley'] == 'ny' else 'argentina'}",
                }
            )

    letra = elegir_letra(letras, perfil["pesos"])
    en_letra = 0
    if letra:
        deseado = max(0, objetivo_clase["pesos"] - limites["min_liquidez"])
        margen = max(0, limites["max_deuda_tesoro_ar"] - cupo_bonos)
        en_letra = min(deseado, margen, limites["max_por_instrumento"])
        if en_letra < deseado - 1e-9:
            anotar(
                f"Letra reducida de {deseado:.1f}% a {en_letra:.1f}%: la deuda del Tesoro argentino "
                f"no puede superar {limites['max_deuda_tesoro_ar']}%."
            )
            recortes_detalle.append(
                {
                    "tipo": "max_por_instrumento",
                    "objetivo": letra["ticker"],
                    "pedido_pp": float(deseado),
                    "aplicado_pp": float(en_letra),
                    "limite": float(min(margen, limites["max_por_instrumento"])),
                    "grupo": "",
                }
            )
        if en_letra > 0:
            filas.append(
                {
                    "ticker": letra["ticker"],
                    "clase": "pesos",
                    "peso": en_letra,
                    "estrategico": max(0, perfil["asignacion"]["pesos"] - limites["min_liquidez"]),
                    "motivo": f"TEM {pct(letra['tem'], dec=2)}, vence {a_fecha(letra['vence']):%d/%m/%Y}",
                }
            )

    resto = 100 - sum(f["peso"] for f in filas)
    minimo = limites["min_liquidez"]
    if resto < minimo - 1e-9:
        factor = (100 - minimo) / (100 - resto)
        for f in filas:
            f["peso"] *= factor
        anotar(f"Se redujo todo proporcionalmente para dejar {minimo}% líquido.")
        resto = minimo
    filas.append(
        {
            "ticker": LIQUIDEZ,
            "clase": "pesos",
            "peso": resto,
            "estrategico": limites["min_liquidez"],
            "motivo": "Caución o fondo money market: reserva y excedente de los límites",
        }
    )
    return filas, recortes, recortes_detalle


def compras(filas, aporte, precios, lotes=None):
    """`precios`: {ticker: precio en pesos por unidad}. Calcula en Decimal con lotes enteros (ROUND_DOWN)."""
    aporte_dec = Decimal(str(aporte))
    lotes_mapa = lotes or {}
    cien = Decimal("100")
    objetivo = {f["ticker"]: aporte_dec * Decimal(str(f["peso"])) / cien for f in filas}

    precios_dec: dict[str, Decimal] = {}
    lote_de: dict[str, int] = {}
    cantidad: dict[str, int] = {}
    for f in filas:
        t = f["ticker"]
        if t == LIQUIDEZ:
            continue
        raw_px = precios.get(t)
        if raw_px is None or raw_px <= 0:
            continue
        px = Decimal(str(raw_px))
        lote = max(1, int(lotes_mapa.get(t, 1)))
        precios_dec[t] = px
        lote_de[t] = lote
        cantidad[t] = cantidad_lotes(objetivo[t], px, lote=lote)

    invertido = sum((Decimal(q) * precios_dec[t] for t, q in cantidad.items()), Decimal("0"))
    resto = sum((objetivo[t] for t in cantidad), Decimal("0")) - invertido

    while True:
        faltan = {t: objetivo[t] - Decimal(q) * precios_dec[t] for t, q in cantidad.items()}
        posibles = [
            t
            for t, falta in faltan.items()
            if precios_dec[t] * Decimal(lote_de[t]) <= resto
            and falta >= (precios_dec[t] * Decimal(lote_de[t])) / Decimal("2")
        ]
        if not posibles:
            break
        elegido = max(posibles, key=faltan.get)
        cantidad[elegido] += lote_de[elegido]
        resto -= precios_dec[elegido] * Decimal(lote_de[elegido])

    salida = []
    for f in filas:
        t = f["ticker"]
        if t == LIQUIDEZ:
            monto_liq = objetivo[t] + resto
            salida.append({"ticker": t, "cantidad": None, "precio": None, "monto": float(monto_liq), "nota": ""})
            resto = Decimal("0")
        elif t in cantidad:
            monto_item = Decimal(cantidad[t]) * precios_dec[t]
            salida.append(
                {
                    "ticker": t,
                    "cantidad": cantidad[t],
                    "precio": float(precios_dec[t]),
                    "monto": float(monto_item),
                    "nota": "" if cantidad[t] else "No alcanza para 1 unidad: acumúlalo para el mes que viene.",
                }
            )
        else:
            resto += objetivo[t]
            salida.append(
                {
                    "ticker": t,
                    "cantidad": None,
                    "precio": None,
                    "monto": 0.0,
                    "nota": "Sin precio local: revísalo en tu broker.",
                }
            )
    sin_asignar = float(max(Decimal("0"), resto))
    return salida, sin_asignar
