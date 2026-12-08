"""Tipos monetarios exactos en Decimal, conversión cambiaria y redondeo de lotes."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_DOWN, ROUND_HALF_EVEN, Decimal
from enum import StrEnum

from inversor.nucleo.errores import ErrorDatos
from inversor.nucleo.procedencia import Procedencia


class Moneda(StrEnum):
    """Monedas operadas por el sistema."""

    ARS = "ARS"
    USD = "USD"


class Cambio(StrEnum):
    """Tipos de cambio relevantes en Argentina."""

    CCL = "ccl"
    MEP = "mep"
    OFICIAL = "oficial"


def _cuantizar(dec: int) -> Decimal:
    if dec <= 0:
        return Decimal("1")
    return Decimal("1." + "0" * dec)


@dataclass(frozen=True, slots=True)
class Monto:
    """Monto exacto con moneda explícita. No mezcla ARS y USD."""

    valor: Decimal
    moneda: Moneda

    def __post_init__(self) -> None:
        if not isinstance(self.valor, Decimal):
            object.__setattr__(self, "valor", Decimal(str(self.valor)))

    def __add__(self, otro: Monto) -> Monto:
        if self.moneda != otro.moneda:
            raise ErrorDatos(f"No se pueden sumar {self.moneda.value} con {otro.moneda.value}.")
        return Monto(self.valor + otro.valor, self.moneda)

    def __sub__(self, otro: Monto) -> Monto:
        if self.moneda != otro.moneda:
            raise ErrorDatos(f"No se pueden restar {self.moneda.value} con {otro.moneda.value}.")
        return Monto(self.valor - otro.valor, self.moneda)

    def mostrar(self, dec: int = 2) -> Decimal:
        """Redondeo contable para presentación (ROUND_HALF_EVEN)."""
        return self.valor.quantize(_cuantizar(dec), rounding=ROUND_HALF_EVEN)

    def redondear_abajo(self, dec: int = 2) -> Monto:
        """Redondeo conservador hacia abajo (ROUND_DOWN)."""
        return Monto(self.valor.quantize(_cuantizar(dec), rounding=ROUND_DOWN), self.moneda)


@dataclass(frozen=True, slots=True)
class TipoDeCambio:
    """Cotización ARS por USD con su procedencia."""

    clase: Cambio
    ars_por_usd: Decimal
    procedencia: Procedencia

    def __post_init__(self) -> None:
        if not isinstance(self.ars_por_usd, Decimal):
            object.__setattr__(self, "ars_por_usd", Decimal(str(self.ars_por_usd)))
        if self.ars_por_usd <= 0:
            raise ErrorDatos("El tipo de cambio debe ser mayor que cero.")

    def a_usd(self, monto: Monto) -> Monto:
        """Convierte un monto en ARS a USD."""
        if monto.moneda != Moneda.ARS:
            raise ErrorDatos(f"Se esperaba ARS para convertir a USD, llegó {monto.moneda.value}.")
        return Monto(monto.valor / self.ars_por_usd, Moneda.USD)

    def a_ars(self, monto: Monto) -> Monto:
        """Convierte un monto en USD a ARS."""
        if monto.moneda != Moneda.USD:
            raise ErrorDatos(f"Se esperaba USD para convertir a ARS, llegó {monto.moneda.value}.")
        return Monto(monto.valor * self.ars_por_usd, Moneda.ARS)


def cantidad_lotes(monto_ars: Decimal, precio: Decimal, lote: int = 1) -> int:
    """Cantidad máxima de unidades enteras múltiplo de `lote` sin exceder `monto_ars`."""
    if monto_ars <= 0 or precio <= 0 or lote <= 0:
        return 0
    costo_lote = precio * Decimal(lote)
    lotes = int((monto_ars / costo_lote).to_integral_value(rounding=ROUND_DOWN))
    return max(0, lotes * lote)
