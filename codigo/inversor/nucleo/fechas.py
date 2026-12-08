"""Fechas en horario de Buenos Aires, reloj inyectable y utilidades de series."""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Sequence
from datetime import date, datetime, timedelta, timezone
from typing import Protocol
from zoneinfo import ZoneInfo

ZONA = ZoneInfo("America/Argentina/Buenos_Aires")
BUENOS_AIRES = ZONA


class Reloj(Protocol):
    """Fuente de hora inyectable para pruebas deterministas."""

    def ahora(self) -> datetime:
        """Devuelve la fecha y hora actual con zona horaria."""
        ...


class RelojSistema:
    """Implementación real que lee el reloj del sistema en UTC."""

    def ahora(self) -> datetime:
        return datetime.now(timezone.utc)


_RELOJ_POR_DEFECTO = RelojSistema()


def _asegurar_aware(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=ZONA)
    return dt


def ahora_utc(reloj: Reloj | None = None) -> datetime:
    """Fecha y hora actual en UTC."""
    actual = (reloj or _RELOJ_POR_DEFECTO).ahora()
    return _asegurar_aware(actual).astimezone(timezone.utc)


def ahora_ba(reloj: Reloj | None = None) -> datetime:
    """Fecha y hora actual en America/Argentina/Buenos_Aires."""
    actual = (reloj or _RELOJ_POR_DEFECTO).ahora()
    return _asegurar_aware(actual).astimezone(ZONA)


def hoy_ba(reloj: Reloj | None = None) -> date:
    """Fecha calendario actual en Buenos Aires."""
    return ahora_ba(reloj).date()


def hoy() -> date:
    """Atajo compatible para obtener la fecha de hoy en Buenos Aires."""
    return hoy_ba()


def a_fecha(texto: str) -> date:
    """Convierte una cadena ISO-8601 a date."""
    return date.fromisoformat(texto[:10])


def sumar_meses(dia: date, meses: int) -> date:
    """Suma `meses` calendario conservando un día válido del mes destino."""
    total = dia.year * 12 + dia.month - 1 + meses
    anio, mes = divmod(total, 12)
    ultimo = (date(anio + (mes == 11), (mes + 1) % 12 + 1, 1) - timedelta(days=1)).day
    return date(anio, mes + 1, min(dia.day, ultimo))


def dias_habiles(desde: date, hasta: date, feriados: frozenset[date] = frozenset()) -> int:
    """Cuenta días hábiles en el intervalo semiabierto (desde, hasta]."""
    if hasta <= desde:
        return 0
    cuenta = 0
    cursor = desde + timedelta(days=1)
    while cursor <= hasta:
        if cursor.weekday() < 5 and cursor not in feriados:
            cuenta += 1
        cursor += timedelta(days=1)
    return cuenta


def valor_en(serie: Sequence[tuple[date, float]], dia: date, tolerancia: int = 10) -> float | None:
    """Último valor de [(fecha, valor)] en `dia` o antes; None si supera `tolerancia` días."""
    i = bisect_right(serie, (dia, float("inf")))
    if i == 0 or (dia - serie[i - 1][0]).days > tolerancia:
        return None
    return serie[i - 1][1]


def variacion(serie: Sequence[tuple[date, float]], dias: int, tolerancia: int = 10) -> float | None:
    """Cambio relativo entre el último dato y el de `dias` antes."""
    if not serie:
        return None
    ultima, valor = serie[-1]
    antes = valor_en(serie, ultima - timedelta(days=dias), tolerancia)
    return valor / antes - 1 if antes else None
