"""Modelos de dominio puro para desglose de costos y comisiones."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from inversor.nucleo.procedencia import Procedencia

ClaseCosto = Literal["acciones_ar", "cedear", "bonos", "letras", "fci", "caucion", "dolar_mep", "custodia"]


@dataclass(frozen=True, slots=True)
class ParteCosto:
    """Componente individual de un costo operativo (comisión, derechos o IVA)."""

    valor_ars: Decimal | None
    fraccion: Decimal | None
    procedencia: Procedencia


@dataclass(frozen=True, slots=True)
class DesgloseCosto:
    """Desglose completo de una operación con trazabilidad e incertidumbre."""

    broker: str
    plan: str
    clase: str
    lado: str
    monto_ars: Decimal
    comision: ParteCosto
    derechos: ParteCosto
    iva: ParteCosto
    total_ars: Decimal | None
    total_fraccion: Decimal | None
    minimo_actuo: bool
    incierto: bool
    motivo_sd: str | None = None
    avisos: tuple[str, ...] = ()
