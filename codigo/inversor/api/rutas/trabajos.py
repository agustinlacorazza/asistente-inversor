"""Rutas de trabajos en dos carriles, Actividad y SSE (`14` §8, `16` §2.3, T17)."""

from __future__ import annotations

import asyncio
import json
import logging
import queue

from fastapi import APIRouter, Header, Query, Request
from fastapi.responses import PlainTextResponse, StreamingResponse
from pydantic import ValidationError

from inversor.api.errores import ErrorAPI
from inversor.api.esquemas.trabajos import (
    ListaActividadAPI,
    PedidoTrabajo,
    TrabajoCreado,
    TrabajoDetalleAPI,
    evento_dict_a_api,
    trabajo_dict_a_api,
)
from inversor.api.rutas._comun import obtener_estado
from inversor.aplicacion.trabajos import CarrilOcupado, TrabajoEstadoInvalido
from inversor.nucleo.errores import RegistroNoEncontrado

router = APIRouter(tags=["trabajos"])
log = logging.getLogger("inversor.api.trabajos")

MAX_CONEXIONES_SSE = 5
INTERVALO_PING_SSE_S = 15.0


@router.post("/api/v1/trabajos", status_code=202, response_model=TrabajoCreado)
def crear_trabajo(pedido: PedidoTrabajo, request: Request) -> TrabajoCreado:
    est = obtener_estado(request)
    try:
        creado = est.gestor.lanzar(pedido.tipo, pedido.opciones.model_dump())
    except CarrilOcupado as exc:
        raise ErrorAPI(
            "carril_ocupado",
            409,
            "Ya hay una tarea en curso",
            str(exc),
            trabajo_id=exc.trabajo_id,
        ) from exc
    return TrabajoCreado(
        trabajo_id=str(creado["trabajo_id"]),
        analisis_trabajo_id=creado.get("analisis_trabajo_id"),
    )


@router.get("/api/v1/actividad", response_model=ListaActividadAPI)
def listar_actividad(request: Request, limite: int = Query(default=50, ge=1, le=200)) -> ListaActividadAPI:
    est = obtener_estado(request)
    items = [trabajo_dict_a_api(t) for t in est.gestor.listar_actividad(limite=limite)]
    return ListaActividadAPI(items=items)


@router.get("/api/v1/trabajos/{trabajo_id}", response_model=TrabajoDetalleAPI)
def obtener_trabajo(trabajo_id: str, request: Request) -> TrabajoDetalleAPI:
    est = obtener_estado(request)
    info = est.gestor.leer_trabajo_con_progreso(trabajo_id)
    if not info:
        raise ErrorAPI("no_encontrado", 404, "Trabajo no encontrado", f"No existe el trabajo {trabajo_id}.")
    base_api = trabajo_dict_a_api(info)
    eventos_api = [evento_dict_a_api(ev) for ev in info.get("eventos", ())]
    return TrabajoDetalleAPI(
        **base_api.model_dump(),
        eventos=eventos_api,
        linea_tiempo=info.get("linea_tiempo"),
    )


@router.post("/api/v1/trabajos/{trabajo_id}/cancelacion", status_code=202)
def cancelar_trabajo(trabajo_id: str, request: Request) -> dict[str, object]:
    est = obtener_estado(request)
    try:
        job = est.gestor.cancelar(trabajo_id)
    except RegistroNoEncontrado as exc:
        raise ErrorAPI("no_encontrado", 404, "Trabajo no encontrado", str(exc)) from exc
    except TrabajoEstadoInvalido as exc:
        raise ErrorAPI("estado_invalido", 409, "No se puede cancelar", str(exc)) from exc
    return {"trabajo_id": job["id"], "cancelando": True}


