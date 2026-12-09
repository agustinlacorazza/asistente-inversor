"""Catálogo cerrado de errores RFC 9457 (`application/problem+json`) para la API local (`16` §2.2)."""

from __future__ import annotations

import logging
from typing import Any, Literal

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict
from starlette.exceptions import HTTPException as StarletteHTTPException

from inversor.nucleo.errores import ErrorConfiguracion
from inversor.nucleo.registro import redactar_texto

log = logging.getLogger("inversor")

CodigoError = Literal[
    "sesion_requerida",
    "host_invalido",
    "origen_invalido",
    "token_control_invalido",
    "cuerpo_demasiado_grande",
    "validacion",
    "confirmacion_requerida",
    "no_encontrado",
    "carril_ocupado",
    "paquete_viejo",
    "sin_informe",
    "ya_aprobada",
    "estado_invalido",
    "modo_desarrollo",
    "operacion_en_curso",
    "ia_desactivada",
    "proveedor_no_instalado",
    "clave_rechazada",
    "proveedor_no_disponible",
    "demasiados_intentos",
    "pin_requerido",
    "pin_incorrecto",
    "boveda_no_legible",
    "ordenes_apagadas",
    "fuera_de_horario",
    "sin_precio_del_dia",
    "fuera_de_limite",
    "desvio_de_precio",
    "previsualizacion_vencida",
    "orden_desconocida_pendiente",
    "interno",
]


class Problema(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    type: str
    title: str
    status: int
    detail: str
    codigo: CodigoError
    campos: dict[str, str] | None = None
    reintentar_en_s: int | None = None
    trabajo_id: str | None = None


class ErrorAPI(Exception):
    """Error controlado traducido a `application/problem+json`."""

    def __init__(
        self,
        codigo: CodigoError,
        status: int,
        title: str,
        detail: str | None = None,
        *,
        campos: dict[str, str] | None = None,
        reintentar_en_s: int | None = None,
        trabajo_id: str | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(detail or title)
        self.codigo = codigo
        self.status = status
        self.title = title
        self.detail = detail or title
        self.campos = campos
        self.reintentar_en_s = reintentar_en_s
        self.trabajo_id = trabajo_id
        self.headers = dict(headers or {})


def respuesta_problema(err: ErrorAPI) -> JSONResponse:
    problema = Problema(
        type=f"urn:inversor:problema:{err.codigo}",
        title=err.title,
        status=err.status,
        detail=redactar_texto(err.detail),
        codigo=err.codigo,
        campos=err.campos,
        reintentar_en_s=err.reintentar_en_s,
        trabajo_id=err.trabajo_id,
    )
    cabeceras = dict(err.headers)
    if err.reintentar_en_s is not None and "Retry-After" not in cabeceras:
        cabeceras["Retry-After"] = str(err.reintentar_en_s)
    return JSONResponse(
        status_code=err.status,
        content=problema.model_dump(mode="json", exclude_none=True),
        media_type="application/problem+json",
        headers=cabeceras,
    )


def registrar_manejadores(app: Any) -> None:
    @app.exception_handler(ErrorAPI)
    async def _manejar_error_api(_req: Request, exc: ErrorAPI) -> JSONResponse:
        return respuesta_problema(exc)

    @app.exception_handler(RequestValidationError)
    async def _manejar_validacion(_req: Request, exc: RequestValidationError) -> JSONResponse:
        campos: dict[str, str] = {}
        for item in exc.errors():
            loc = ".".join(str(x) for x in item.get("loc", ()) if x != "body") or "cuerpo"
            campos[loc] = str(item.get("msg", "Valor inválido"))
        return respuesta_problema(
            ErrorAPI(
                "validacion",
                422,
                "Datos inválidos",
                "Revisá los campos señalados e intentá de nuevo.",
                campos=campos,
            )
        )

    @app.exception_handler(ErrorConfiguracion)
    async def _manejar_config(_req: Request, exc: ErrorConfiguracion) -> JSONResponse:
        log.warning("Configuración inválida: %s", redactar_texto(str(exc)))
        return respuesta_problema(
            ErrorAPI(
                "validacion",
                422,
                "Configuración inválida",
                redactar_texto(str(exc)),
            )
        )

    @app.exception_handler(StarletteHTTPException)
    async def _manejar_http(_req: Request, exc: StarletteHTTPException) -> JSONResponse:
        if exc.status_code == 404:
            return respuesta_problema(ErrorAPI("no_encontrado", 404, "No encontrado", "El recurso pedido no existe."))
        return respuesta_problema(ErrorAPI("interno", exc.status_code, "Error HTTP", redactar_texto(str(exc.detail))))

    @app.exception_handler(Exception)
    async def _manejar_inesperado(req: Request, _exc: Exception) -> JSONResponse:
        log.exception("Error inesperado en %s %s", req.method, req.url.path)
        return respuesta_problema(
            ErrorAPI(
                "interno",
                500,
                "Error interno",
                "Ocurrió un problema inesperado. Revisá el registro para ver el detalle técnico.",
            )
        )
