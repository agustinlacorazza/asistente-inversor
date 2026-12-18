"""Orquestación de lecturas desde repositorio y configuración hacia métricas puras del dominio."""

from inversor.config.carga import config
from inversor.config.carga import perfil as cargar_perfil
from inversor.dominio.informe.textos import seguimiento_desde_datos
from inversor.dominio.mercado.tablero import (
    INDICADORES,
    SERIES_GRAFICOS,
    series_graficos_desde_datos,
    tablero_desde_series,
)
from inversor.dominio.pesos.calculos import fondos_desde_datos, pesos_desde_datos
from inversor.dominio.proyecciones.calibracion import calibrar_rangos
from inversor.dominio.proyecciones.simulacion import (
    retornos_mensuales_desde_series,
    supuestos_actuales_desde_datos,
)
from inversor.dominio.reglas.backtest import SECTORES, correr_desde_datos, pesos_base
from inversor.dominio.renta_fija.flujos import liquidacion
from inversor.dominio.renta_fija.rendimiento import bonos_desde_datos
from inversor.dominio.renta_variable.metricas import (
    acciones_argentinas_desde_datos,
    renta_variable_desde_datos,
)
from inversor.nucleo.fechas import hoy as hoy_actual


def renta_variable(repo):
    universo = config("universo")["renta_variable"]
    cedears, _ = repo.leer_foto("arg_cedears")
    implicitos, _ = repo.leer_foto("ccl_implicito")
    series_px = {ticker: repo.leer_serie(f"px:{ticker}") for ticker in universo}
    return renta_variable_desde_datos(universo, series_px, cedears, implicitos)


def acciones_argentinas(repo):
    universo = config("universo")
    ccl = repo.leer_serie("dolar:ccl")
    panel, _ = repo.leer_foto("arg_stocks")
    series_adr = {t: repo.leer_serie(f"adr:{t}") for t in universo["acciones_ar"] if t in universo["adr_usd"]}
    series_ar = {t: repo.leer_serie(f"ar:{t}") for t in universo["acciones_ar"] if t not in universo["adr_usd"]}
    return acciones_argentinas_desde_datos(universo, series_ar, series_adr, ccl, panel)


def curva_tesoro(repo):
    puntos = []
    for plazo, serie in ((0.25, "px:^IRX"), (5, "px:^FVX"), (10, "px:^TNX")):
        datos = repo.leer_serie(serie)
        if datos:
            puntos.append((plazo, datos[-1][1] / 100))
    return puntos


def bonos(repo, liq=None, hoy=None):
    """(analizados, sin_cronograma)."""
    precios, _ = repo.leer_foto("arg_bonds")
    if not precios:
        return [], []
    datos = config("bonos")
    liq = liq or liquidacion(hoy or hoy_actual(), datos["feriados_fijos"])
    return bonos_desde_datos(precios, datos, liq, curva_tesoro(repo))


def pesos(repo, hoy=None):
    hoy = hoy or hoy_actual()
    foto, _ = repo.leer_foto("letras")
    precios_n, _ = repo.leer_foto("arg_notes")
    precios_b, _ = repo.leer_foto("arg_bonds")
    ccl = repo.leer_serie("dolar:ccl")
    rem = repo.leer_serie("bcra:rem_12m", hasta=hoy)
    banda = repo.leer_serie("bcra:banda_superior")
    caucion, fecha_caucion = repo.leer_foto("caucion")
    plazos, _ = repo.leer_foto("plazo_fijo")
    foto_cer, _ = repo.leer_foto("bonos_cer")
    return pesos_desde_datos(hoy, foto, precios_n, precios_b, ccl, rem, banda, caucion, fecha_caucion, plazos, foto_cer)


def fondos(repo):
    foto, _ = repo.leer_foto("fci")
    return fondos_desde_datos(foto)


def tablero(repo, hoy=None):
    hoy = hoy or hoy_actual()
    series = {
        serie: repo.leer_serie(serie, hasta=hoy)
        for indicadores in INDICADORES.values()
        for _, _, serie, *_ in indicadores
    }
    return tablero_desde_series(series)


