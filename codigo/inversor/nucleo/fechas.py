"""Fechas en horario de Buenos Aires y utilidades de series temporales."""

from bisect import bisect_right
from datetime import date, datetime, timedelta, timezone

BUENOS_AIRES = timezone(timedelta(hours=-3))


def hoy():
    return datetime.now(BUENOS_AIRES).date()


def a_fecha(texto):
    return date.fromisoformat(texto[:10])


def sumar_meses(dia, meses):
    total = dia.year * 12 + dia.month - 1 + meses
    anio, mes = divmod(total, 12)
    ultimo = (date(anio + (mes == 11), (mes + 1) % 12 + 1, 1) - timedelta(days=1)).day
    return date(anio, mes + 1, min(dia.day, ultimo))


def valor_en(serie, dia, tolerancia=10):
    """Último valor de [(fecha, valor)] en `dia` o antes; None si es más viejo que `tolerancia` días."""
    i = bisect_right(serie, (dia, float("inf")))
    if i == 0 or (dia - serie[i - 1][0]).days > tolerancia:
        return None
    return serie[i - 1][1]


def variacion(serie, dias, tolerancia=10):
    """Cambio relativo entre el último dato y el de `dias` antes."""
    if not serie:
        return None
    ultima, valor = serie[-1]
    antes = valor_en(serie, ultima - timedelta(days=dias), tolerancia)
    return valor / antes - 1 if antes else None
