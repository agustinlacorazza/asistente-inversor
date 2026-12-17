"""Esquemas Pydantic para el checklist manual de órdenes (`v4` §4.4)."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import Field

from .comunes import Modelo

EstadoOrdenTipo = Literal[
    "borrador",
    "confirmada",
    "enviada",
    "aceptada",
    "rechazada",
    "ejecutada",
    "ejecutada_manual",
    "cancelada",
    "vencida",
]


class EventoOrdenAPI(Modelo):
    id: int
    orden_id: int
    estado: EstadoOrdenTipo
    detalle: dict[str, Any] = Field(default_factory=dict)
    momento: str


class OrdenItemAPI(Modelo):
    id: int
    lote_id: int
    ticker: str
    lado: Literal["compra", "venta"]
    cantidad: int
    precio_limite: str
    precio_referencia: str
    tolerancia_pct: str
    monto_estimado: str
    costo_estimado: str | None = None
    creado: str
    estado: EstadoOrdenTipo
    broker: str | None = None
    entorno: Literal["manual", "ppi_prueba", "ppi_real"] | None = None
    corrida_id: int | None = None
    aprobacion_id: int | None = None
    eventos: list[EventoOrdenAPI] = Field(default_factory=list)


class LoteOrdenAPI(Modelo):
    id: int
    corrida_id: int
    aprobacion_id: int
    broker: str
    entorno: Literal["manual", "ppi_prueba", "ppi_real"]
    creado: str
    ordenes: list[OrdenItemAPI] = Field(default_factory=list)


class ResumenTopesOrdenesAPI(Modelo):
    topes_configurados: bool
    max_por_orden_ars: str | None = None
    max_mensual_ars: str | None = None
    tolerancia_max_pct: str | None = None
    usado_mes_ars: str
    restante_mes_ars: str | None = None


class RespuestaListaLotesAPI(Modelo):
    resumen_topes: ResumenTopesOrdenesAPI
    lotes: list[LoteOrdenAPI] = Field(default_factory=list)


class PedidoCrearLoteAPI(Modelo):
    aprobacion_id: int = Field(ge=1)
    broker: str | None = Field(default=None, max_length=40)
    entorno: Literal["manual", "ppi_prueba", "ppi_real"] = "manual"


class PedidoEditarPrecioOrdenAPI(Modelo):
    precio_limite: str = Field(min_length=1, max_length=32)


class PedidoEjecucionManualAPI(Modelo):
    cantidad: int = Field(ge=1)
    precio: str = Field(min_length=1, max_length=32)


class PedidoCancelarOrdenAPI(Modelo):
    motivo: str = Field(default="", max_length=200)
