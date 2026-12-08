"""Texto del informe (sin IA), seguimiento de recomendaciones anteriores y archivos de salida."""

import html
import json
from datetime import timedelta

from . import comun, db, renta_fija
from .cartera import CLASES, LIQUIDEZ
from .comun import num, pct, valor_en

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
AVISO = (
    "Información generada automáticamente con fines educativos. No es asesoramiento financiero. "
    "Las proyecciones son escenarios, no promesas. Ninguna orden se ejecuta sola."
)


def mes_de(fecha):
    d = comun.a_fecha(fecha)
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


UMBRALES = {"inflacion": 0.15, "inflacion_anual": 0.5, "rem": 0.5, "riesgo": 30, "t10": 0.15, "vix": 2.0}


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


def clases(filas, perfil):
    salida = []
    for clave, nombre in CLASES.items():
        peso = sum(f["peso"] for f in filas if f["clase"] == clave)
        salida.append(
            {"clase": clave, "nombre": nombre, "peso": peso, "estrategico": perfil["asignacion"].get(clave, 0)}
        )
    return salida


def cambios(filas, anterior):
    """Diferencias contra la recomendación del mes anterior."""
    if not anterior:
        return ["Primera recomendación: no hay un mes anterior para comparar."]
    antes = {f["ticker"]: f["peso"] * 100 for f in anterior}
    ahora = {f["ticker"]: f["peso"] for f in filas}
    salida = []
    for t in sorted(set(antes) | set(ahora)):
        a, b = antes.get(t, 0), ahora.get(t, 0)
        if t not in antes:
            salida.append(f"Entra {t} con {num(b, 1)}%.")
        elif t not in ahora:
            salida.append(f"Sale {t} (tenía {num(a, 1)}%).")
        elif abs(b - a) >= 0.5:
            salida.append(f"{t} pasa de {num(a, 1)}% a {num(b, 1)}%.")
    return salida or ["Sin cambios respecto del mes anterior."]


def explicacion(filas, perfil, backtests, bonos, letras):
    reglas = []
    reglas.append(
        "El reparto base sale de tu perfil; las reglas solo lo mueven si "
        "demostraron en la prueba histórica que aportan."
    )
    activas = [e["nombre"] for e in backtests["estrategias"] if e["estado"] == "aprobada"]
    apagadas = [e["nombre"] for e in backtests["estrategias"] if e["estado"] == "desactivada"]
    if activas:
        reglas.append("Reglas aprobadas este mes: " + ", ".join(activas) + ".")
    if apagadas:
        reglas.append(
            "Reglas probadas y desactivadas por no superar a tu asignación fija: " + ", ".join(apagadas) + "."
        )
    for f in filas:
        if f["clase"] == "bonos_usd":
            b = next(b for b in bonos if b["ticker"] == f["ticker"])
            reglas.append(
                f"{f['ticker']}: rinde {pct(b['tir'])} anual en dólares si cumple todos los pagos, "
                f"{pct(b['spread'])} más que un bono del Tesoro de EE.UU. de plazo similar. "
                "Esa diferencia es el precio del riesgo argentino."
            )
        elif f["clase"] == "pesos" and f["ticker"] != LIQUIDEZ:
            letra = next(x for x in letras if x["ticker"] == f["ticker"])
            reglas.append(
                f"{f['ticker']}: paga {pct(letra['tem'], dec=2)} mensual contra una inflación esperada "
                f"que deja {pct(letra['real'], dec=2)} de margen. Le gana al dólar solo si el CCL queda "
                f"por debajo de ${num(letra['equilibrio'])} al {comun.a_fecha(letra['vence']):%d/%m/%Y}."
            )
    return reglas


def riesgos(filas, proyeccion, estres):
    argentina = sum(f["peso"] for f in filas if f["clase"] in ("bonos_usd", "pesos"))
    en_pesos = sum(f["peso"] for f in filas if f["clase"] == "pesos")
    salida = [
        f"{num(argentina)}% de la cartera depende de Argentina (bonos y pesos).",
        f"{num(en_pesos)}% está en pesos: un salto del dólar reduce su valor en dólares.",
    ]
    if proyeccion and proyeccion.get("peor_anio") is not None:
        salida.append(
            f"En 1 de cada 20 escenarios, el peor período de 12 meses pierde más de "
            f"{pct(abs(min(proyeccion['peor_anio'], 0)))}."
        )
    if estres:
        peor = min(estres, key=lambda e: e["resultado"])
        salida.append(f"Repetir '{peor['nombre']}' costaría cerca de {pct(abs(peor['resultado']))} de la cartera.")
    return salida


