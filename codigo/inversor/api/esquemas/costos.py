"""Esquemas Pydantic de brokers, comisiones y calculadora de costos (`16` §2.10)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any, Literal

from pydantic import Field, field_validator

from .comunes import BrokerId, DecimalTexto, Fraccion, Modelo, Momento, ProcedenciaAPI

ClaseCosto = Literal["acciones_ar", "cedear", "bonos", "letras", "fci", "caucion", "dolar_mep", "custodia"]


class ParteCosto(Modelo):
    valor_ars: DecimalTexto | None = None
    fraccion: Fraccion | None = None
    procedencia: ProcedenciaAPI


class DesgloseCostoAPI(Modelo):
    broker: BrokerId
    plan: str
    clase: ClaseCosto
    lado: Literal["compra", "venta"]
    monto_ars: DecimalTexto
    comision: ParteCosto
    derechos: ParteCosto
    iva: ParteCosto
    total_ars: DecimalTexto | None = None
    total_fraccion: Fraccion | None = None
    minimo_actuo: bool
    incierto: bool
    motivo_sd: str | None = None


class PedidoCosto(Modelo):
    monto_ars: DecimalTexto = Field(gt=Decimal("0"), le=Decimal("1000000000"))
    clase: ClaseCosto
    lado: Literal["compra", "venta"]


class RespuestaCosto(Modelo):
    desgloses: list[DesgloseCostoAPI]
    mas_barato: BrokerId | None = None


class ComisionPropiaPedido(Modelo):
    plan: str = Field(min_length=1, max_length=60)
    campo: Literal[
        "comision_pct",
        "comision_pct_venta",
        "minimo_ars",
        "minimo_ars_venta",
        "incluye_derechos",
        "incluye_iva",
        "suscripcion_pct",
        "rescate_pct",
        "comision_pct_anual",
        "pct_anual",
        "minimo_mensual_ars",
    ]
    valor: DecimalTexto | bool | None = None
    desde: date
    nota: str = Field(default="", max_length=200)

    @field_validator("valor")
    @classmethod
    def _validar_rango_comision(cls, v: Decimal | bool | None, info: Any) -> Decimal | bool | None:
        if v is None or isinstance(v, bool):
            return v
        campo = info.data.get("campo")
        if campo and ("minimo" in campo):
            if v < 0:
                raise ValueError("El mínimo en pesos no puede ser negativo.")
        elif v < 0 or v > Decimal("10"):
            raise ValueError("Las comisiones porcentuales tienen que estar entre 0% y 10%.")
        return v


class ComisionPropiaResp(Modelo):
    id: int
    broker: BrokerId
    plan: str
    clase: ClaseCosto
    campo: str
    valor: DecimalTexto | bool | None = None
    desde: date
    nota: str
    creado: Momento


class BrokerResumenAPI(Modelo):
    id: BrokerId
    nombre: str
    planes: list[str]
    verificado: str | None = None
    url_oficial: str | None = None
    seleccionado: bool
    es_principal: bool
    tiene_ordenes: bool = False


class ListaBrokersAPI(Modelo):
    brokers: list[BrokerResumenAPI]
    principal: BrokerId | None = None
    seleccionados: list[BrokerId] = Field(default_factory=list)


class ComisionesEfectivasAPI(Modelo):
    iva_pct: Fraccion | None = None
    derechos: dict[str, Fraccion | None]
    propias: list[ComisionPropiaResp] = Field(default_factory=list)
    catalogo: dict[str, object]
