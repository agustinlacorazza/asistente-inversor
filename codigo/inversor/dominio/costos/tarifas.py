"""Precedencia de tarifas por campo (B5) y tramos por volumen: funciones puras, sin E/S.

Orden, de mayor a menor: 1) lo que cargó la persona (`propia`), 2) la última tarifa bajada y validada
(`tarifario`, lo entrega G25), 3) `comisiones.json` (`catalogo`, que sigue en `null`). La precedencia es **por campo**:
una comisión propia no pisa el mínimo ni las banderas del tarifario. Un campo sin valor (`None`) no pisa nada.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

ORIGEN_PROPIA = "propia"
ORIGEN_TARIFARIO = "tarifario"
ORIGEN_CATALOGO = "catalogo"
ORIGEN_MIXTA = "mixta"
PRECEDENCIA = (ORIGEN_PROPIA, ORIGEN_TARIFARIO, ORIGEN_CATALOGO)

CAMPO_TRAMOS = "comision_tramos"
AVISO_TRAMOS_SIN_DESDE = "tramos_sin_desde"
AVISO_TRAMOS_NO_DECRECIENTES = "tramos_no_decrecientes"


@dataclass(frozen=True, slots=True)
class CapaTarifa:
    """Filas `{broker, plan, clase, campo, valor, fecha|desde}` de un mismo origen."""

    origen: str
    filas: tuple[Mapping[str, Any], ...]


@dataclass(frozen=True, slots=True)
class OrigenCampo:
    """De dónde salió el valor de un campo: el origen, la fecha ISO de lectura o carga y si vino de un tramo."""

    origen: str
    fecha: str | None = None
    tramo: bool = False


@dataclass(frozen=True, slots=True)
class TramoElegido:
    """Resultado de elegir el tramo de menor volumen."""

    comision_pct: Decimal | None
    aviso: str | None = None


def capas(
    propias: Sequence[Mapping[str, Any]] = (), tarifario: Sequence[Mapping[str, Any]] = ()
) -> tuple[CapaTarifa, ...]:
    """Las capas en orden de precedencia (propias primero). `comisiones.json` es la base, no una capa."""
    return (
        CapaTarifa(ORIGEN_PROPIA, tuple(propias)),
        CapaTarifa(ORIGEN_TARIFARIO, tuple(tarifario)),
    )


def _a_decimal(valor: Any) -> Decimal | None:
    if valor is None or isinstance(valor, bool):
        return None
    try:
        return valor if isinstance(valor, Decimal) else Decimal(str(valor))
    except InvalidOperation:
        return None


def tramo_menor_volumen(tramos: Sequence[Mapping[str, Any]] | None) -> TramoElegido:
    """El tramo con el `desde` más chico, sin importar el orden en que llegaron (conservador para un aporte chico).

    Sin `desde` en alguno de varios tramos no se sabe cuál es el de menor volumen: sin dato, no se adivina. Si el de
    menor volumen es más barato que uno de mayor volumen se usa igual y se avisa."""
    validos = [t for t in (tramos or ()) if isinstance(t, Mapping)]
    if not validos:
        return TramoElegido(None, AVISO_TRAMOS_SIN_DESDE)
    desdes = [_a_decimal(t.get("desde")) for t in validos]
    if len(validos) > 1 and any(d is None for d in desdes):
        return TramoElegido(None, AVISO_TRAMOS_SIN_DESDE)
    ordenados = sorted(zip(desdes, validos, strict=True), key=lambda par: par[0] if par[0] is not None else Decimal(0))
    primero = _a_decimal(ordenados[0][1].get("comision_pct"))
    if primero is None:
        return TramoElegido(None, None)
    aviso = None
    anterior = primero
    for _, tramo in ordenados[1:]:
        pct = _a_decimal(tramo.get("comision_pct"))
        if pct is not None and pct > anterior:
            aviso = AVISO_TRAMOS_NO_DECRECIENTES
        if pct is not None:
            anterior = pct
    return TramoElegido(primero, aviso)


def _fecha_de(fila: Mapping[str, Any]) -> str | None:
    crudo = fila.get("fecha") or fila.get("desde")
    return str(crudo) if crudo else None


def resolver_arancel(
    base: Mapping[str, Any],
    capas_tarifa: Sequence[CapaTarifa],
    broker: str,
    plan: str,
    clase: str,
) -> tuple[dict[str, Any], dict[str, OrigenCampo]]:
    """Combina `base` (comisiones.json) con las capas, por campo. Devuelve el arancel y el origen de cada campo.

    Las capas vienen de mayor a menor precedencia; dentro de una capa la última fila de un campo gana (como hoy con las
    comisiones propias). Un valor `None` no pisa. Un campo `comision_tramos` fija `comision_pct` con el tramo de menor
    volumen; si no se puede, deja `comision_pct` en `None` y el motivo en `tramos_aviso`."""
    arancel: dict[str, Any] = dict(base)
    origen: dict[str, OrigenCampo] = {k: OrigenCampo(ORIGEN_CATALOGO) for k in arancel}
    if isinstance(base.get(CAMPO_TRAMOS), Sequence) and base.get(CAMPO_TRAMOS) and arancel.get("comision_pct") is None:
        elegido = tramo_menor_volumen(base[CAMPO_TRAMOS])
        arancel["comision_pct"], arancel["tramos_aviso"] = elegido.comision_pct, elegido.aviso
        origen["comision_pct"] = OrigenCampo(ORIGEN_CATALOGO, tramo=True)
    for capa in reversed(tuple(capas_tarifa)):
        for fila in capa.filas:
            if fila.get("broker") != broker or fila.get("plan") != plan or fila.get("clase") != clase:
                continue
            campo = str(fila["campo"])
            valor = fila.get("valor")
            if valor is None:
                continue
            fecha = _fecha_de(fila)
            if campo == CAMPO_TRAMOS:
                elegido = tramo_menor_volumen(valor if isinstance(valor, Sequence) else ())
                arancel["comision_pct"] = elegido.comision_pct
                arancel["tramos_aviso"] = elegido.aviso
                origen["comision_pct"] = OrigenCampo(capa.origen, fecha, tramo=True)
                continue
            arancel[campo] = valor
            origen[campo] = OrigenCampo(capa.origen, fecha)
    return arancel, origen


def etiqueta_fecha(iso: str | None) -> str | None:
    """`2026-12-19` -> `19/12/2026`; algo que no es una fecha ISO se devuelve tal cual."""
    if not iso:
        return None
    try:
        d = date.fromisoformat(str(iso)[:10])
    except ValueError:
        return str(iso)
    return f"{d.day:02d}/{d.month:02d}/{d.year}"
