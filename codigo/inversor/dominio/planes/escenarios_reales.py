"""Escenarios de los planes en pesos reales: lo que rinde cada clase por encima de la inflación del plazo.

La premisa es ganarle a la inflación en pesos. Elegir el reparto en dólares y recién después medirlo contra la
inflación pone el riesgo al revés: el dólar quieto parece no tener riesgo y los pesos parecen arriesgados. Acá cada
ventana histórica se convierte con `(1 + r en dólares) × (1 + suba del CCL) / (1 + inflación)`; las clases en pesos
usan la tasa que de verdad rigió en la ventana (BADLAR) y no la de hoy. Después se centran en el esperado real.
"""

from inversor.dominio.planes.escenarios_plan import (
    _canasta,
    _ventana,
    costo_del_plazo,
    episodios,
    inicio_comun,
    periodo_declarado,
    pesos_de_estres,
)
from inversor.dominio.proyecciones.expectativas import tasa_libre
from inversor.dominio.reglas.backtest import fines_de_mes
from inversor.dominio.riesgo.escenarios import CLASES, cambio, ventanas
from inversor.dominio.riesgo.escenarios import matriz as construir_matriz_base

VENTANAS_MINIMAS = 12
CLASES_EN_PESOS = ("pesos", "liquidez")


def mensual(serie):
    """{"AAAA-MM": último valor del mes} de una serie [(fecha, valor)]."""
    return {f"{d:%Y-%m}": v for d, v in serie}


def _clave(anio, mes):
    return f"{anio:04d}-{mes:02d}"


def _meses_de(desde, hasta):
    """[(año, mes)] de los meses que pasan entre dos fines de mes."""
    salida, anio, mes = [], desde.year, desde.month
    while (anio, mes) < (hasta.year, hasta.month):
        mes += 1
        if mes == 13:
            anio, mes = anio + 1, 1
        salida.append((anio, mes))
    return salida


def inflacion_de(serie, desde, hasta):
    """Inflación compuesta de los meses de la ventana, o None si falta alguno. `serie`: % mensual por "AAAA-MM"."""
    meses = _meses_de(desde, hasta)
    valores = [serie.get(_clave(a, m)) for a, m in meses]
    if not meses or any(v is None for v in valores):
        return None
    total = 1.0
    for v in valores:
        total *= 1 + v / 100
    return total - 1


def tasa_de(serie, desde, hasta):
    """Lo que rindió en pesos una tasa de plazo corto durante la ventana, o None si falta alguna.

    Cada mes rinde la TNA vigente al empezarlo (la del mes anterior), sin mirar el futuro."""
    meses = _meses_de(desde, hasta)
    claves = [_clave(a, m - 1) if m > 1 else _clave(a - 1, 12) for a, m in meses]
    valores = [serie.get(c) for c in claves]
    if not meses or any(v is None for v in valores):
        return None
    total = 1.0
    for v in valores:
        total *= 1 + v / 100 / 12
    return total - 1


def a_real(retorno, factor):
    """Rendimiento en pesos sobre la inflación: `factor` es `(1 + suba del dólar) / (1 + inflación)`."""
    return (1 + retorno) * factor - 1


def inflacion_esperada(dia, meses):
    return (1 + dia.inflacion_mensual) ** meses - 1


def factor_neutro(dia, meses):
    """Factor del dólar con el tipo de cambio real quieto: el dólar sube la inflación argentina menos la de EE. UU."""
    if dia.inflacion_eeuu is None:
        return 1.0
    return 1 / (1 + dia.inflacion_eeuu) ** (meses / 12)


def esperado_real(dia, clase, instrumento, esperado, meses):
    """Esperado de un instrumento sobre la inflación, en pesos (lo que se optimiza)."""
    if clase in CLASES_EN_PESOS:
        costo = costo_del_plazo(dia, clase, instrumento, meses)
        return (1 + esperado["r_pesos"]) / (1 + inflacion_esperada(dia, meses)) - 1 - costo
    return a_real(esperado["mu"], factor_neutro(dia, meses))


def esperados_de_referencia(dia, meses):
    """Esperado real del S&P 500 y de la letra del Tesoro de EE. UU., para centrar las referencias."""
    f = factor_neutro(dia, meses)
    return {"spy": a_real(dia.esperado_spy(meses), f), "irx": a_real(tasa_libre(dia.irx, meses), f)}


def _factor(ccl, inflacion, desde, hasta):
    """`(1 + suba del dólar) / (1 + inflación)` entre dos fechas; 1 si falta el CCL o la inflación de la época."""
    dolar, infla = cambio(ccl, desde, hasta), inflacion_de(inflacion, desde, hasta)
    return (1 + dolar) / (1 + infla) if dolar is not None and infla is not None else 1.0


