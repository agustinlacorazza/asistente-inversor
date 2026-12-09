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


def _buscar_regla(serie: str, reglas: Mapping[str, Any]) -> tuple[str, int] | None:
    regla = reglas.get(serie)
    if regla is None and ":" in serie:
        regla = reglas.get(serie.split(":", 1)[0] + ":*")
    if regla is None:
        return None
    if isinstance(regla, dict):
        return str(regla.get("tipo", "habiles")), int(regla.get("dias", 1))
    if isinstance(regla, Mapping):
        return str(regla.get("tipo", "habiles")), int(regla.get("dias", 1))
    return str(regla.tipo), int(regla.dias)


def _fecha_pub_con_regla(
    fecha_dato: date,
    tipo: str,
    dias: int,
    feriados: frozenset[date],
) -> date:
    if tipo == "fin_de_mes":
        return _fin_de_mes(fecha_dato) + timedelta(days=dias)
    return _sumar_habiles(fecha_dato, dias, feriados)


def fecha_publicacion(
    serie: str,
    fecha_dato: date,
    reglas: Mapping[str, Any],
    feriados: frozenset[date] = frozenset(),
) -> date:
    """Primera fecha en que el punto `(fecha_dato, valor)` está disponible para decidir."""
    encontrada = _buscar_regla(serie, reglas)
    if encontrada is None:
        return _sumar_habiles(fecha_dato, 1, feriados)
    tipo, dias = encontrada
    return _fecha_pub_con_regla(fecha_dato, tipo, dias, feriados)


def disponible_en(
    serie: str,
    puntos: Sequence[tuple[date, float]],
    fecha_decision: date,
    reglas: Mapping[str, Any],
    feriados: frozenset[date] = frozenset(),
) -> list[tuple[date, float]]:
    """Filtra una serie devolviendo solo los datos ya publicados en `fecha_decision`."""
    if not puntos:
        return []
    encontrada = _buscar_regla(serie, reglas)
    tipo, dias = encontrada if encontrada is not None else ("habiles", 1)
    # Cota segura de días corridos anteriores a fecha_decision que siempre ya fueron publicados:
    # para fin_de_mes pueden pasar hasta (31 + dias), para habiles hasta (dias * 3 + 7 + feriados).
    margen = (32 + dias) if tipo == "fin_de_mes" else (dias * 3 + 10)
    cota_segura = fecha_decision - timedelta(days=margen)
    return [
        (dia, valor)
        for dia, valor in puntos
        if dia <= fecha_decision
        and (dia <= cota_segura or _fecha_pub_con_regla(dia, tipo, dias, feriados) <= fecha_decision)
    ]
