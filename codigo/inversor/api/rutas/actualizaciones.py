"""Rutas de actualizaciones, importación de datos y borrado total (`10` §7, §11.2-§11.3, `03` §9.2)."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Query, Request

from inversor.api import dependencias as deps
from inversor.api.errores import ErrorAPI
from inversor.api.esquemas.sistema import (
    ActualizacionAPI,
    AplicarActualizacion,
    BorradoTotalPedidoAPI,
    BorradoTotalResultadoAPI,
    ImportacionOrigenAPI,
    ImportacionPedidoAPI,
    ImportacionResultadoAPI,
)
from inversor.api.rutas._comun import obtener_estado
from inversor.aplicacion.actualizaciones import ocultar_usuario_en_ruta
from inversor.aplicacion.importacion import (
    borrar_datos_y_claves,
    detectar_origen_importacion,
    importar_datos_existentes,
)
from inversor.nucleo.errores import Conflicto, ErrorActualizacion, ErrorConfiguracion

router = APIRouter(tags=["actualizaciones"])


@router.get("/api/v1/app/actualizacion", response_model=ActualizacionAPI)
def estado_actualizacion(request: Request) -> ActualizacionAPI:
    est = obtener_estado(request)
    if est.actualizaciones is None:
        raise ErrorAPI("estado_invalido", 409, "Servicio de actualizaciones no disponible")
    return ActualizacionAPI.model_validate(est.actualizaciones.estado_actual())


@router.post("/api/v1/app/actualizacion/busqueda", status_code=202, response_model=ActualizacionAPI)
def buscar_actualizacion(request: Request) -> ActualizacionAPI:
    est = obtener_estado(request)
    if est.actualizaciones is None:
        raise ErrorAPI("estado_invalido", 409, "Servicio de actualizaciones no disponible")
    try:
        est.actualizaciones.buscar_en_hilo()
    except Conflicto as exc:
        raise ErrorAPI("modo_desarrollo", 409, "Actualizaciones desactivadas", str(exc)) from exc
    return ActualizacionAPI.model_validate(est.actualizaciones.estado_actual())


@router.post("/api/v1/app/actualizacion/aplicacion", status_code=202, response_model=ActualizacionAPI)
def aplicar_actualizacion(pedido: AplicarActualizacion, request: Request) -> ActualizacionAPI:
    est = obtener_estado(request)
    if est.actualizaciones is None:
        raise ErrorAPI("estado_invalido", 409, "Servicio de actualizaciones no disponible")
    try:
        datos = est.actualizaciones.aplicar(pedido.momento)
    except Conflicto as exc:
        raise ErrorAPI("operacion_en_curso", 409, "No se puede aplicar la actualización ahora", str(exc)) from exc
    except ErrorActualizacion as exc:
        raise ErrorAPI("interno", 500, "No se pudo aplicar la actualización", str(exc)) from exc
    return ActualizacionAPI.model_validate(datos)


@router.get("/api/v1/importacion/origen", response_model=ImportacionOrigenAPI)
def detectar_origen_importar(
    request: Request,
    ruta: str | None = Query(default=None, max_length=500),
) -> ImportacionOrigenAPI:
    est = obtener_estado(request)
    candidato = Path(ruta) if ruta else deps.origen_desarrollo_defecto()
    accesos = est.accesos_viejos_cb() if getattr(est, "accesos_viejos_cb", None) else []
    info = detectar_origen_importacion(
        candidato,
        deps.carpeta_datos(),
        inspeccionar_bd=deps.inspeccionar_bd_solo_lectura,
        accesos_viejos=accesos,
    )
    if info["origen"]:
        info["origen"] = ocultar_usuario_en_ruta(str(info["origen"]))
    info["accesos_viejos"] = [ocultar_usuario_en_ruta(a) for a in info["accesos_viejos"]]
    return ImportacionOrigenAPI.model_validate(info)


@router.post("/api/v1/importacion", status_code=201, response_model=ImportacionResultadoAPI)
def importar_datos(pedido: ImportacionPedidoAPI, request: Request) -> ImportacionResultadoAPI:
    est = obtener_estado(request)
    origen = Path(pedido.origen) if pedido.origen else deps.origen_desarrollo_defecto()
    if origen is None:
        raise ErrorAPI("validacion", 422, "Falta carpeta de origen", "Indicá la carpeta desde la cual importar.")
    try:
        res: dict[str, Any] = importar_datos_existentes(
            origen,
            deps.carpeta_datos(),
            deps.carpeta_informes(),
            inspeccionar_bd=deps.inspeccionar_bd_solo_lectura,
            copiar_bd=deps.copiar_bd_consistente,
            confirmado_reemplazo=pedido.confirmado_reemplazo,
            repo_factory=deps.abrir_repositorio,
        )
    except ErrorConfiguracion as exc:
        raise ErrorAPI("validacion", 422, "Origen de importación inválido", str(exc)) from exc
    except Conflicto as exc:
        raise ErrorAPI("confirmacion_requerida", 409, "Conflicto al importar datos", str(exc)) from exc

    accesos_quitados = 0
    if pedido.reemplazar_accesos and getattr(est, "quitar_accesos_viejos_cb", None):
        accesos_quitados = int(est.quitar_accesos_viejos_cb(None))
    return ImportacionResultadoAPI(**res, accesos_quitados=accesos_quitados)


@router.post("/api/v1/sistema/borrado-total", status_code=202, response_model=BorradoTotalResultadoAPI)
def borrar_todo(pedido: BorradoTotalPedidoAPI, request: Request) -> BorradoTotalResultadoAPI:
    est = obtener_estado(request)
    progreso = est.gestor.estado_progreso_legado()
    if progreso.get("corriendo") or (est.ocupado_cb is not None and est.ocupado_cb()):
        raise ErrorAPI(
            "operacion_en_curso", 409, "Hay un informe en curso", "Esperá a que termine el trabajo antes de borrar."
        )
    try:
        res = borrar_datos_y_claves(
            pedido.confirmacion,
            destino_datos=deps.carpeta_datos(),
            destino_informes=deps.carpeta_informes(),
            carpeta_descargas=deps.carpeta_descargas(),
            guardar_respaldo_descargas=pedido.guardar_respaldo,
            repo_factory=deps.abrir_repositorio,
            borrar_claves_cb=deps.limpiar_credenciales,
        )
    except ErrorConfiguracion as exc:
        raise ErrorAPI(
            "validacion",
            422,
            "Confirmación inválida",
            str(exc),
            campos={"confirmacion": str(exc)},
        ) from exc

    if res.get("respaldo"):
        res["respaldo"] = ocultar_usuario_en_ruta(str(res["respaldo"]))
    if est.apagar_cb is not None:
        threading.Timer(0.2, est.apagar_cb).start()
    return BorradoTotalResultadoAPI.model_validate(res)
