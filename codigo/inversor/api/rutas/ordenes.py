"""Rutas `/api/v1/ordenes/*` para checklist manual de órdenes (`v4` §4.4, sin broker automático)."""

from __future__ import annotations

from fastapi import APIRouter, Query

from inversor.api import dependencias as deps
from inversor.api.errores import ErrorAPI
from inversor.api.esquemas.ordenes import (
    LoteOrdenAPI,
    OrdenItemAPI,
    PedidoCancelarOrdenAPI,
    PedidoCrearLoteAPI,
    PedidoEditarPrecioOrdenAPI,
    PedidoEjecucionManualAPI,
    RespuestaListaLotesAPI,
    ResumenTopesOrdenesAPI,
)
from inversor.aplicacion.ordenes import (
    EstadoOrdenInvalido,
    OrdenesApagadas,
    SinTopesOrdenes,
    ValidacionOrden,
)
from inversor.nucleo.errores import RegistroNoEncontrado

router = APIRouter(prefix="/api/v1/ordenes", tags=["ordenes"])


@router.get("/lotes", response_model=RespuestaListaLotesAPI)
def listar_lotes_ordenes(limite: int = Query(default=20, ge=1, le=100)) -> RespuestaListaLotesAPI:
    repo = deps.abrir_repositorio()
    try:
        resumen = deps.resumen_topes_ordenes(repo)
        lotes = deps.listar_lotes_ordenes(repo, limite=limite)
        return RespuestaListaLotesAPI(
            resumen_topes=ResumenTopesOrdenesAPI(**resumen),
            lotes=[LoteOrdenAPI(**it) for it in lotes],
        )
    finally:
        repo.cerrar()


@router.post("/lotes", status_code=201, response_model=LoteOrdenAPI)
def crear_lote_ordenes(pedido: PedidoCrearLoteAPI) -> LoteOrdenAPI:
    repo = deps.abrir_repositorio()
    try:
        lote = deps.crear_lote_ordenes_manual(
            repo,
            aprobacion_id=pedido.aprobacion_id,
            broker=pedido.broker,
            entorno=pedido.entorno,
        )
        return LoteOrdenAPI(**lote)
    except OrdenesApagadas as exc:
        raise ErrorAPI("ordenes_apagadas", 403, "Órdenes automáticas desactivadas", str(exc)) from exc
    except RegistroNoEncontrado as exc:
        raise ErrorAPI("no_encontrado", 404, "Aprobación no encontrada", str(exc)) from exc
    except ValidacionOrden as exc:
        raise ErrorAPI("validacion", 422, "Lote inválido", str(exc)) from exc
    finally:
        repo.cerrar()


@router.get("/lotes/{lote_id}", response_model=LoteOrdenAPI)
def obtener_lote_ordenes(lote_id: int) -> LoteOrdenAPI:
    repo = deps.abrir_repositorio()
    try:
        lote = deps.obtener_lote_ordenes(repo, lote_id)
        if lote is None:
            raise ErrorAPI("no_encontrado", 404, "Lote no encontrado", f"No existe el lote #{lote_id}.")
        return LoteOrdenAPI(**lote)
    finally:
        repo.cerrar()


@router.patch("/{orden_id}", response_model=OrdenItemAPI)
def editar_precio_orden(orden_id: int, pedido: PedidoEditarPrecioOrdenAPI) -> OrdenItemAPI:
    repo = deps.abrir_repositorio()
    try:
        orden = deps.editar_precio_orden_manual(repo, orden_id, precio_limite=pedido.precio_limite)
        return OrdenItemAPI(**orden)
    except RegistroNoEncontrado as exc:
        raise ErrorAPI("no_encontrado", 404, "Orden no encontrada", str(exc)) from exc
    except EstadoOrdenInvalido as exc:
        raise ErrorAPI("estado_invalido", 409, "No se puede editar la orden", str(exc)) from exc
    except ValidacionOrden as exc:
        raise ErrorAPI("validacion", 422, "Precio límite fuera de tolerancia", str(exc)) from exc
    finally:
        repo.cerrar()


@router.post("/{orden_id}/ejecucion-manual", response_model=OrdenItemAPI)
def registrar_ejecucion_manual(orden_id: int, pedido: PedidoEjecucionManualAPI) -> OrdenItemAPI:
    repo = deps.abrir_repositorio()
    try:
        orden = deps.ejecutar_orden_manual(
            repo,
            orden_id,
            cantidad=pedido.cantidad,
            precio=pedido.precio,
        )
        return OrdenItemAPI(**orden)
    except RegistroNoEncontrado as exc:
        raise ErrorAPI("no_encontrado", 404, "Orden no encontrada", str(exc)) from exc
    except (EstadoOrdenInvalido, SinTopesOrdenes) as exc:
        raise ErrorAPI("estado_invalido", 409, "Faltan topes o estado inválido", str(exc)) from exc
    except ValidacionOrden as exc:
        raise ErrorAPI("fuera_de_limite", 422, "Supera los límites configurados", str(exc)) from exc
    finally:
        repo.cerrar()


@router.post("/{orden_id}/cancelacion", response_model=OrdenItemAPI)
def cancelar_orden_manual(orden_id: int, pedido: PedidoCancelarOrdenAPI) -> OrdenItemAPI:
    repo = deps.abrir_repositorio()
    try:
        orden = deps.cancelar_orden_manual(repo, orden_id, motivo=pedido.motivo)
        return OrdenItemAPI(**orden)
    except RegistroNoEncontrado as exc:
        raise ErrorAPI("no_encontrado", 404, "Orden no encontrada", str(exc)) from exc
    except EstadoOrdenInvalido as exc:
        raise ErrorAPI("estado_invalido", 409, "No se puede cancelar la orden", str(exc)) from exc
    finally:
        repo.cerrar()
