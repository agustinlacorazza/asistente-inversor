"""Clientes de las fuentes externas. Solo lectura, con reintentos y copia local de respaldo."""

import hashlib
import json
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

from . import comun

ARGENTINADATOS = "https://api.argentinadatos.com/v1"
BCRA = "https://api.bcra.gob.ar/estadisticas/v4.0/monetarias"
BYMA = "https://open.bymadata.com.ar/vanoms-be-core/rest/api/bymadata/free/"
DATA912 = "https://data912.com"
CATEGORIAS_FCI = ("mercadoDinero", "rentaFija", "rentaVariable", "rentaMixta")


class ErrorFuente(Exception):
    pass


viejos = []  # respuestas servidas desde la copia local en esta ejecución


def pedir(url, cuerpo=None, intentos=3, usar_copia=True):
    """GET (o POST con `cuerpo`) que devuelve JSON. Si falla, usa la última respuesta guardada."""
    clave = hashlib.sha1((url + str(cuerpo)).encode()).hexdigest()
    copia = comun.DATOS / "cache" / f"{clave}.json"
    cabeceras = {"User-Agent": "Mozilla/5.0 (inversor-local)"}
    if cuerpo is not None:
        cabeceras["Content-Type"] = "application/json"
    datos = None if cuerpo is None else json.dumps(cuerpo).encode()
    error = None
    for intento in range(intentos):
        try:
            pedido = urllib.request.Request(url, data=datos, headers=cabeceras)
            with urllib.request.urlopen(pedido, timeout=30) as r:
                respuesta = json.loads(r.read().decode("utf-8"))
            if usar_copia:
                copia.parent.mkdir(parents=True, exist_ok=True)
                copia.write_text(json.dumps(respuesta), encoding="utf-8")
            return respuesta
        except urllib.error.HTTPError as e:
            error = e
            if e.code < 500 and e.code != 429:
                break  # un 404 no mejora reintentando
        except (OSError, ValueError) as e:
            error = e
        time.sleep(1.5 * (intento + 1))
    if usar_copia and copia.exists():
        viejos.append(url)
        return json.loads(copia.read_text(encoding="utf-8"))
    raise ErrorFuente(f"{url}: {error}")


def ajustar_splits(serie):
    """Corrige saltos de 3x o más que la fuente no ajustó."""
    serie = list(serie)
    for i in range(len(serie) - 1, 0, -1):
        salto = serie[i - 1][1] / serie[i][1]
        factor = salto if salto > 1 else 1 / salto
        if factor >= 3 and abs(factor - round(factor)) / factor < 0.07:
            k = 1 / round(factor) if salto > 1 else round(factor)
            serie[:i] = [(d, p * k) for d, p in serie[:i]]
    return serie


def yahoo(simbolo):
    """Historia diaria completa, ajustada por dividendos y splits."""
    fin = int(time.time()) + 86400
    r = pedir(
        f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(simbolo)}?period1=0&period2={fin}&interval=1d"
    )["chart"]["result"][0]
    ind = r["indicators"]
    cierres = (ind.get("adjclose") or [{}])[0].get("adjclose") or ind["quote"][0]["close"]
    desfase = r["meta"].get("gmtoffset", 0)
    por_dia = {
        datetime.fromtimestamp(t + desfase, timezone.utc).date(): c
        for t, c in zip(r["timestamp"], cierres)
        if c and c > 0
    }
    if not por_dia:
        raise ErrorFuente(f"{simbolo}: sin datos")
    return ajustar_splits(sorted(por_dia.items()))


def bcra(variable, desde):
    salida, desplazamiento = [], 0
    while True:
        r = pedir(f"{BCRA}/{variable}?desde={desde}&limit=3000&offset={desplazamiento}")
        detalle = r["results"][0]["detalle"] if r.get("results") else []
        salida += [(comun.a_fecha(x["fecha"]), float(x["valor"])) for x in detalle]
        desplazamiento += len(detalle)
        if not detalle or desplazamiento >= r["metadata"]["resultset"]["count"]:
            return sorted(salida)


def riesgo_pais():
    filas = pedir(f"{ARGENTINADATOS}/finanzas/indices/riesgo-pais")
    return sorted((comun.a_fecha(f["fecha"]), float(f["valor"])) for f in filas)


