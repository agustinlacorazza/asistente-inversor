"""Esquemas Pydantic de renta fija ampliada y verificaciones (`v4` §4.1)."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from .comunes import Modelo, ProcedenciaAPI


class InstrumentoMercadoAPI(Modelo):
    ticker: str
    tipo: str
    emisor: str
    ley: Literal["ny", "ar"] | None = None
    moneda_emision: str
    moneda_pago: str
    indexacion: str
    vencimiento: str | None = None
    lamina_minima: str | None = None
    estado: Literal["analizado", "sin_cronograma", "sin_precio"]
    fuente_prospecto: str | None = None
    precio: float | None = None
    volumen: float | None = None
    tir: float | None = None
    duracion: float | None = None
    paridad: float | None = None
    valor_tecnico: float | None = None
    tem: float | None = None
    tna: float | None = None
    aviso: str | None = None
    procedencia: ProcedenciaAPI | None = None


class RespuestaInstrumentosAPI(Modelo):
    fecha_liquidacion: str
    items: list[InstrumentoMercadoAPI] = Field(default_factory=list)
    pendientes_cronograma: list[str] = Field(default_factory=list)


class FlujoInstrumentoAPI(Modelo):
    fecha: str
    interes: float
    capital: float
    monto: float
    moneda: str
    procedencia: ProcedenciaAPI


class RespuestaFlujosInstrumentoAPI(Modelo):
    ticker: str
    tipo: str
    emisor: str
    moneda_pago: str
    indexacion: str
    estado: Literal["analizado", "sin_cronograma", "sin_precio"]
    fuente_prospecto: str | None = None
    aviso: str | None = None
    flujos: list[FlujoInstrumentoAPI] = Field(default_factory=list)


class VerificacionCronogramaItemAPI(Modelo):
    id: int
    ticker: str
    fecha: str
    tipo: str
    referencia: str
    campo: str
    esperado: str | None = None
    obtenido: str | None = None
    tolerancia: str | None = None
    resultado: str
    creado: str


class PendienteCronogramaAPI(Modelo):
    ticker: str
    motivo: str


class RespuestaVerificacionesAPI(Modelo):
    verificaciones: list[VerificacionCronogramaItemAPI] = Field(default_factory=list)
    pendientes: list[PendienteCronogramaAPI] = Field(default_factory=list)
    faltan_referencias_broker: bool = True
