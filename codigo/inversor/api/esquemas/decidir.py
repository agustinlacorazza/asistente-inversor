"""Esquemas Pydantic de `/api/v1/decidir` (`v4` §5.1)."""

from __future__ import annotations

from typing import Literal

from .comunes import Modelo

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
