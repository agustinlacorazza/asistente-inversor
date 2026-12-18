"""La canasta de bonos que se habría elegido cada día de la prueba histórica, con lo que se sabía ese día.

Elegirla una sola vez con los precios y la curva de hoy filtraba el futuro a las decisiones del pasado: los bonos
que hoy rinden mejor entraban en todas. Acá cada día se analizan los bonos con su precio de ese día y la curva del
Tesoro de ese día. Lo único que viene de hoy es lo que no se mueve con el precio: el volumen operado.
"""

from inversor.dominio.cartera.asignacion import elegir_bonos
from inversor.dominio.renta_fija.flujos import liquidacion
from inversor.dominio.renta_fija.rendimiento import analizar, tasa_tesoro
from inversor.nucleo.fechas import valor_en

PLAZOS_DE_LA_CURVA = (0.25, 5, 10)


def curva_del_dia(series, t):
    """[(plazo en años, tasa)] del Tesoro de EE. UU. conocida el día `t`."""
    puntos = []
    for plazo, serie in zip(PLAZOS_DE_LA_CURVA, series):
        valor = valor_en(serie, t)
        if valor is not None:
            puntos.append((plazo, valor / 100))
    return puntos


def analizados_del_dia(historia, t):
    """Los bonos con precio ese día, analizados a ese precio y contra esa curva."""
    if t not in historia._bonos_del_dia:
        liq = liquidacion(t, historia.datos_bonos["feriados_fijos"])
        curva = curva_del_dia((historia.irx, historia.fvx, historia.tnx), t)
        salida = []
        for ticker, serie in historia.series_bonos.items():
            precio = valor_en(serie, t)
            if not precio or precio <= 0:
                continue
            try:
                m = analizar(ticker, precio, liq, historia.datos_bonos)
            except (ValueError, StopIteration):
                continue
            tesoro = tasa_tesoro(m["duracion"], curva)
            salida.append(
                {
                    "ticker": ticker,
                    "duracion": m["duracion"],
                    "ley": m["ley"],
                    "volumen": historia.volumen_de.get(ticker),
                    "spread": m["tir"] - tesoro if tesoro is not None else None,
                }
            )
        historia._bonos_del_dia[t] = salida
    return historia._bonos_del_dia[t]


def canasta_en(historia, t, meses):
    """(duración promedio, {ticker: precios históricos}) de la canasta del día `t`, o None si no hubo bonos aptos."""
    reglas = dict(historia.perfil["bonos"], duracion_maxima=historia.cfg["duracion_maxima_bonos"][str(meses)])
    elegidos = elegir_bonos(analizados_del_dia(historia, t), reglas)
    if not elegidos:
        return None
    return (
        sum(b["duracion"] for b in elegidos) / len(elegidos),
        {b["ticker"]: historia.series_bonos[b["ticker"]] for b in elegidos},
    )
