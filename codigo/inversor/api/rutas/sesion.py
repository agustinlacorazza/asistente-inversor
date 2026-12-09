"""Rutas de salud, sesión por cookie, control entre instancias y reporte CSP."""

from __future__ import annotations

import logging
import os
import threading

from fastapi import APIRouter, Body, Request, Response

from inversor import __version__
from inversor.api import dependencias as deps
from inversor.api.esquemas.comunes import Modelo
from inversor.api.esquemas.sistema import PedidoSesion, ReporteCSP, SaludAPI
from inversor.api.rutas._comun import obtener_estado
from inversor.aplicacion.trabajos import CarrilOcupado

log = logging.getLogger("inversor")
router = APIRouter(tags=["sesion"])


class PedidoMostrarApp(Modelo):
    generar: bool = False


@router.get("/api/v1/salud", response_model=SaludAPI)
def salud(request: Request) -> SaludAPI:
    est = obtener_estado(request)
    return SaludAPI(
        app="inversor",
        version=__version__,
        huella=est.huella,
        modo=est.modo,
        depurar=os.environ.get("INVERSOR_DEPURAR") == "1",
    )


@router.post("/api/v1/sesion", status_code=204)
def iniciar_sesion(pedido: PedidoSesion, request: Request) -> Response:
    est = obtener_estado(request)
    token = est.sesion.canjear_secreto(pedido.k.get_secret_value())
    resp = Response(status_code=204)
    resp.set_cookie(
        key=est.sesion.nombre_cookie,
        value=token,
        httponly=True,
        samesite="strict",
        path="/",
    )
    return resp


@router.post("/api/v1/csp", status_code=204)
def registrar_csp(reporte: ReporteCSP) -> Response:
    log.warning("Violación de CSP reportada: %s", reporte.model_dump(exclude_none=True))
    return Response(status_code=204)


@router.post("/api/v1/app/mostrar")
def mostrar_app(request: Request, pedido: PedidoMostrarApp = Body(default_factory=PedidoMostrarApp)) -> dict[str, str]:
    est = obtener_estado(request)
    if est.traer_al_frente_cb is not None:
        est.traer_al_frente_cb()
    if pedido.generar:
        try:
            est.gestor.lanzar("informe_mensual", {"descargar": True, "ia": None})
        except CarrilOcupado:
            pass
    secreto = est.sesion.nuevo_secreto_arranque()
    return {"url": f"http://127.0.0.1:{est.puerto}/#k={secreto}"}


@router.post("/api/v1/app/abrir-descargas", status_code=204)
def abrir_descargas() -> Response:
    deps.abrir_carpeta_sistema(deps.carpeta_descargas())
    return Response(status_code=204)


@router.post("/api/v1/app/abrir-datos", status_code=204)
def abrir_datos() -> Response:
    deps.abrir_carpeta_sistema(deps.carpeta_datos())
    return Response(status_code=204)


@router.post("/api/v1/app/cierre")
def cerrar_app(request: Request, response: Response) -> dict[str, bool]:
    est = obtener_estado(request)
    progreso = est.gestor.estado_progreso_legado()
    if progreso["corriendo"] or (est.ocupado_cb is not None and est.ocupado_cb()):
        response.status_code = 409
        return {"cerrando": False}
    if est.apagar_cb is not None:
        threading.Thread(target=est.apagar_cb, daemon=True).start()
    return {"cerrando": True}
