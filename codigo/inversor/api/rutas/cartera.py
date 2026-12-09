"""Rutas `/api/v1/cartera` para tenencias reales, CSV y rebalanceo (`05` §9, `12` E12)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Response

from inversor.api import dependencias as deps
from inversor.api.errores import ErrorAPI
from inversor.api.esquemas.cartera import (
    AltaTenenciaPedido,
    CompraSugeridaAPI,
    ConfirmarCsvPedido,
    ConfirmarCsvResp,
    DesvioClaseAPI,
    EstadoCarteraAPI,
    ListaMapeosAPI,
    ListaResultadosAPI,
    MapeoImportacionAPI,
    PedidoRebalanceo,
    PosicionValuadaAPI,
    PrevisualizarCsvPedido,
    PrevisualizarCsvResp,
    ResultadoCorridaAPI,
    ResultadoHorizonteAPI,
)
from inversor.api.esquemas.comunes import ProcedenciaAPI
from inversor.aplicacion import cartera as app_cartera

router = APIRouter(prefix="/api/v1/cartera", tags=["cartera"])


def _a_fecha_o_none(valor: str | None) -> date | None:
    if not valor:
        return None
    try:
        return date.fromisoformat(valor[:10])
    except ValueError:
        return None


def _estado_a_api(estado: dict[str, Any]) -> EstadoCarteraAPI:
    posiciones = [
        PosicionValuadaAPI(
            id=p["id"],
            fecha=p["fecha"],
            broker=p["broker"],
            ticker=p["ticker"],
            clase=p["clase"],
            en_universo=p["en_universo"],
            cantidad=Decimal(str(p["cantidad"])),
            moneda=p["moneda"],
            precio_ars=p["precio_ars"],
            valor_ars=p["valor_ars"],
            valor_usd=p["valor_usd"],
            procedencia=ProcedenciaAPI(
                fuente=p["fuente_precio"],
                referencia=p["ticker"],
                fecha_dato=_a_fecha_o_none(p["fecha_precio"]),
                obtenido=None,
                metodo=p["metodo_precio"],
                insumos=[],
            ),
            motivo_sd=p["motivo_sd"],
        )
        for p in estado["tenencias"]
    ]
    desvios = [
        DesvioClaseAPI(
            clase=d["clase"],
            nombre=d["nombre"],
            valor_ars=d["valor_ars"],
            valor_usd=d["valor_usd"],
            peso_actual_pct=float(d["peso_actual_pct"]),
            peso_objetivo_pct=float(d["peso_objetivo_pct"]),
            desvio_pp=float(d["desvio_pp"]),
        )
        for d in estado["desvios"]
    ]
    rebalanceo = [
        CompraSugeridaAPI(
            clase=r["clase"],
            nombre=r["nombre"],
            valor_actual_usd=r["valor_actual_usd"],
            peso_actual_pct=float(r["peso_actual_pct"]),
            peso_objetivo_pct=float(r["peso_objetivo_pct"]),
            desvio_pp=float(r["desvio_pp"]),
            compra_usd=r["compra_usd"],
            compra_ars=r["compra_ars"],
            venta_usd=r["venta_usd"],
            venta_ars=r["venta_ars"],
            costo_venta_ars=r["costo_venta_ars"],
            peso_final_pct=float(r["peso_final_pct"]),
        )
        for r in estado["rebalanceo"]
    ]
    resultados = [
        ResultadoCorridaAPI(
            corrida_id=item["corrida_id"],
            fecha=item["fecha"],
            horizontes={k: ResultadoHorizonteAPI(**v) for k, v in item["horizontes"].items()},
        )
        for item in estado["resultados"]
    ]
    return EstadoCarteraAPI(
        ccl_ars=Decimal(estado["ccl_ars"]) if estado["ccl_ars"] is not None else None,
        total_ars=Decimal(estado["total_ars"]),
        total_usd=Decimal(estado["total_usd"]),
        aporte_ars=Decimal(estado["aporte_ars"]),
        permitir_ventas=estado["permitir_ventas"],
        tenencias=posiciones,
        desvios=desvios,
        rebalanceo=rebalanceo,
        resultados=resultados,
    )


@router.get("", response_model=EstadoCarteraAPI)
def obtener_cartera() -> EstadoCarteraAPI:
    repo = deps.abrir_repositorio()
    try:
        return _estado_a_api(deps.obtener_cartera_estado(repo))
    finally:
        repo.cerrar()


@router.post("/tenencias", response_model=PosicionValuadaAPI, status_code=201)
def agregar_tenencia(pedido: AltaTenenciaPedido) -> PosicionValuadaAPI:
    repo = deps.abrir_repositorio()
    try:
        creada = deps.agregar_tenencia_real(
            repo,
            fecha=pedido.fecha,
            broker=pedido.broker,
            ticker=pedido.ticker.strip().upper(),
            cantidad=pedido.cantidad,
            moneda=pedido.moneda,
            precio_promedio=format(pedido.precio_promedio, "f") if pedido.precio_promedio else None,
        )
        estado = deps.obtener_cartera_estado(repo)
        pos = next((p for p in estado["tenencias"] if p["id"] == creada["id"]), None)
        if pos is None:
            raise ErrorAPI(422, "tenencia_invalida", "Tenencia inválida", "No se pudo valuar la tenencia.")
        return _estado_a_api({**estado, "tenencias": [pos]}).tenencias[0]
    finally:
        repo.cerrar()


@router.delete("/tenencias/{tenencia_id}", status_code=204)
def eliminar_tenencia(tenencia_id: int) -> Response:
    repo = deps.abrir_repositorio()
    try:
        ok = deps.eliminar_tenencia_real(repo, tenencia_id)
        if not ok:
            raise ErrorAPI(404, "no_encontrada", "Tenencia no encontrada", f"No existe la tenencia #{tenencia_id}.")
        return Response(status_code=204)
    finally:
        repo.cerrar()


@router.post("/importar/previsualizar", response_model=PrevisualizarCsvResp)
def previsualizar_csv(pedido: PrevisualizarCsvPedido) -> PrevisualizarCsvResp:
    prev = app_cartera.parsear_csv_tenencias(
        pedido.contenido_csv,
        pedido.mapeo,
        broker_defecto=pedido.broker_defecto,
    )
    return PrevisualizarCsvResp(**prev)


@router.post("/importar/confirmar", response_model=ConfirmarCsvResp, status_code=201)
def confirmar_csv(pedido: ConfirmarCsvPedido) -> ConfirmarCsvResp:
    prev = app_cartera.parsear_csv_tenencias(
        pedido.contenido_csv,
        pedido.mapeo,
        broker_defecto=pedido.broker_defecto,
    )
    if not prev["filas_validas"]:
        raise ErrorAPI(
            422,
            "csv_sin_filas",
            "Sin filas válidas",
            "El archivo CSV no contiene filas válidas para importar con el mapeo elegido.",
        )
    repo = deps.abrir_repositorio()
    try:
        res = deps.confirmar_importacion_tenencias(
            repo,
            archivo_huella=prev["archivo_huella"],
            filas=prev["filas_validas"],
            mapeo=pedido.mapeo,
            broker_defecto=pedido.broker_defecto,
            guardar_mapeo_nombre=pedido.guardar_mapeo_nombre,
        )
        return ConfirmarCsvResp(**res)
    finally:
        repo.cerrar()


@router.get("/mapeos", response_model=ListaMapeosAPI)
def listar_mapeos() -> ListaMapeosAPI:
    repo = deps.abrir_repositorio()
    try:
        items = [MapeoImportacionAPI(**m) for m in deps.listar_mapeos_importacion(repo)]
        return ListaMapeosAPI(items=items)
    finally:
        repo.cerrar()


@router.post("/rebalanceo", response_model=EstadoCarteraAPI)
def recalcular_rebalanceo(pedido: PedidoRebalanceo) -> EstadoCarteraAPI:
    repo = deps.abrir_repositorio()
    try:
        estado = deps.obtener_cartera_estado(
            repo,
            aporte_ars=pedido.aporte_ars,
            permitir_ventas=pedido.permitir_ventas,
        )
        return _estado_a_api(estado)
    finally:
        repo.cerrar()


@router.get("/resultados", response_model=ListaResultadosAPI)
def listar_resultados() -> ListaResultadosAPI:
    repo = deps.abrir_repositorio()
    try:
        estado = deps.obtener_cartera_estado(repo)
        api_est = _estado_a_api(estado)
        return ListaResultadosAPI(items=api_est.resultados)
    finally:
        repo.cerrar()