@router.get("/api/v1/trabajos/{trabajo_id}/exportacion", response_class=PlainTextResponse)
def exportar_trabajo(trabajo_id: str, request: Request) -> PlainTextResponse:
    est = obtener_estado(request)
    try:
        texto = est.gestor.exportar_texto(trabajo_id)
    except RegistroNoEncontrado as exc:
        raise ErrorAPI("no_encontrado", 404, "Trabajo no encontrado", str(exc)) from exc
    return PlainTextResponse(
        content=texto,
        headers={"Content-Disposition": f'attachment; filename="actividad_{trabajo_id[:12]}.txt"'},
    )


def _formatear_sse(ev: dict) -> str:
    tipo = ev["tipo"]
    payload = evento_dict_a_api(ev).model_dump(mode="json")
    lineas = [f"event: {tipo}"]
    if ev.get("orden") is not None:
        lineas.append(f"id: {ev['orden']}")
    lineas.append(f"data: {json.dumps(payload, ensure_ascii=False)}")
    return "\n".join(lineas) + "\n\n"


def _intentar_formatear_sse(ev: dict, trabajo_id: str) -> str | None:
    try:
        return _formatear_sse(ev)
    except ValidationError as exc:
        log.warning(
            "Evento SSE omitido por validación (%s, tipo=%s, orden=%s): %s",
            trabajo_id,
            ev.get("tipo"),
            ev.get("orden"),
            exc,
        )
        return None


@router.get("/api/v1/trabajos/{trabajo_id}/eventos")
async def flujo_eventos_sse(
    trabajo_id: str,
    request: Request,
    tipos: str | None = Query(default=None),
    last_event_id: str | None = Header(default=None, alias="Last-Event-ID"),
) -> StreamingResponse:
    est = obtener_estado(request)
    info = est.gestor.leer_trabajo_con_progreso(trabajo_id)
    if not info:
        raise ErrorAPI("no_encontrado", 404, "Trabajo no encontrado", f"No existe el trabajo {trabajo_id}.")

    if not est.intentar_abrir_sse(MAX_CONEXIONES_SSE):
        raise ErrorAPI(
            "demasiados_intentos",
            429,
            "Demasiadas conexiones en vivo",
            f"Hay un máximo de {MAX_CONEXIONES_SSE} transmisiones abiertas a la vez.",
            reintentar_en_s=5,
        )

    try:
        desde = int(last_event_id) if last_event_id and last_event_id.isdigit() else 0
        filtro = {t.strip() for t in tipos.split(",") if t.strip()} if tipos else None
        cola, historial = est.gestor.suscribir(trabajo_id, despues_de_orden=desde)
    except Exception:
        est.cerrar_sse()
        raise

    async def generador():
        try:
            yield "retry: 2000\n\n"
            ultimo_orden = desde
            termino = info["estado"] not in ("en_cola", "corriendo")
            for ev in historial:
                if ev.get("orden") is not None:
                    ultimo_orden = max(ultimo_orden, int(ev["orden"]))
                if filtro is None or ev["tipo"] in filtro:
                    linea = _intentar_formatear_sse(ev, trabajo_id)
                    if linea is not None:
                        yield linea
                if ev["tipo"] == "fin":
                    termino = True
            if termino:
                return

            loop = asyncio.get_running_loop()
            prox_ping = loop.time() + est.ping_sse_s
            while not await request.is_disconnected():
                try:
                    ev = cola.get_nowait()
                    orden = ev.get("orden")
                    if orden is not None and int(orden) <= ultimo_orden:
                        continue
                    if orden is not None:
                        ultimo_orden = int(orden)
                    if filtro is None or ev["tipo"] in filtro:
                        linea = _intentar_formatear_sse(ev, trabajo_id)
                        if linea is not None:
                            yield linea
                    if ev["tipo"] == "fin":
                        break
                    prox_ping = loop.time() + est.ping_sse_s
                except queue.Empty:
                    ahora = loop.time()
                    if ahora >= prox_ping:
                        yield ": ping\n\n"
                        prox_ping = ahora + est.ping_sse_s
                    await asyncio.sleep(0.05)
        finally:
            est.gestor.desuscribir(trabajo_id, cola)
            est.cerrar_sse()

    return StreamingResponse(
        generador(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )
