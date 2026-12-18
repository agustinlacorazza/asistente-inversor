"""Seguimiento mes a mes de un plan en pesos, contra la inflación del INDEC (o una estimación marcada como tal)."""

from calendar import monthrange
from datetime import date, timedelta

from inversor.dominio.planes.seguimiento import DATOS_AL_DIA
from inversor.nucleo.fechas import a_fecha, sumar_meses, valor_en


def meses_del_plan(desde, fin, hoy):
    """[(mes "AAAA-MM", inicio, fin del tramo, fracción del mes)] de los meses del plan que ya terminaron.

    El primer mes es parcial (desde el día del plan) y el último termina con el plan: la inflación se prorratea."""
    salida, inicio, anio, mes = [], desde, desde.year, desde.month
    while (anio, mes) <= (fin.year, fin.month):
        dias = monthrange(anio, mes)[1]
        termina = min(date(anio, mes, dias), fin)
        if termina > hoy:
            break
        if termina > inicio:
            salida.append((f"{anio:04d}-{mes:02d}", inicio, termina, (termina - inicio).days / dias))
        inicio = termina
        anio, mes = (anio + 1, 1) if mes == 12 else (anio, mes + 1)
    return salida


def inflacion_del_tramo(mes, fraccion, publicada, estimada_mensual):
    """(inflación del tramo, fuente): la del INDEC si ya salió y, si no, la estimada, marcada como tal."""
    if mes in publicada:
        return (1 + publicada[mes] / 100) ** fraccion - 1, "indec"
    return (1 + estimada_mensual) ** fraccion - 1, "estimada"


def filas_del_plan(plan, posiciones, mercado, publicada, estimada_mensual, hoy):
    """Un registro por mes terminado: rendimiento en pesos, inflación y real. Se corta en el primer dato que falte.

    El rendimiento de cada mes sale del acumulado en pesos del plan (que descuenta el costo una sola vez)."""
    ccl = mercado.serie("dolar:ccl")
    if not posiciones or not ccl or not posiciones[0]["ccl"]:
        return []
    desde = a_fecha(plan["fecha"])
    fin = sumar_meses(desde, plan["horizonte"])
    salida, anterior = [], 0.0
    for mes, _, termina, fraccion in meses_del_plan(desde, fin, hoy):
        if ccl[-1][0] < termina - timedelta(days=DATOS_AL_DIA):
            break
        en_dolares, cotizacion = mercado.resultado(plan, posiciones, desde, termina, fin), valor_en(ccl, termina)
        if en_dolares is None or not cotizacion:
            break
        acumulado = (1 + en_dolares) * cotizacion / posiciones[0]["ccl"] - 1
        r_pesos = (1 + acumulado) / (1 + anterior) - 1
        anterior = acumulado
        inflacion, fuente = inflacion_del_tramo(mes, fraccion, publicada, estimada_mensual)
        salida.append(
            {
                "mes": mes,
                "r_pesos": r_pesos,
                "inflacion": inflacion,
                "fuente_inflacion": fuente,
                "real": (1 + r_pesos) / (1 + inflacion) - 1,
            }
        )
    return salida
