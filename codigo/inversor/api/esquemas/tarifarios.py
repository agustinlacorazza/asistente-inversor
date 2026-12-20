"""Esquemas de los tarifarios de brokers bajados de sus páginas (G25, B1 a B5)."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from .comunes import BrokerId, Modelo


class TramoTarifarioAPI(Modelo):
    desde: str | None = None
    hasta: str | None = None
    comision_pct: str
    texto: str = ""


class InstrumentoTarifarioAPI(Modelo):
    tipo: str
    etiqueta: str = ""
    clases_costo: list[str] = Field(default_factory=list)
    comision_pct: str | None = None
    minimo_ars: str | None = None
    incluye_iva: bool | None = None
    incluye_derechos: bool | None = None
    tramos: list[TramoTarifarioAPI] = Field(default_factory=list)
    periodicidad: Literal["mensual", "anual"] | None = None
    nota: str | None = None


class DerechoTarifarioAPI(Modelo):
    clase: str
    pct: str
    mas_iva: bool | None = None
    etiqueta: str = ""


class TarifaUsadaAPI(Modelo):
    fecha_lectura: str
    descargado_en: str
    antiguedad_dias: int | None = None
    vigente_desde: str | None = None
    orientativo: bool = False
    url: str
    hash_fragmento: str | None = None
    procedencia: str
    instrumentos: list[InstrumentoTarifarioAPI] = Field(default_factory=list)
    derechos_mercado: list[DerechoTarifarioAPI] = Field(default_factory=list)


class UltimaLecturaAPI(Modelo):
    fecha_lectura: str
    descargado_en: str
    estado: Literal["ok", "sin_dato", "error"]
    validacion: str
    motivo: str | None = None


class HallazgoTarifaAPI(Modelo):
    codigo: str
    tipo: str
    campo: str
    anterior: str | None = None
    nuevo: str | None = None
    detalle: str
    bloquea: bool = True


class TarifaRetenidaAPI(Modelo):
    id: int
    fecha_lectura: str
    validacion: str
    mensaje: str
    hallazgos: list[HallazgoTarifaAPI] = Field(default_factory=list)
    confirmable: bool


class TarifarioBrokerAPI(Modelo):
    broker: BrokerId
    nombre: str
    legible: bool
    motivo_no_legible: str | None = None
    estado: Literal["usada", "vieja", "vencida", "sin_lectura", "no_legible"]
    motivo: str | None = None
    tarifa: TarifaUsadaAPI | None = None
    ultima_lectura: UltimaLecturaAPI | None = None
    retenida: TarifaRetenidaAPI | None = None
    avisos: list[str] = Field(default_factory=list)


class RespuestaTarifariosAPI(Modelo):
    hoy: str
    brokers: list[TarifarioBrokerAPI]


class PedidoActualizarTarifarios(Modelo):
    brokers: list[BrokerId] | None = None


class ResultadoLecturaTarifaAPI(Modelo):
    broker: BrokerId
    nombre: str
    lectura: Literal["ok", "sin_dato", "error"]
    validacion: str
    mensaje: str | None = None
    se_usa: bool = False


class RespuestaActualizarTarifariosAPI(Modelo):
    resultados: list[ResultadoLecturaTarifaAPI]
    estado: RespuestaTarifariosAPI


class RespuestaConfirmacionTarifaAPI(Modelo):
    broker: BrokerId
    confirmada: bool
    estado: RespuestaTarifariosAPI
