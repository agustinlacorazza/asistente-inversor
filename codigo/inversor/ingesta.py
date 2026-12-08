"""Actualiza la base desde las fuentes y revisa la calidad de los datos.

Un fallo en una fuente no detiene a las demás: queda registrado y se usa el último dato guardado.
"""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from . import comun, db, fuentes


def _intentar(estado, nombre, funcion):
    try:
        resultado = funcion()
        estado.append({"fuente": nombre, "ok": True, "detalle": ""})
        return resultado
    except Exception as e:  # frontera con servicios externos: cualquier formato inesperado
        estado.append({"fuente": nombre, "ok": False, "detalle": f"{type(e).__name__}: {e}"[:200]})
        return None


def actualizar(base, log=print):
    universo = comun.config("universo")
    estado = []
    fuentes.viejos.clear()

    log("Descargando precios históricos…")
    pedidos = {f"px:{s}": s for s in [*universo["renta_variable"], *universo["indicadores"]]}
    pedidos.update({f"ar:{s}": f"{s}.BA" for s in universo["acciones_ar"] if s not in universo["adr_usd"]})
    pedidos.update({f"adr:{s}": adr for s, adr in universo["adr_usd"].items()})
    with ThreadPoolExecutor(max_workers=6) as grupo:
        futuros = {serie: grupo.submit(fuentes.yahoo, simbolo) for serie, simbolo in pedidos.items()}
    for serie, futuro in futuros.items():
        puntos = _intentar(estado, f"Yahoo {serie[3:]}", futuro.result)
        if puntos:
            db.guardar_serie(base, serie, puntos, "Yahoo")

    log("Descargando datos del BCRA, dólar y riesgo país…")
    desde = comun.hoy() - timedelta(days=365 * 13)  # la prueba de los planes necesita años de tasas
    for variable, (clave, *_resto) in universo["bcra"].items():
        puntos = _intentar(estado, f"BCRA {clave}", lambda v=variable: fuentes.bcra(v, desde))
        if puntos:
            db.guardar_serie(base, f"bcra:{clave}", puntos, "BCRA")
    puntos = _intentar(estado, "Riesgo país", fuentes.riesgo_pais)
    if puntos:
        db.guardar_serie(base, "riesgo_pais", puntos, "ArgentinaDatos")
    for casa, clave in (("contadoconliqui", "ccl"), ("bolsa", "mep"), ("oficial", "oficial")):
        puntos = _intentar(estado, f"Dólar {clave}", lambda c=casa: fuentes.dolar_historico(c))
        if puntos:
            db.guardar_serie(base, f"dolar:{clave}", puntos, "ArgentinaDatos")
    vivos = _intentar(estado, "Dólar de hoy", fuentes.dolares_hoy)
    if vivos:
        for casa, clave in (("contadoconliqui", "ccl"), ("bolsa", "mep"), ("oficial", "oficial")):
            if casa in vivos:
                db.guardar_serie(base, f"dolar:{clave}", [(comun.hoy(), vivos[casa])], "DolarApi", reemplazar=False)

    log("Descargando la historia de los bonos…")
    with ThreadPoolExecutor(max_workers=6) as grupo:
        bonos = {t: grupo.submit(fuentes.historia_bono, t) for t in comun.config("bonos")["bonos"]}
    for ticker, futuro in bonos.items():
        puntos = _intentar(estado, f"data912 historia {ticker}", futuro.result)
        if puntos:
            db.guardar_serie(base, f"bono:{ticker}", puntos, "data912")

    log("Descargando cotizaciones locales, letras y fondos…")
    for panel in ("arg_stocks", "arg_cedears", "arg_bonds", "arg_notes", "arg_corp"):
        datos = _intentar(estado, f"data912 {panel}", lambda p=panel: fuentes.en_vivo(p))
        if datos:
            db.guardar_foto(base, panel, datos)
    for nombre, etiqueta, funcion in (
        ("ccl_implicito", "CCL implícito", fuentes.ccl_implicito),
        ("letras", "Letras", fuentes.letras),
        ("plazo_fijo", "Plazos fijos", fuentes.plazos_fijos),
        ("caucion", "Cauciones BYMA", fuentes.caucion),
        ("fci", "Fondos comunes", _fondos),
    ):
        datos = _intentar(estado, etiqueta, funcion)
        if datos:
            db.guardar_foto(base, nombre, datos)
    base.commit()
    if fuentes.viejos:
        estado.append(
            {
                "fuente": "Copia local",
                "ok": False,
                "detalle": f"{len(fuentes.viejos)} respuestas salieron de la copia guardada (fuente caída).",
            }
        )
    return estado