def _estres_real(dia, dentro, meses, columnas, inflacion, rf):
    """Episodios de crisis y el incumplimiento, en pesos reales.

    Lo declarado en el perfil (bonos y pesos) está en dólares y vale para todo el episodio: se convierte con lo que
    hizo el dólar y la inflación en ese mismo período, no en los `meses` de la ventana. Si no, una caída de nueve
    meses se deflactaría con la inflación de tres y se exageraría. El resto (acciones, oro, dólares) se mide en la
    ventana del plazo. Sin CCL o sin inflación de la época, con factor 1; si faltan datos, la peor ventana de la
    clase."""
    peores = {c: min(v) for c, v in columnas.items()}
    p = dia.perfil["proyecciones"]
    salida = []
    for e, nombre, desde, hasta in episodios(dia, meses):
        f = _factor(dia.ccl, inflacion, desde, hasta)
        f_declarado = _factor(dia.ccl, inflacion, *periodo_declarado(e))
        fila = {"spy": cambio(dia.spy, desde, hasta)}
        factores = {}
        for clase, lista in dentro.items():
            if clase == "dolares":
                fila[clase] = 0.0
            elif clase == "bonos_usd":
                fila[clase], factores[clase] = e["bonos_pct"] / 100, f_declarado
            elif clase in CLASES_EN_PESOS:
                fila[clase], factores[clase] = e["pesos_pct"] / 100, f_declarado
            else:
                fila[clase] = _canasta(dia, clase, lista, desde, hasta)
        real = {c: peores[c] if v is None else a_real(v, factores.get(c, f)) for c, v in fila.items()}
        real["irx"] = a_real(rf, f)
        salida.append((nombre, real))
    salto = p["salto_cambiario_pct"] / 100
    f = (1 + salto) / (1 + inflacion_esperada(dia, meses))
    caida = {"spy": peores["spy"], "irx": a_real(rf, f)}
    for clase in dentro:
        if clase == "dolares":
            caida[clase] = a_real(0.0, f)
        elif clase == "bonos_usd":
            caida[clase] = a_real(p["recupero_pct"] / 100 - 1, f)
        else:
            caida[clase] = peores[clase]
    salida.append(("Incumplimiento de la deuda y salto del dólar", caida))
    return salida


def matriz_real(dia, dentro, meses, mu, factor=1.0):
    """Escenarios en pesos reales (mismo formato que `escenarios_plan.matriz`), o None si falta la inflación."""
    inflacion = mensual(dia.serie("bcra:inflacion_mensual"))
    badlar = mensual(dia.serie("bcra:badlar"))
    if not inflacion:
        return None
    en_pesos = [c for c in CLASES_EN_PESOS if c in dentro]
    if en_pesos and not badlar:
        return None
    inicio = inicio_comun(dia, dentro)
    fines = [d for d in fines_de_mes(dia.spy) if d >= inicio]
    rf = tasa_libre(dia.irx, meses)
    filas = []
    for desde, hasta in ventanas(fines, meses):
        infla, dolar = inflacion_de(inflacion, desde, hasta), cambio(dia.ccl, desde, hasta)
        tasa = tasa_de(badlar, desde, hasta) if en_pesos else 0.0
        if infla is None or dolar is None or tasa is None:
            continue
        fila = _ventana(dia, dentro, desde, hasta, meses, {c: tasa for c in en_pesos})
        if not fila:
            continue
        f = (1 + dolar) / (1 + infla)
        real = {c: a_real(v, f) for c, v in fila.items()}
        real["irx"] = a_real(rf, f)
        filas.append((f"{desde:%m/%Y} a {hasta:%m/%Y}", real))
    if len(filas) < VENTANAS_MINIMAS:
        return None
    clases = [c for c in CLASES if c in dentro]
    columnas = {c: [f[c] for _, f in filas] for c in clases}
    spy = [f["spy"] for _, f in filas]
    irx = [f["irx"] for _, f in filas]
    estres = _estres_real(dia, dentro, meses, {**columnas, "spy": spy}, inflacion, rf)
    referencias = esperados_de_referencia(dia, meses)
    m = construir_matriz_base(
        columnas,
        [n for n, _ in filas],
        estres,
        dia.cfg["peso_estres_pct"] / 100,
        mu,
        factor,
        extra={
            "spy": (spy, [f["spy"] for _, f in estres], referencias["spy"]),
            "irx": (irx, [f["irx"] for _, f in estres], referencias["irx"]),
        },
        pesos_estres=pesos_de_estres(dia, meses, len(estres) - 1),
    )
    m["historicos"] = len(filas)
    m["independientes"] = len(filas) / meses
    m["desde"] = filas[0][0][:7]
    return m


def con_real(dia, dentro, esperados, meses, factor=1.0):
    """{"m", "mu"} del plazo en pesos reales, o None si falta la inflación histórica."""
    mu = {
        c: sum(i["q"] * esperado_real(dia, c, i, esperados[i["ticker"]], meses) for i in lista)
        for c, lista in dentro.items()
    }
    m = matriz_real(dia, dentro, meses, mu, factor)
    if m is None:
        return None
    m["R"] = [[round(x, 6) for x in fila] for fila in m["R"]]
    return {"m": m, "mu": [round(mu.get(c, 0.0), 8) for c in CLASES]}
