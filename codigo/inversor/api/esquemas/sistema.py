"""Esquemas Pydantic de sesión, sistema, preferencias, auditoría y mercado."""

from __future__ import annotations

from datetime import date
from typing import Any, Literal

from pydantic import Field, SecretStr

from inversor.aplicacion.actualizaciones import EstadoActualizacion

from .comunes import Modelo, Momento, ProcedenciaAPI


class SaludAPI(Modelo):
    app: Literal["inversor"] = "inversor"
    version: str
    huella: str
    modo: Literal["instalado", "desarrollo", "prueba"] = "desarrollo"
    depurar: bool = False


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


class ActualizacionAPI(Modelo):
    modo: Literal["instalado", "desarrollo", "prueba"]
    version: str
    canal: Literal["estable", "prueba"]
    origen: str
    automatica: bool
    ultima_busqueda: Momento | None = None
    disponible: str | None = None
    notas: str | None = None
    estado: EstadoActualizacion
    error: str | None = None
    bloqueo: str | None = None


class AplicarActualizacion(Modelo):
    momento: Literal["ahora", "al_cerrar"]


class ImportacionOrigenAPI(Modelo):
    encontrado: bool
    origen: str | None = None
    corridas: int = 0
    ultima_fecha: str | None = None
    tiene_claves: bool = False
    ya_hay_datos: bool = False
    accesos_viejos: list[str] = Field(default_factory=list)


class ImportacionPedidoAPI(Modelo):
    origen: str | None = Field(default=None, max_length=500)
    confirmado_reemplazo: bool = False
    reemplazar_accesos: bool = False


class ImportacionResultadoAPI(Modelo):
    corridas: int
    boveda_copiada: bool
    informes_copiados: int
    accesos_quitados: int = 0


class BorradoTotalPedidoAPI(Modelo):
    confirmacion: str = Field(min_length=1, max_length=32)
    guardar_respaldo: bool = True


class BorradoTotalResultadoAPI(Modelo):
    borrado: bool
    respaldo: str | None = None


class RegistroEntradaAPI(Modelo):
    momento: str
    nivel: str
    modulo: str
    mensaje: str
    trabajo_id: str | None = None
    paso: str | None = None
    duracion_ms: int | None = None
    detalle: str | None = None


class ListaRegistrosAPI(Modelo):
    items: list[RegistroEntradaAPI]
    archivo: str | None = None


class RegistroClienteEntrada(Modelo):
    nivel: Literal["ERROR", "WARNING", "INFO"] = "ERROR"
    origen: str = Field(default="interfaz", min_length=1, max_length=64)
    mensaje: str = Field(min_length=1, max_length=600)
    detalle: str | None = Field(default=None, max_length=1500)
    ruta: str | None = Field(default=None, max_length=200)


class FuenteSaludAPI(Modelo):
    id: str
    nombre: str
    ultimo_dato: str | None = None
    estado: Literal["ok", "vieja", "error", "pendiente"] = "ok"
    texto: str | None = None


class AvisoSaludDatosAPI(Modelo):
    instrumento: str | None = None
    texto: str
    nivel: Literal["info", "cautela", "negativo"] = "cautela"


class SaludDatosAPI(Modelo):
    estado: Literal["al_dia", "con_avisos", "critico"]
    fecha_datos: str | None = None
    fuentes: list[FuenteSaludAPI] = Field(default_factory=list)
    avisos: list[AvisoSaludDatosAPI] = Field(default_factory=list)