def _fondos():
    """Los fondos más grandes de cada categoría con su valor de hace 1, 3 y 12 meses."""
    actuales = fuentes.fci()
    elegidos = {}
    for categoria in fuentes.CATEGORIAS_FCI:
        propios = [
            (n, f)
            for n, f in actuales.items()
            if f["categoria"] == categoria and f["fecha"] and (comun.hoy() - comun.a_fecha(f["fecha"])).days < 15
        ]
        elegidos.update(sorted(propios, key=lambda x: -x[1]["patrimonio"])[:8])
    pasados = {
        plazo: fuentes.fci_cerca_de(comun.hoy() - timedelta(days=dias), set(elegidos))
        for plazo, dias in (("1m", 30), ("3m", 91), ("12m", 365))
    }
    return [
        {"fondo": n, **f, "antes": {p: [v[n]["vcp"], v[n]["fecha"]] for p, v in pasados.items() if n in v}}
        for n, f in elegidos.items()
    ]


def chequeos(base):
    """Devuelve (criticos, avisos)."""
    criticos, avisos = [], []
    hoy = comun.hoy()

    def ultimo(serie):
        puntos = db.leer_serie(base, serie, hasta=hoy)
        return puntos[-1] if puntos else None

    for serie, nombre, maximo, critico in (
        ("dolar:ccl", "Dólar CCL", 7, True),
        ("px:SPY", "S&P 500", 7, True),
        ("riesgo_pais", "Riesgo país", 10, False),
        ("bcra:reservas", "Reservas", 12, False),
        ("bcra:inflacion_mensual", "Inflación", 75, False),
        ("bcra:rem_12m", "REM", 75, False),
        ("bcra:banda_superior", "Banda cambiaria", 7, False),
    ):
        punto = ultimo(serie)
        if punto is None:
            (criticos if critico else avisos).append(f"Falta la serie: {nombre}.")
        elif (hoy - punto[0]).days > maximo:
            (criticos if critico else avisos).append(f"{nombre}: último dato del {punto[0]:%d/%m/%Y} (viejo).")

    for ticker in comun.config("universo")["renta_variable"]:
        recientes = [p for p in db.leer_serie(base, f"px:{ticker}") if (hoy - p[0]).days <= 30]
        for (_, antes), (dia, valor) in zip(recientes, recientes[1:]):
            if antes and abs(valor / antes - 1) > 0.25:
                avisos.append(
                    f"{ticker}: salto de {comun.pct(valor / antes - 1, signo=True, dec=0)} el {dia:%d/%m}. "
                    "Puede ser real, un split o un error de la fuente: verifícalo."
                )

    bonos, fecha = db.leer_foto(base, "arg_bonds")
    if not bonos:
        criticos.append("No hay precios de bonos.")
    else:
        if (hoy - comun.a_fecha(fecha)).days > 5:
            avisos.append(f"Precios de bonos del {fecha}.")
        mep = ultimo("dolar:mep")
        if mep and "AL30" in bonos and "AL30D" in bonos:
            implicito = bonos["AL30"]["c"] / bonos["AL30D"]["c"]
            if abs(implicito / mep[1] - 1) > 0.05:
                avisos.append(f"AL30/AL30D da un MEP de ${implicito:.0f}, lejos del publicado (${mep[1]:.0f}).")
    return criticos, avisos