def series_graficos(repo, hoy=None):
    hoy = hoy or hoy_actual()
    series = {serie: repo.leer_serie(serie, hasta=hoy) for serie in SERIES_GRAFICOS.values()}
    return series_graficos_desde_datos(series, hoy)


def backtest_correr(repo, perfil=None, corrida_id=None, *, incluir_ampliadas: bool = False):
    perfil = perfil or cargar_perfil()
    base = pesos_base(perfil)
    series = {t: repo.leer_serie(f"px:{t}") for t in set(base) | set(SECTORES) | {"SPY"}}
    series = {t: s for t, s in series.items() if s}
    efectivo = repo.leer_serie("px:^IRX")
    reglas_pub = config("universo").get("publicacion")
    feriados = repo.leer_feriados() if hasattr(repo, "leer_feriados") else frozenset()
    huellas_previas = repo.huellas_reglas_probadas() if hasattr(repo, "huellas_reglas_probadas") else set()
    contexto_amp = None
    if incluir_ampliadas:
        contexto_amp = {
            "ccl": repo.leer_serie("dolar:ccl"),
            "oficial": repo.leer_serie("dolar:oficial"),
            "rem_12m": repo.leer_serie("bcra:rem_12m"),
            "badlar": repo.leer_serie("bcra:badlar"),
        }
    res = correr_desde_datos(
        series,
        efectivo,
        perfil,
        reglas_publicacion=reglas_pub,
        feriados=feriados,
        huellas_previas=huellas_previas,
        incluir_ampliadas=incluir_ampliadas,
        contexto_ampliado=contexto_amp,
    )
    if hasattr(repo, "registrar_prueba_regla") and not incluir_ampliadas:
        for reg in res.get("pruebas_registro", []):
            repo.registrar_prueba_regla({**reg, "corrida_id": corrida_id})
    return res


def calibrar_desde_repo(repo, perfil=None, cfg=None, hoy=None):
    """Ejecuta el procedimiento de calibración fuera de muestra (05 §7.3) sobre los datos del repo."""
    perfil = perfil or cargar_perfil()
    cfg = cfg or config("planes")
    hoy = hoy or hoy_actual()
    historia = retornos_mensuales(repo, perfil)
    total_w = sum(perfil["asignacion"].values()) or 1.0
    serie_perfil = [
        sum(perfil["asignacion"].get(c, 0.0) / total_w * fila.get(c, 0.0) for c in fila if c != "mes")
        for fila in historia
    ]
    resultados = []
    for h in cfg["horizontes"]:
        r = calibrar_rangos(serie_perfil, horizonte=int(h), semilla=7)
        resultados.append({"perfil": "perfil_base", **r})
    return {
        "fecha": hoy.isoformat(),
        "meses_historia": len(serie_perfil),
        "resultados": resultados,
    }


def retornos_mensuales(repo, perfil):
    tickers = {t for vehiculos in perfil["vehiculos"].values() for t in vehiculos}
    series = {t: repo.leer_serie(f"px:{t}") for t in tickers}
    return retornos_mensuales_desde_series(series, perfil)


def supuestos_actuales(repo, perfil, bonos_lista, letras_info, filas, hoy=None):
    hoy = hoy or hoy_actual()
    ccl = repo.leer_serie("dolar:ccl")
    banda_serie = repo.leer_serie("bcra:banda_superior")
    return supuestos_actuales_desde_datos(hoy, ccl, banda_serie, perfil, bonos_lista, letras_info, filas)


def seguimiento_informe(repo, bonos_datos=None, hoy=None):
    hoy = hoy or hoy_actual()
    bonos_datos = bonos_datos or config("bonos")
    recs = repo.recomendaciones_por_mes()
    ccl = repo.leer_serie("dolar:ccl")
    badlar = repo.leer_serie("bcra:badlar")
    paneles = {n: repo.leer_foto(n)[0] or {} for n in ("arg_bonds", "arg_notes")}
    return seguimiento_desde_datos(recs, ccl, badlar, paneles, bonos_datos, hoy, repo.leer_serie, repo.fotos_anteriores)