def dolar_historico(casa):
    filas = pedir(f"{ARGENTINADATOS}/cotizaciones/dolares/{casa}")
    return sorted((comun.a_fecha(f["fecha"]), float(f["venta"])) for f in filas if f.get("venta"))


def dolares_hoy():
    filas = pedir("https://dolarapi.com/v1/dolares")
    return {f["casa"]: (f["compra"] + f["venta"]) / 2 for f in filas if f.get("compra") and f.get("venta")}


def sin_picos(puntos, salto=0.15):
    """Saca los valores aislados que saltan y vuelven: son errores de carga, no movimientos."""
    salida = puntos[:1]
    for i in range(1, len(puntos) - 1):
        antes, valor, despues = salida[-1][1], puntos[i][1], puntos[i + 1][1]
        pico = abs(valor / antes - 1) > salto and abs(despues / valor - 1) > salto and abs(despues / antes - 1) < salto
        if not pico:
            salida.append(puntos[i])
    return salida + puntos[1:][-1:]


def historia_bono(ticker):
    """Cierres diarios en dólares (especie D) según data912."""
    filas = pedir(f"{DATA912}/historical/bonds/{ticker}D")
    puntos = sorted((comun.a_fecha(f["date"]), float(f["c"])) for f in filas if f.get("c"))
    if not puntos:
        raise ErrorFuente(f"{ticker}: sin historia")
    return sin_picos(puntos)


def en_vivo(panel):
    """Panel de data912: arg_stocks, arg_cedears, arg_bonds, arg_notes, arg_corp."""
    return {
        f["symbol"]: {"c": f["c"], "v": f.get("v") or 0, "var": f.get("pct_change")}
        for f in pedir(f"{DATA912}/live/{panel}")
        if f.get("c")
    }


def ccl_implicito():
    return {f["ticker_ar"]: f["CCL_mark"] for f in pedir(f"{DATA912}/live/ccl") if f.get("CCL_mark")}


def letras():
    return pedir(f"{ARGENTINADATOS}/finanzas/letras")


def plazos_fijos():
    filas = pedir(f"{ARGENTINADATOS}/finanzas/tasas/plazoFijo")
    return [{"entidad": f["entidad"], "tna": f["tnaClientes"]} for f in filas if f.get("tnaClientes")]


def caucion():
    """[(días, TNA %)] de cauciones en pesos con operaciones. Vacío con el mercado cerrado."""
    r = pedir(BYMA + "cauciones", cuerpo={"excludeZeroPxAndQty": False}, usar_copia=False, intentos=2)
    filas = r["data"] if isinstance(r, dict) else r
    salida = []
    for f in filas:
        tasa = f.get("trade") or f.get("closingPrice")
        if f.get("symbol", "").startswith("PESOS") and f.get("daysToMaturity", 0) > 0 and tasa:
            salida.append((f["daysToMaturity"], tasa))
    return sorted(salida)


def fci(fecha="ultimo"):
    """{fondo: {categoria, vcp, patrimonio, fecha}}. La fuente publica el valor cada 1.000 cuotapartes."""
    salida = {}
    ruta = fecha if isinstance(fecha, str) else f"{fecha:%Y/%m/%d}"
    for categoria in CATEGORIAS_FCI:
        try:
            filas = pedir(f"{ARGENTINADATOS}/finanzas/fci/{categoria}/{ruta}", intentos=1)
        except ErrorFuente:
            continue
        for f in filas:
            if f.get("vcp"):
                salida[f["fondo"]] = {
                    "categoria": categoria,
                    "vcp": f["vcp"],
                    "patrimonio": f.get("patrimonio") or 0,
                    "fecha": f.get("fecha"),
                }
    return salida


def fci_cerca_de(dia, nombres, atras=16, adelante=7):
    """Valor de cada fondo en la fecha más cercana a `dia`. La fuente tiene días incompletos."""
    hallados, falta = {}, set(nombres)
    for salto in [*range(0, -atras - 1, -1), *range(1, adelante + 1)]:  # primero hacia atrás
        d = dia + timedelta(days=salto)
        if d.weekday() >= 5:
            continue
        for nombre, datos in fci(d).items():
            if nombre in falta:
                hallados[nombre] = {**datos, "fecha": d.isoformat()}
                falta.discard(nombre)
        if not falta:
            break
    return hallados
