"""Esquemas Pydantic de sesión, sistema, preferencias, auditoría y mercado."""

from __future__ import annotations

from datetime import date
from typing import Any, Literal

from pydantic import Field, SecretStr

from .comunes import Modelo, Momento, ProcedenciaAPI


class SaludAPI(Modelo):
    app: Literal["inversor"] = "inversor"
    version: str
    huella: str
    modo: Literal["instalado", "desarrollo", "prueba"] = "desarrollo"


class PedidoSesion(Modelo):
    k: SecretStr = Field(min_length=16, max_length=256)


class PreferenciaPedido(Modelo):
    valor: Any


class PreferenciaResp(Modelo):
    clave: str
    valor: Any
    actualizado: Momento


class PreferenciasAPI(Modelo):
    preferencias: dict[str, Any]


class AuditoriaItemAPI(Modelo):
    id: int
    momento: Momento
    accion: str
    objeto: str | None = None
    detalle: dict[str, Any]
    hash_anterior: str
    hash: str


class ListaAuditoriaAPI(Modelo):
    items: list[AuditoriaItemAPI]
    siguiente_antes_de: int | None = None


class DiagnosticoAPI(Modelo):
    version: str
    huella: str
    version_esquema: int
    modo: Literal["instalado", "desarrollo", "prueba"]
    corridas_guardadas: int
    planes_guardados: int
    trabajos_recientes: int
    cadena_auditoria_ok: bool


class RespaldoCreadoAPI(Modelo):
    archivo: str
    momento: Momento


class PedidoConfirmacion(Modelo):
    confirmacion: Literal["BORRAR", "CONFIRMAR"] | None = None


class PuntoSerieAPI(Modelo):
    fecha: date
    valor: float


class SerieMercadoAPI(Modelo):
    serie: str
    puntos: list[PuntoSerieAPI]
    procedencia: ProcedenciaAPI


class ReporteCSP(Modelo):
    documento: str | None = Field(default=None, alias="document-uri")
    directiva: str | None = Field(default=None, alias="violated-directive")
    bloqueado: str | None = Field(default=None, alias="blocked-uri")