def resumen(datos):
    tab = {f["clave"]: f for region in datos["tablero"].values() for f in region}
    salida = []
    partes = _frases(list(tab.values()), "mes", (("ccl", "el CCL"), ("riesgo", "el riesgo país")))
    if "inflacion" in tab:
        partes.insert(0, f"la inflación de {mes_de(tab['inflacion']['fecha'])} fue {valor_texto(tab['inflacion'])}")
    if partes:
        salida.append("Argentina: " + "; ".join(partes) + ".")
    partes = _frases(
        list(tab.values()),
        "mes",
        (("sp500", "el S&P 500"), ("nasdaq", "el Nasdaq"), ("wti", "el petróleo"), ("oro", "el oro")),
    )
    if partes:
        salida.append("Mundo, último mes: " + "; ".join(partes) + ".")
    rec = datos["recomendacion"]
    if rec["filas"]:
        mayores = [c for c in rec["clases"] if c["peso"] > 0]
        salida.append(
            "Este mes: "
            + ", ".join(f"{num(c['peso'])}% {c['nombre'][0].lower() + c['nombre'][1:]}" for c in mayores)
            + "."
        )
    else:
        salida.append("Este mes no hay recomendación: faltan datos críticos.")
    return salida


def seguimiento(base, bonos_datos=None):
    """Cómo le fue en dólares a cada recomendación mensual anterior, desde su fecha hasta hoy."""
    bonos_datos = bonos_datos or comun.config("bonos")
    ccl = db.leer_serie(base, "dolar:ccl")
    badlar = db.leer_serie(base, "bcra:badlar")
    paneles = {n: db.leer_foto(base, n)[0] or {} for n in ("arg_bonds", "arg_notes")}
    hoy = comun.hoy()
    salida = []
    for mes, filas in db.recomendaciones_por_mes(base).items():
        detalle = []
        fecha = comun.a_fecha(filas[0]["fecha"]) if filas else hoy
        for f in filas:
            r = None
            if f["ticker"] == LIQUIDEZ and badlar and ccl and f["ccl"]:
                crecimiento = (1 + badlar[-1][1] / 100 / 365) ** (hoy - fecha).days
                r = crecimiento * f["ccl"] / ccl[-1][1] - 1
            elif f["clase"] == "bonos_usd" and f["precio"]:
                actual = paneles["arg_bonds"].get(f"{f['ticker']}D")
                if actual:
                    cobrado = sum(
                        x["interes"] + x["capital"]
                        for x in renta_fija.flujos(f["ticker"], bonos_datos)
                        if fecha < x["fecha"] <= hoy
                    )
                    r = (actual["c"] + cobrado) / f["precio"] - 1
            elif f["moneda"] == "ARS" and f["precio"] and ccl and f["ccl"]:
                actual = _ultimo_precio(base, f["ticker"], paneles)
                if actual:
                    r = (actual / ccl[-1][1]) / (f["precio"] / f["ccl"]) - 1
            elif f["precio"]:
                serie = db.leer_serie(base, f"px:{f['ticker']}")
                antes = valor_en(serie, fecha)  # precio ajustado de hoy para la fecha de entonces
                if antes:
                    r = serie[-1][1] / antes - 1
            detalle.append({"ticker": f["ticker"], "peso": f["peso"], "rendimiento": r})
        conocidos = [d for d in detalle if d["rendimiento"] is not None]
        cubierto = sum(d["peso"] for d in conocidos)
        spy = db.leer_serie(base, "px:SPY")
        spy_antes = valor_en(spy, fecha)
        salida.append(
            {
                "mes": mes,
                "fecha": fecha.isoformat(),
                "dias": (hoy - fecha).days,
                "rendimiento": sum(d["peso"] * d["rendimiento"] for d in conocidos) / cubierto if cubierto else None,
                "referencia": spy[-1][1] / spy_antes - 1 if spy_antes else None,
                "cobertura": cubierto,
                "detalle": detalle,
            }
        )
    return salida


