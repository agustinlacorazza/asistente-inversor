"""Actualización de series y fotos desde las fuentes externas."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from inversor.adaptadores.fuentes.argentinadatos import (
    CATEGORIAS_FCI,
    dolar_historico,
    fci,
    fci_cerca_de,
    letras,
    plazos_fijos,
    riesgo_pais,
)
from inversor.adaptadores.fuentes.bcra import bcra
from inversor.adaptadores.fuentes.byma import caucion
from inversor.adaptadores.fuentes.data912 import ccl_implicito, en_vivo, historia_bono
from inversor.adaptadores.fuentes.dolarapi import dolares_hoy
from inversor.adaptadores.fuentes.yahoo import yahoo
from inversor.nucleo.fechas import a_fecha


def _intentar(estado, nombre, funcion):
    try:
        resultado = funcion()
        estado.append({"fuente": nombre, "ok": True, "detalle": ""})
        return resultado
    except Exception as e:
        estado.append({"fuente": nombre, "ok": False, "detalle": f"{type(e).__name__}: {e}"[:200]})
        return None


def _fondos(hoy, viejos):
    """Los fondos más grandes de cada categoría con su valor de hace 1, 3 y 12 meses."""
    actuales = fci(viejos=viejos)
    elegidos = {}
    for categoria in CATEGORIAS_FCI:
        propios = [
            (n, f)
            for n, f in actuales.items()
            if f["categoria"] == categoria and f["fecha"] and (hoy - a_fecha(f["fecha"])).days < 15
        ]
        elegidos.update(sorted(propios, key=lambda x: -x[1]["patrimonio"])[:8])
    pasados = {
        plazo: fci_cerca_de(hoy - timedelta(days=dias), set(elegidos), viejos=viejos)
        for plazo, dias in (("1m", 30), ("3m", 91), ("12m", 365))
    }
    return [
        {"fondo": n, **f, "antes": {p: [v[n]["vcp"], v[n]["fecha"]] for p, v in pasados.items() if n in v}}
        for n, f in elegidos.items()
    ]


def actualizar(repo, universo, bonos_datos, hoy, log=print):
    estado, viejos = [], []

    log("Descargando precios históricos…")
    pedidos = {f"px:{s}": s for s in [*universo["renta_variable"], *universo["indicadores"]]}
    pedidos.update({f"ar:{s}": f"{s}.BA" for s in universo["acciones_ar"] if s not in universo["adr_usd"]})
    pedidos.update({f"adr:{s}": adr for s, adr in universo["adr_usd"].items()})
    with ThreadPoolExecutor(max_workers=6) as grupo:
        futuros = {serie: grupo.submit(yahoo, simbolo, viejos) for serie, simbolo in pedidos.items()}
    for serie, futuro in futuros.items():
        puntos = _intentar(estado, f"Yahoo {serie[3:]}", futuro.result)
        if puntos:
            repo.guardar_serie(serie, puntos, "Yahoo")

    log("Descargando datos del BCRA, dólar y riesgo país…")
    desde = hoy - timedelta(days=365 * 13)
    for variable, (clave, *_resto) in universo["bcra"].items():
        puntos = _intentar(estado, f"BCRA {clave}", lambda v=variable: bcra(v, desde, viejos=viejos))
        if puntos:
            repo.guardar_serie(f"bcra:{clave}", puntos, "BCRA")
    puntos = _intentar(estado, "Riesgo país", lambda: riesgo_pais(viejos=viejos))
    if puntos:
        repo.guardar_serie("riesgo_pais", puntos, "ArgentinaDatos")
    for casa, clave in (("contadoconliqui", "ccl"), ("bolsa", "mep"), ("oficial", "oficial")):
        puntos = _intentar(estado, f"Dólar {clave}", lambda c=casa: dolar_historico(c, viejos=viejos))
        if puntos:
            repo.guardar_serie(f"dolar:{clave}", puntos, "ArgentinaDatos")
    vivos = _intentar(estado, "Dólar de hoy", lambda: dolares_hoy(viejos=viejos))
    if vivos:
        for casa, clave in (("contadoconliqui", "ccl"), ("bolsa", "mep"), ("oficial", "oficial")):
            if casa in vivos:
                repo.guardar_serie(f"dolar:{clave}", [(hoy, vivos[casa])], "DolarApi", reemplazar=False)

    log("Descargando la historia de los bonos…")
    with ThreadPoolExecutor(max_workers=6) as grupo:
        bonos = {t: grupo.submit(historia_bono, t, viejos) for t in bonos_datos["bonos"]}
    for ticker, futuro in bonos.items():
        puntos = _intentar(estado, f"data912 historia {ticker}", futuro.result)
        if puntos:
            repo.guardar_serie(f"bono:{ticker}", puntos, "data912")

    log("Descargando cotizaciones locales, letras y fondos…")
    for panel in ("arg_stocks", "arg_cedears", "arg_bonds", "arg_notes", "arg_corp"):
        datos = _intentar(estado, f"data912 {panel}", lambda p=panel: en_vivo(p, viejos=viejos))
        if datos:
            repo.guardar_foto(panel, datos)
    for nombre, etiqueta, funcion in (
        ("ccl_implicito", "CCL implícito", lambda: ccl_implicito(viejos=viejos)),
        ("letras", "Letras", lambda: letras(viejos=viejos)),
        ("plazo_fijo", "Plazos fijos", lambda: plazos_fijos(viejos=viejos)),
        ("caucion", "Cauciones BYMA", lambda: caucion(viejos=viejos)),
        ("fci", "Fondos comunes", lambda: _fondos(hoy, viejos)),
    ):
        datos = _intentar(estado, etiqueta, funcion)
        if datos:
            repo.guardar_foto(nombre, datos)
    repo.commit()
    if viejos:
        estado.append(
            {
                "fuente": "Copia local",
                "ok": False,
                "detalle": f"{len(viejos)} respuestas salieron de la copia guardada (fuente caída).",
            }
        )
    return estado
