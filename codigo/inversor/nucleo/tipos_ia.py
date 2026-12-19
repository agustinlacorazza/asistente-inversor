"""Enumeraciones y tipos de valor puros compartidos entre núcleo, configuración y aplicación de IA (`15` §3)."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ProveedorId = Literal["gemini", "claude", "openai", "openrouter", "local"]

EstadoProveedorTipo = Literal[
    "listo",
    "sin_clave",
    "clave_rechazada",
    "limitado",
    "saturado",
    "cuota_agotada",
    "sin_conexion",
    "sin_precio",
    "desactivado",
    "no_instalado",
]


class _ModeloValorIA(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Nivel(StrEnum):
    GRATUITO = "free_tier"
    PAGO = "paid_tier"
    LOCAL = "local"


class TipoTarea(StrEnum):
    ANALISTA_ARGENTINA = "analista_argentina"
    ANALISTA_MUNDO = "analista_mundo"
    ANALISTA_ACCIONES = "analista_acciones"
    ANALISTA_RENTA_FIJA = "analista_renta_fija"
    ESTRATEGA = "estratega"
    CONSULTOR = "consultor"
    REVISOR_RIESGO = "revisor_riesgo"
    REDACTOR = "redactor"
    VERIFICADOR = "verificador"
    EXPLICAR_PLANES = "explicar_planes"
    REPARAR_SALIDA = "reparar_salida"
    RESUMEN_CORTO = "resumen_corto"
    PRUEBA = "prueba"
    LECTOR_NOTICIAS = "lector_noticias"
    PENSADOR = "pensador"
    CRITICO_TESIS = "critico_tesis"
    ECONOMISTA_MODULO = "economista_modulo"
    ECONOMISTA_JEFE = "economista_jefe"
    COMITE_ESTUDIO = "comite_estudio"


class SeccionIA(StrEnum):
    PLANES = "planes"
    RESUMEN = "resumen"
    ARGENTINA = "argentina"
    MUNDO = "mundo"
    QUE_VIGILAR = "que_vigilar"
    COSTOS = "costos"
    PROPUESTA = "propuesta"
    VISION = "vision"


class Capacidades(_ModeloValorIA):
    busqueda_web: bool
    salida_estructurada: bool
    transmision: bool
    cache_prompt: bool
    razonamiento: bool
    contexto_max_tokens: int | None = None


class ReinicioDiario(_ModeloValorIA):
    zona: str
    hora: str = Field(pattern=r"^\d{2}:\d{2}$")
