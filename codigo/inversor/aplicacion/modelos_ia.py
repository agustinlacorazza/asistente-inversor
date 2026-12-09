"""Contratos tipados de IA para aplicación y pasarela (`15` §3 y `16` §2.3, §2.5, §2.6)."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from inversor.nucleo.errores import ErrorIA

__all__ = [
    "Capacidades",
    "ErrorIA",
    "ErrorLLM",
    "EstadoAnalisis",
    "EstadoProveedor",
    "EstadoProveedorTipo",
    "Estimacion",
    "Fragmento",
    "IntentoFallido",
    "LimitesInformados",
    "Mensaje",
    "ModeloDisponible",
    "Nivel",
    "PedidoLLM",
    "ProveedorId",
    "ReinicioDiario",
    "RespuestaLLM",
    "ResultadoPrueba",
    "SeccionIA",
    "TipoError",
    "TipoTarea",
    "Uso",
]

ProveedorId = Literal["gemini", "claude", "openai", "openrouter", "local"]


class _ModeloContrato(BaseModel):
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
    REVISOR_RIESGO = "revisor_riesgo"
    REDACTOR = "redactor"
    VERIFICADOR = "verificador"
    EXPLICAR_PLANES = "explicar_planes"
    REPARAR_SALIDA = "reparar_salida"
    RESUMEN_CORTO = "resumen_corto"
    PRUEBA = "prueba"


class SeccionIA(StrEnum):
    PLANES = "planes"
    RESUMEN = "resumen"
    ARGENTINA = "argentina"
    MUNDO = "mundo"
    QUE_VIGILAR = "que_vigilar"
    COSTOS = "costos"
    PROPUESTA = "propuesta"


class EstadoAnalisis(StrEnum):
    EN_CURSO = "en_curso"
    COMPLETO = "completo"
    PARCIAL = "parcial"
    FALLIDO = "fallido"
    CANCELADO = "cancelado"
    REUTILIZADO = "reutilizado"


class Capacidades(_ModeloContrato):
    busqueda_web: bool
    salida_estructurada: bool
    transmision: bool
    cache_prompt: bool
    razonamiento: bool
    contexto_max_tokens: int | None = None


class Mensaje(_ModeloContrato):
    rol: Literal["sistema", "usuario", "asistente"]
    texto: str


class PedidoLLM(_ModeloContrato):
    tarea: TipoTarea
    mensajes: list[Mensaje]
    prefijo_comun: int = 0
    esquema: dict[str, Any] | None = None
    herramienta: str | None = None
    esfuerzo: Literal["bajo", "medio", "alto"] = "medio"
    buscar: bool = False
    dominios: list[str] = Field(default_factory=list)
    max_busquedas: int = 0
    max_tokens_salida: int = 16000
    plazo_s: float = 120.0
    sin_cache: bool = False
    etiqueta: SeccionIA | None = None


class Uso(_ModeloContrato):
    entrada: int = 0
    salida: int = 0
    entrada_cacheada: int = 0
    busquedas: int = 0


class RespuestaLLM(_ModeloContrato):
    datos: dict[str, Any] | None
    texto: str | None
    uso: Uso
    fuentes: dict[str, str]
    proveedor: str
    modelo: str
    nivel: Nivel
    latencia_ms: int
    primer_token_ms: int | None = None
    intentos: int = 1
    respaldo_de: str | None = None
    desde_cache: bool = False
    costo_usd: Decimal = Decimal("0")


class Fragmento(_ModeloContrato):
    tipo: Literal["texto", "avance"]
    texto: str | None = None
    tokens_salida: int = 0
    transcurrido_ms: int = 0


class TipoError(StrEnum):
    LIMITE_RITMO = "limite_ritmo"
    CUOTA_AGOTADA = "cuota_agotada"
    SOBRECARGA = "sobrecarga"
    TRANSITORIO = "transitorio"
    CLAVE = "clave"
    PEDIDO = "pedido"
    RECHAZO = "rechazo"
    SALIDA_INVALIDA = "salida_invalida"


class ErrorLLM(_ModeloContrato):
    tipo: TipoError
    http_estado: int | None = None
    reintentar_en_s: float | None = None
    reinicio_cuota: datetime | None = None
    mensaje_publico: str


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


class ResultadoPrueba(_ModeloContrato):
    proveedor: ProveedorId
    ok: bool
    estado: EstadoProveedorTipo
    modelos_texto: list[str] = Field(default_factory=list)
    faltan: list[str] = Field(default_factory=list)
    aviso: str | None = None
    latencia_ms: int = 0
    genero: bool = False
    uso: Uso | None = None


class ModeloDisponible(_ModeloContrato):
    id: str
    nombre: str | None = None
    contexto_max_tokens: int | None = None
    capacidades: Capacidades | None = None
    gratuito: bool | None = None


class LimitesInformados(_ModeloContrato):
    pedidos_restantes: int | None = None
    tokens_restantes: int | None = None
    reinicio_pedidos: datetime | None = None
    reinicio_tokens: datetime | None = None
    reintentar_en_s: float | None = None
    alcance: Literal["minuto", "dia", "desconocido"] = "desconocido"


class ReinicioDiario(_ModeloContrato):
    zona: str
    hora: str = Field(pattern=r"^\d{2}:\d{2}$")


class EstadoProveedor(_ModeloContrato):
    proveedor: ProveedorId
    activo: bool
    nivel: Nivel
    estado: EstadoProveedorTipo
    texto: str
    hasta: datetime | None = None
    origen_clave: Literal["almacen", "entorno", "sesion_ant"] | None = None
    modelo_principal: str | None = None
    modelo_economico: str | None = None
    limites_verificados: bool = False
    cuota_hoy_usados: int = 0
    cuota_hoy_limite: int | None = None
    ultimo_error: TipoError | None = None


class Estimacion(_ModeloContrato):
    pedidos: int
    costo_usd_min: Decimal
    costo_usd_max: Decimal | None = None
    segundos_min: int
    segundos_max: int | None = None
    entra_en_tope: bool | None = None
    avisos: list[str] = Field(default_factory=list)


class IntentoFallido(_ModeloContrato):
    proveedor: ProveedorId
    modelo: str
    intento: int
    tipo: TipoError
    http_estado: int | None = None
    espera_s: float | None = None
