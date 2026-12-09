"""Rutas de salud, sesión por cookie, control entre instancias y reporte CSP."""

from __future__ import annotations

import logging
import threading

from fastapi import APIRouter, Request, Response

from inversor import __version__
from inversor.api.esquemas.sistema import PedidoSesion, ReporteCSP, SaludAPI
from inversor.api.rutas._comun import obtener_estado

log = logging.getLogger("inversor")
router = APIRouter(tags=["sesion"])


@router.get("/api/v1/salud", response_model=SaludAPI)
def salud(request: Request) -> SaludAPI:
    est = obtener_estado(request)
    return SaludAPI(app="inversor", version=__version__, huella=est.huella, modo=est.modo)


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
def mostrar_app(request: Request) -> dict[str, str]:
    est = obtener_estado(request)
    est.vigia.esperar_ventana()
    secreto = est.sesion.nuevo_secreto_arranque()
    return {"url": f"http://127.0.0.1:{est.puerto}/#k={secreto}"}


@router.post("/api/v1/app/cierre")
def cerrar_app(request: Request, response: Response) -> dict[str, bool]:
    est = obtener_estado(request)
    progreso = est.gestor.estado_progreso_legado()
    if progreso["corriendo"]:
        response.status_code = 409
        return {"cerrando": False}
    if est.apagar_cb is not None:
        threading.Thread(target=est.apagar_cb, daemon=True).start()
    return {"cerrando": True}