def _ultimo_precio(base, ticker, paneles):
    for panel in ("arg_notes", "arg_bonds"):
        if ticker in paneles[panel]:
            return paneles[panel][ticker]["c"]
    precio = None  # letra ya vencida: último precio visto
    for panel in ("arg_notes", "arg_bonds"):
        for foto in db.fotos_anteriores(base, panel, comun.hoy().isoformat()):
            if ticker in foto:
                precio = foto[ticker]["c"]
    return precio


def flujos_futuros(bonos, dias=None):
    hoy = comun.hoy()
    datos = comun.config("bonos")
    limite = hoy + timedelta(days=dias) if dias else None
    return {
        b["ticker"]: [
            {"fecha": f["fecha"].isoformat(), "interes": f["interes"], "capital": f["capital"]}
            for f in renta_fija.flujos(b["ticker"], datos)
            if f["fecha"] > hoy and (limite is None or f["fecha"] <= limite)
        ]
        for b in bonos
    }


def markdown(e):
    rec = e["recomendacion"]
    lineas = [
        f"# Informe de inversión — {mes_de(e['fecha'])}",
        "",
        f"Generado el {comun.a_fecha(e['fecha']):%d/%m/%Y}.",
        "",
        f"> {AVISO}",
        "",
    ]
    if e["avisos"] or e["criticos"]:
        lineas += ["## Avisos de datos", *[f"- {a}" for a in e["criticos"] + e["avisos"]], ""]
    lineas += ["## En resumen", *[f"- {x}" for x in e["resumen"]], ""]
    if rec["filas"]:
        lineas += ["## Cartera sugerida", "", "| Instrumento | Clase | Peso | Motivo |", "|---|---|---:|---|"]
        lineas += [
            f"| {f['ticker']} | {CLASES[f['clase']]} | {num(f['peso'], 1)}% | {f['motivo']} |" for f in rec["filas"]
        ]
        lineas += [
            "",
            f"## Compras con un aporte de ${num(rec['aporte'])}",
            "",
            "| Instrumento | Cantidad | Precio | Monto |",
            "|---|---:|---:|---:|",
        ]
        lineas += [
            f"| {c['ticker']} | {num(c['cantidad']) if c['cantidad'] is not None else '—'} | "
            f"{'$' + num(c['precio'], 2) if c['precio'] else '—'} | ${num(c['monto'])} |"
            for c in rec["compras"]
        ]
        lineas += [
            "",
            *[f"- {c['ticker']}: {c['nota']}" for c in rec["compras"] if c.get("nota")],
            "",
            "## Por qué",
            *[f"- {x}" for x in rec["explicacion"]],
            "",
            "## Riesgos",
            *[f"- {x}" for x in rec["riesgos"]],
            "",
            "## Cambios contra el mes anterior",
            *[f"- {x}" for x in rec["cambios"]],
            "",
        ]
        if rec["recortes"]:
            lineas += ["## Límites que actuaron", *[f"- {x}" for x in rec["recortes"]], ""]
    lineas += _seccion_planes(e.get("planes"))
    for region, titulo in (("argentina", "Argentina"), ("mundo", "Mundo")):
        s = e["situacion"][region]
        lineas += [f"## {titulo}", ""]
        for clave, nombre in (("ultimo_mes", "Último mes"), ("ultimo_anio", "Último año")):
            lineas += [f"### {nombre}", *[f"- **{p['titulo']}.** {p['texto']}" for p in s[clave]], ""]
    ia = e.get("ia")
    if ia and ia.get("texto"):
        lineas += ["## Análisis con IA", ""]
        if ia.get("proveedor"):
            lineas += [f"Hecho con {ia['proveedor']} ({ia['modelo']}).", ""]
        lineas += [
            f"{ia['texto'].get(k, '')}\n" for k in ("argentina_mes", "argentina_anio", "mundo_mes", "mundo_anio")
        ]
        titulos = ia.get("titulos") or {}
        lineas += [
            "### Fuentes consultadas",
            *[f"- {titulos[u]}: {u}" if u in titulos else f"- {u}" for u in ia["fuentes"]],
            "",
        ]
    return "\n".join(lineas)


VALIDACION = {
    "aprobado": "aprobada",
    "evidencia_debil": "evidencia débil",
    "inclinaciones_apagadas": "sin ventaja demostrada",
    "sin_validar": "todavía sin hacer",
}


