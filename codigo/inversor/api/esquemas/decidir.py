"""Esquemas Pydantic de `/api/v1/decidir` (`v4` §5.1)."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import Field

from .comunes import Modelo, ProveedorId

EstadoPropuestaTipo = Literal[
    "aplicable",
    "acotada",
    "contradice_tesis",
    "sin_respaldo",
    "fuera_de_cartera",
]


class PataPropuestaAPI(Modelo):
    objetivo: str
    tipo_objetivo: Literal["clase", "instrumento", "desconocido"]
    pedido_pp: float
    aplicable_pp: float


class EvidenciaItemAPI(Modelo):
    id: str
    tipo: Literal["eje", "hecho", "marca", "desconocido"]
    titulo: str


class LimitePropuestaAPI(Modelo):
    tipo: Literal["banda_instrumento", "banda_clase", "max_por_instrumento", "max_por_tema", "fuera_de_cartera"]
    valor: float | None = None


class PropuestaTarjetaAPI(Modelo):
    id: int
    origen: Literal["analisis", "consulta"]
    grupo: str
    patas: list[PataPropuestaAPI]
    motivo: str
    evidencia: list[EvidenciaItemAPI]
    estado: EstadoPropuestaTipo
    limite: LimitePropuestaAPI | None = None
    aplicar_por_defecto: bool


class RespuestaPropuestasAPI(Modelo):
    corrida_id: int
    analisis_version: int | None = None
    veredicto_revisor: str | None = None
    propuestas: list[PropuestaTarjetaAPI]


class ContextoDecisionAPI(Modelo):
    huella: str
    corrida_id: int
    fecha: str
    perfil: dict[str, Any]
    tendencias: dict[str, bool] | None = None
    bonos_elegidos: list[dict[str, Any]]
    letra_elegida: dict[str, Any] | None = None
    bonos_disponibles: list[dict[str, Any]]
    letras_disponibles: list[dict[str, Any]]
    precios: dict[str, float]
    lotes: dict[str, int]
    series_vista: dict[str, Any]
    planes: dict[str, Any]
    comisiones: dict[str, Any]
    tenencias_valuadas: dict[str, Any]
    etiquetas_version: int


class PedidoAprobacionDecisionAPI(Modelo):
    corrida_id: int
    huella_contexto: str
    entrada: dict[str, Any]
    resultado_cliente: dict[str, Any]


class RespuestaAprobacionDecisionAPI(Modelo):
    aprobacion_id: int
    corrida_id: int
    huella_contexto: str
    coincide: bool
    momento: str
    resultado: dict[str, Any]
    plan_seguido_id: int | None = None
    plan_seguido_motivo: str = ""


class ChipConsultaAPI(Modelo):
    id: str
    texto: str
    tipo: Literal["propone_ajustes", "solo_explica"]
    plantilla: str


class EstimacionConsultaAPI(Modelo):
    proveedor: str | None = None
    es_local: bool
    costo_estimado_usd: str | None = None
    etiqueta: str
    tope_mensual_usd: str
    gastado_mes_usd: str
    tope_agotado: bool


class ConsultaItemAPI(Modelo):
    id: int
    corrida_id: int
    analisis_version: int | None = None
    chip: str | None = None
    pregunta_saneada: str
    estado: Literal["en_curso", "lista", "fallida", "cancelada"]
    parrafos: list[str] = Field(default_factory=list)
    propuestas_creadas: int = 0
    motivo_error: str | None = None
    proveedor: str | None = None
    costo_usd: str | None = None
    creado: str
    cerrado: str | None = None


class RespuestaConsultasListaAPI(Modelo):
    corrida_id: int
    chips: list[ChipConsultaAPI]
    estimacion: EstimacionConsultaAPI
    consultas: list[ConsultaItemAPI]


class PedidoConsultaAPI(Modelo):
    corrida_id: int | None = Field(default=None, ge=1)
    analisis_version: int | None = Field(default=None, ge=1)
    chip: str | None = Field(default=None, max_length=64)
    pregunta: str = Field(min_length=1, max_length=500)
    proveedor: ProveedorId | None = None
    permitir_respaldo_externo: bool = False


class RespuestaConsultaLanzadaAPI(Modelo):
    consulta_id: int
    trabajo_id: str
    pregunta_saneada: str
