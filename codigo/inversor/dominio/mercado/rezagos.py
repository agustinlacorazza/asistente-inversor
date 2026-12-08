"""Rezagos de publicación: evita mirar al futuro en validaciones y pruebas históricas."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date, timedelta
from typing import Any

from inversor.nucleo.fechas import sumar_meses


def _sumar_habiles(dia: date, cantidad: int, feriados: frozenset[date]) -> date:
    if cantidad <= 0:
        return dia
    actual = dia
    restantes = cantidad
    while restantes > 0:
        actual += timedelta(days=1)
        if actual.weekday() < 5 and actual not in feriados:
            restantes -= 1
    return actual


def _fin_de_mes(dia: date) -> date:
    primero_sig = sumar_meses(date(dia.year, dia.month, 1), 1)
    return primero_sig - timedelta(days=1)


def _buscar_regla(serie: str, reglas: Mapping[str, Any]) -> Mapping[str, Any] | None:
    if serie in reglas:
        regla = reglas[serie]
        return regla if isinstance(regla, Mapping) else {"tipo": regla.tipo, "dias": regla.dias}
    if ":" in serie:
        prefijo = serie.split(":", 1)[0] + ":*"
        if prefijo in reglas:
            regla = reglas[prefijo]
            return regla if isinstance(regla, Mapping) else {"tipo": regla.tipo, "dias": regla.dias}
    return None


def fecha_publicacion(
    serie: str,
    fecha_dato: date,
    reglas: Mapping[str, Any],
    feriados: frozenset[date] = frozenset(),
) -> date:
    """Primera fecha en que el punto `(fecha_dato, valor)` está disponible para decidir."""
    regla = _buscar_regla(serie, reglas)
    if regla is None:
        return _sumar_habiles(fecha_dato, 1, feriados)
    tipo = str(regla.get("tipo", "habiles"))
    dias = int(regla.get("dias", 1))
    if tipo == "fin_de_mes":
        return _fin_de_mes(fecha_dato) + timedelta(days=dias)
    return _sumar_habiles(fecha_dato, dias, feriados)


def disponible_en(
    serie: str,
    puntos: Sequence[tuple[date, float]],
    fecha_decision: date,
    reglas: Mapping[str, Any],
    feriados: frozenset[date] = frozenset(),
) -> list[tuple[date, float]]:
    """Filtra una serie devolviendo solo los datos ya publicados en `fecha_decision`."""
    return [(dia, valor) for dia, valor in puntos if fecha_publicacion(serie, dia, reglas, feriados) <= fecha_decision]
