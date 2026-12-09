"""Esquemas Pydantic de planes, aportes y simulaciones para `/api/v1`."""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Literal

from pydantic import Field

from .comunes import DecimalTexto, Fraccion, Modelo


class PedidoCalculoPlan(Modelo):
    plan: Literal["largo", "moderado", "alto"]
    horizonte: Literal[3, 6, 12]
    monto: DecimalTexto = Field(gt=Decimal("0"), le=Decimal("10000000000"))
    tope: Fraccion | None = Field(default=None, gt=0, le=1)
    manual: dict[str, Fraccion] | None = None
    huella: str | None = None


class PedidoGuardarPlan(PedidoCalculoPlan):
    confirmacion: Literal["CONFIRMAR"] = "CONFIRMAR"


class PedidoAporte(Modelo):
    monto: DecimalTexto = Field(gt=Decimal("0"), lt=Decimal("10000000000"))


class AporteAPI(Modelo):
    mes: str
    monto: DecimalTexto
    propio: bool


class PedidoSimulacion(Modelo):
    pesos: dict[str, Fraccion]
    aporte: DecimalTexto = Field(default=Decimal("0"), ge=Decimal("0"), le=Decimal("1000000000"))
    inicial: DecimalTexto = Field(default=Decimal("0"), ge=Decimal("0"), le=Decimal("1000000000000"))
    anios: int = Field(default=10, ge=1, le=30)
    meta: DecimalTexto | None = Field(default=None, ge=Decimal("0"), le=Decimal("1000000000000"))
    prob_default: Fraccion | None = Field(default=None, ge=0, le=0.5)


class ResultadoPlanesListaAPI(Modelo):
    planes: list[dict[str, Any]]
    acierto: dict[str, Any] | list[Any] | float | int | None = None
    avisos: list[str] = Field(default_factory=list)
