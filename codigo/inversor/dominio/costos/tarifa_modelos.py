"""Modelos de la tarifa de un broker leída de su página (G25, B1). Puro, sin E/S.

Una `TarifaBroker` es **una lectura**: lo que decía la página en un momento, con su dirección, la fecha y la huella del
fragmento leído. No es todavía lo que usa el motor de costos: antes pasa por la validación (`validar_tarifas`) y por la
elección de la vigente (`tarifario_motor`).
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

EstadoLectura = Literal["ok", "sin_dato", "error"]

# Etiquetas de cada tipo de instrumento tal como se muestran en las frases («IOL cambió la comisión de CEDEAR…»).
ETIQUETA_TIPO: dict[str, str] = {
    "acciones": "acciones",
    "bonos": "bonos",
    "cedear": "CEDEAR",
    "on": "obligaciones negociables",
    "etf": "ETF",
    "letras": "letras",
    "caucion_colocadora": "caución colocadora",
}

# Clase de costo del motor a la que alimenta cada tipo. ON y ETF se guardan y se muestran, pero el motor no tiene una
# clase propia para ellos: no se les asigna ninguna (los CEDEAR y los bonos soberanos ya cubren lo que compra la app).
CLASES_DE_TIPO: dict[str, tuple[str, ...]] = {
    "acciones": ("acciones_ar",),
    "bonos": ("bonos",),
    "cedear": ("cedear",),
    "letras": ("letras",),
    "on": (),
    "etf": (),
    "caucion_colocadora": ("caucion",),
}

CLASES_DERECHOS = ("acciones_ar", "cedear", "bonos", "letras")


class _Modelo(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class TramoVolumen(_Modelo):
    """Un tramo de comisión por volumen mensual. `desde` es `None` si la página no dice desde qué monto rige."""

    desde: Decimal | None = None
    hasta: Decimal | None = None
    comision_pct: Decimal
    texto: str = ""


class TarifaInstrumento(_Modelo):
    """La comisión de un tipo de instrumento. `comision_pct` es la del tramo de menor volumen (la conservadora)."""

    tipo: str
    etiqueta: str = ""
    comision_pct: Decimal | None = None
    minimo_ars: Decimal | None = None
    incluye_iva: bool | None = None
    incluye_derechos: bool | None = None
    tramos: tuple[TramoVolumen, ...] = ()
    periodicidad: Literal["mensual", "anual"] | None = None
    nota: str | None = None

    @property
    def clases_costo(self) -> tuple[str, ...]:
        return CLASES_DE_TIPO.get(self.tipo, ())


class DerechoMercado(_Modelo):
    """Derechos de mercado que el broker publica por separado (hoy solo IOL). `mas_iva` es lo que dice la página."""

    clase: Literal["acciones_ar", "cedear", "bonos", "letras"]
    pct: Decimal
    mas_iva: bool | None = None
    etiqueta: str = ""


class TarifaBroker(_Modelo):
    """Una lectura de la página de tarifas de un broker."""

    broker: str
    plan: str = "estandar"
    estado: EstadoLectura = "ok"
    motivo: str | None = None
    url: str
    descargado_en: str = Field(description="ISO 8601 en hora de Buenos Aires (-03:00).")
    fecha_lectura: date
    hash_fragmento: str | None = None
    vigente_desde: date | None = None
    orientativo: bool = False
    instrumentos: tuple[TarifaInstrumento, ...] = ()
    derechos_mercado: tuple[DerechoMercado, ...] = ()

    def instrumento(self, tipo: str) -> TarifaInstrumento | None:
        return next((i for i in self.instrumentos if i.tipo == tipo), None)


def comision_menor_volumen(
    tramos: Sequence[TramoVolumen], respaldo: Decimal | None = None
) -> tuple[Decimal | None, str | None]:
    """La comisión del tramo de menor volumen y, si no se puede saber, el motivo.

    Con un solo tramo vale ese. Con varios, vale el de menor `desde` (sin importar el orden en que llegaron). Si hay uno
    que arranca en 0 («hasta $ X») es ese aunque los demás no digan desde dónde rigen; si no, y alguno no dice desde
    dónde rige, no se sabe cuál es el menor y no se adivina. Sin tramos vale `respaldo`."""
    if not tramos:
        return respaldo, None
    if len(tramos) == 1:
        return tramos[0].comision_pct, None
    desde_cero = [t for t in tramos if t.desde == 0]
    if len(desde_cero) == 1:  # «hasta $ X»: es el de menor volumen aunque los demás no digan desde dónde rigen
        return desde_cero[0].comision_pct, None
    if any(t.desde is None for t in tramos):
        return None, "tramos sin volumen identificable"
    primero = min(tramos, key=lambda t: t.desde if t.desde is not None else Decimal(0))
    return primero.comision_pct, None