def _seccion_planes(planes):
    if not planes:
        return []
    lineas = [
        "## Planes a 3 y 6 meses",
        "",
        f"> {planes['aviso']}",
        "",
        f"Prueba histórica: {VALIDACION[planes['validacion']['estado']]}.",
        "",
        "| Plan | Plazo | Esperado | Rango 10 a 90 | Peor 5% | Reparto |",
        "|---|---|---:|---|---:|---|",
    ]
    for p in planes["planes"]:
        if p["esperado"] is None:
            lineas.append(f"| {p['perfil'].title()} | {p['horizonte']} meses | s/d | s/d | s/d | {p['motivo']} |")
            continue
        reparto = ", ".join(f"{x['ticker']} {num(x['peso'])}%" for x in p["posiciones"])
        lineas.append(
            f"| {p['perfil'].title()} | {p['horizonte']} meses | {pct(p['esperado'], signo=True)} | "
            f"{pct(p['p10'], signo=True)} a {pct(p['p90'], signo=True)} | -{pct(max(p['cvar'], 0))} | "
            f"{reparto} |"
        )
    lineas += [
        "",
        'Resultados en dólares al final del plazo. "Peor 5%" es la pérdida promedio en el 5% de los '
        "escenarios más malos.",
        "",
        *[f"- {a}" for a in planes["avisos"]],
        "",
    ]
    if planes.get("revisar"):
        lineas += ["### Planes tuyos para revisar", "", *[f"- {a}" for a in planes["revisar"]], ""]
    if planes.get("explicacion"):
        lineas += ["### Explicación de la IA", "", *[f"{p}\n" for p in planes["explicacion"]]]
    return lineas


def a_html(texto_md, titulo):
    """Conversión mínima del Markdown propio a una página imprimible."""
    cuerpo, en_lista, en_tabla = [], False, False
    for linea in texto_md.split("\n"):
        seguro = html.escape(linea)
        partes = seguro.split("**")
        seguro = "".join(p if i % 2 == 0 else f"<strong>{p}</strong>" for i, p in enumerate(partes))
        if en_lista and not linea.startswith("- "):
            cuerpo.append("</ul>")
            en_lista = False
        if en_tabla and not linea.startswith("|"):
            cuerpo.append("</table>")
            en_tabla = False
        if linea.startswith("#"):
            n = len(linea) - len(linea.lstrip("#"))
            cuerpo.append(f"<h{n}>{seguro[n + 1 :]}</h{n}>")
        elif linea.startswith("- "):
            if not en_lista:
                cuerpo.append("<ul>")
                en_lista = True
            cuerpo.append(f"<li>{seguro[2:]}</li>")
        elif linea.startswith("|"):
            if set(linea) <= set("|-: "):
                continue
            etiqueta = "td" if en_tabla else "th"
            if not en_tabla:
                cuerpo.append("<table>")
                en_tabla = True
            celdas = seguro.strip("|").split("|")
            cuerpo.append("<tr>" + "".join(f"<{etiqueta}>{c.strip()}</{etiqueta}>" for c in celdas) + "</tr>")
        elif linea.startswith("> "):
            cuerpo.append(f"<blockquote>{html.escape(linea[2:])}</blockquote>")
        elif linea:
            cuerpo.append(f"<p>{seguro}</p>")
    if en_lista:
        cuerpo.append("</ul>")
    if en_tabla:
        cuerpo.append("</table>")
    estilo = (
        "body{font:15px/1.6 system-ui,sans-serif;max-width:820px;margin:32px auto;padding:0 16px;"
        "color:#1a1a19}table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #ddd;"
        "padding:6px 8px;text-align:left}blockquote{color:#666;border-left:3px solid #ccc;margin:0;"
        "padding-left:12px}h2{margin-top:32px}"
    )
    return (
        f"<!doctype html><html lang='es'><meta charset='utf-8'><title>{html.escape(titulo)}</title>"
        f"<style>{estilo}</style><body>{''.join(cuerpo)}</body></html>"
    )


def guardar_archivos(estado, carpeta=None):
    carpeta = carpeta or comun.INFORMES
    carpeta.mkdir(parents=True, exist_ok=True)
    nombre = f"informe_{estado['fecha']}_{estado.get('corrida', 0)}"
    texto = markdown(estado)
    (carpeta / f"{nombre}.md").write_text(texto, encoding="utf-8")
    (carpeta / f"{nombre}.html").write_text(a_html(texto, f"Informe {mes_de(estado['fecha'])}"), encoding="utf-8")
    (carpeta / f"{nombre}.json").write_text(json.dumps(estado, ensure_ascii=False), encoding="utf-8")
    return nombre
