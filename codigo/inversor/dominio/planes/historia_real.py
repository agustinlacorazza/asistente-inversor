"""La prueba histórica en pesos reales: el mismo mundo en el que se eligen y se miden los planes en vivo.

Cada decisión del pasado usa solo lo que se sabía ese día: la inflación publicada hasta el mes anterior, la tasa que
regía y los precios hasta la fecha. Lo realizado se mide después contra la inflación que de verdad hubo.
"""

from inversor.dominio.planes.escenarios_reales import CLASES_EN_PESOS, a_real, inflacion_de, tasa_de
from inversor.dominio.riesgo.escenarios import cambio

MESES_PARA_ESPERAR = 6


def conocida(inflacion, t):
    """La inflación mensual ya publicada el día `t`: la del mes en curso sale recién el mes siguiente."""
    tope = f"{t:%Y-%m}"
    return {k: v for k, v in inflacion.items() if k < tope}


def inflacion_esperada(historia, publicada, meses):
    """Inflación esperada del plazo: el ritmo de los últimos meses publicados, o el de largo plazo del perfil."""
    claves = sorted(publicada)[-MESES_PARA_ESPERAR:]
    if len(claves) >= MESES_PARA_ESPERAR // 2:
        total = 1.0
        for k in claves:
            total *= 1 + publicada[k] / 100
        mensual = total ** (1 / len(claves)) - 1
    else:
        mensual = (1 + historia.perfil["proyecciones"]["inflacion_largo_plazo_pct"] / 100) ** (1 / 12) - 1
    return (1 + mensual) ** meses - 1


def factor_neutro(cfg, meses):
    """Factor del dólar con el tipo de cambio real quieto: sube la inflación argentina menos la de EE. UU. (s/d: 1)."""
    eeuu = (cfg.get("tipo_de_cambio_real") or {}).get("inflacion_eeuu_anual_pct")
    return 1.0 if eeuu is None else 1 / (1 + eeuu / 100) ** (meses / 12)


def con_inflacion(filas, publicada, tasas, con_tasa):
    """Las ventanas con inflación conocida (y tasa, si hay clases en pesos), con ambas agregadas a la fila."""
    salida = []
    for desde, hasta, f in filas:
        infla = inflacion_de(publicada, desde, hasta)
        tasa = tasa_de(tasas, desde, hasta) if con_tasa else None
        if infla is None or (con_tasa and tasa is None):
            continue
        salida.append((desde, hasta, {**f, "infla": infla, "tasa": tasa}))
    return salida


def pasar_a_reales(historia, meses, filas, columnas, mu, r_pesos, rf, esperada):
    """(columnas, esperados, S&P 500, letra del Tesoro) en pesos reales, a partir de los de dólares."""
    neutro = factor_neutro(historia.cfg, meses)
    factores = [(1 + f["dolar"]) / (1 + f["infla"]) for _, _, f in filas]
    reales = {}
    for clase, valores in columnas.items():
        if clase in CLASES_EN_PESOS:
            reales[clase] = [(1 + f["tasa"]) / (1 + f["infla"]) - 1 for _, _, f in filas]
        else:
            reales[clase] = [a_real(v, k) for v, k in zip(valores, factores)]
    esperados = {c: a_real(v, neutro) for c, v in mu.items()}
    for clase in CLASES_EN_PESOS:
        if clase in mu:
            esperados[clase] = (1 + r_pesos) / (1 + esperada) - 1 - historia.costo_esperado(meses)[clase]
    spy = [a_real(f["spy"], k) for (_, _, f), k in zip(filas, factores)]
    return reales, esperados, spy, [a_real(rf, k) for k in factores]


def estres_real(historia, t, meses, columnas, spy, rf, esperada, publicada):
    """Episodios de crisis ya terminados en `t` y el incumplimiento, en pesos reales (como `_estres_real` en vivo)."""
    p = historia.perfil["proyecciones"]
    peores = {c: min(v) for c, v in columnas.items()}
    peor_spy = min(spy)
    salida = []
    for e, desde, hasta in historia.episodios(t, meses):
        dolar, infla = cambio(historia.ccl, desde, hasta), inflacion_de(publicada, desde, hasta)
        f = (1 + dolar) / (1 + infla) if dolar is not None and infla is not None else 1.0
        fila = {"spy": cambio(historia.spy, desde, hasta)}
        for clase in columnas:
            if clase == "dolares":
                fila[clase] = 0.0
            elif clase == "bonos_usd":
                fila[clase] = e["bonos_pct"] / 100
            elif clase in CLASES_EN_PESOS:
                fila[clase] = e["pesos_pct"] / 100
            else:
                fila[clase] = historia.canasta(clase, desde, hasta)
        peor = {**peores, "spy": peor_spy}
        real = {c: peor[c] if v is None else a_real(v, f) for c, v in fila.items()}
        real["irx"] = a_real(rf, f)
        salida.append((e["nombre"], real))
    salto = (1 + p["salto_cambiario_pct"] / 100) / (1 + esperada)
    caida = {"spy": peor_spy, "irx": a_real(rf, salto)}
    for clase in columnas:
        if clase == "dolares":
            caida[clase] = a_real(0.0, salto)
        elif clase == "bonos_usd":
            caida[clase] = a_real(p["recupero_pct"] / 100 - 1, salto)
        else:
            caida[clase] = peores[clase]
    salida.append(("Incumplimiento", caida))
    return salida


def realizado_real(historia, decision, bruto, f, t, fin):
    """Lo que de verdad rindió cada clase entre `t` y `fin`, neto de costos y sobre la inflación que hubo."""
    infla = inflacion_de(historia.inflacion, t, fin)
    if infla is None or f["dolar"] is None:
        return {"spy": None}
    factor = (1 + f["dolar"]) / (1 + infla)
    neto = {c: None if v is None else a_real(v - historia.costo.get(c, 0), factor) for c, v in bruto.items()}
    neto["spy"] = None if f["spy"] is None else a_real(f["spy"] - historia.costo["mercado_amplio"], factor)
    neto["irx"] = a_real(decision["rf"], factor)
    if decision["r_pesos"] is not None:
        for clase in CLASES_EN_PESOS:
            neto[clase] = (1 + decision["r_pesos"]) / (1 + infla) - 1 - historia.costo[clase]
    return neto
