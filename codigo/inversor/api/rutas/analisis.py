"""Rutas `/api/v1/informes/{id}/analisis` y elección de variante (`14` §8, `16` §2.5, D-08, D-19)."""

from __future__ import annotations

from fastapi import APIRouter, Request

from inversor.api import dependencias as deps
from inversor.api.errores import ErrorAPI
from inversor.api.esquemas.informes import (
    AnalisisAPI,
    AnalisisResumenAPI,
    EleccionVariantePedido,
    EleccionVarianteResp,
    a_fecha_segura,
    analisis_a_api,
    analisis_a_resumen,
)
from inversor.api.esquemas.trabajos import PedidoAnalisis, TrabajoCreado
from inversor.api.rutas._comun import obtener_estado
from inversor.aplicacion import analisis_ia
from inversor.aplicacion.trabajos import CarrilOcupado
from inversor.config.carga import perfil as cargar_perfil

router = APIRouter(prefix="/api/v1/informes", tags=["analisis_ia"])


@router.get("/{corrida_id}/analisis", response_model=list[AnalisisResumenAPI])
def listar_analisis_corrida(corrida_id: int) -> list[AnalisisResumenAPI]:
    repo = deps.abrir_repositorio()
    try:
        if not repo.leer_corrida(corrida_id):
            raise ErrorAPI("no_encontrado", 404, "Informe inexistente", f"No existe el informe #{corrida_id}.")
        return [analisis_a_resumen(a) for a in repo.listar_analisis(corrida_id) if analisis_a_resumen(a) is not None]
    finally:
        repo.cerrar()


@router.get("/{corrida_id}/analisis/{version}", response_model=AnalisisAPI)
def obtener_analisis_version(corrida_id: int, version: int) -> AnalisisAPI:
    repo = deps.abrir_repositorio()
    try:
        corrida = repo.leer_corrida(corrida_id)
        if not corrida:
            raise ErrorAPI("no_encontrado", 404, "Informe inexistente", f"No existe el informe #{corrida_id}.")
        reg = repo.leer_analisis(corrida_id, version=version)
        if not reg:
            raise ErrorAPI("no_encontrado", 404, "Análisis inexistente", f"No existe la versión {version}.")
        return analisis_a_api(reg, a_fecha_segura(corrida.get("fecha")))
    finally:
        repo.cerrar()


@router.post("/{corrida_id}/analisis", status_code=202, response_model=TrabajoCreado)
def crear_analisis_corrida(corrida_id: int, pedido: PedidoAnalisis, request: Request) -> TrabajoCreado:
    repo = deps.abrir_repositorio()
    try:
        if not repo.leer_corrida(corrida_id):
            raise ErrorAPI("no_encontrado", 404, "Informe inexistente", f"No existe el informe #{corrida_id}.")
    finally:
        repo.cerrar()
    est = obtener_estado(request)
    try:
        creado = est.gestor.lanzar_analisis(
            corrida_id,
            proveedor=pedido.proveedor,
            reutilizar_analistas=pedido.reutilizar_analistas,
            forzar=pedido.forzar,
        )
    except CarrilOcupado as exc:
        raise ErrorAPI("carril_ocupado", 409, "Carril IA ocupado", str(exc), trabajo_id=exc.trabajo_id) from exc
    return TrabajoCreado(trabajo_id=creado["trabajo_id"], analisis_trabajo_id=creado["trabajo_id"])


@router.post("/{corrida_id}/analisis/{version}/secciones/{seccion}/reintento", response_model=AnalisisAPI)
def reintentar_seccion_analisis(corrida_id: int, version: int, seccion: str) -> AnalisisAPI:
    repo = deps.abrir_repositorio()
    try:
        corrida = repo.leer_corrida(corrida_id)
        if not corrida:
            raise ErrorAPI("no_encontrado", 404, "Informe inexistente", f"No existe el informe #{corrida_id}.")
        actual = repo.leer_analisis(corrida_id, version=version)
        if not actual:
            raise ErrorAPI("no_encontrado", 404, "Análisis inexistente", f"No existe la versión {version}.")
        pasarela = deps.crear_pasarela_ia(proveedor=actual.get("proveedor"))
        try:
            actualizado = analisis_ia.reintentar_seccion(
                repo,
                corrida_id,
                version,
                seccion,
                corrida,
                cargar_perfil(),
                pasarela,
                repo_obs=deps.observatorio_repo,
                preparar_dossier_fn=deps._preparar_dossiers_de_corrida,
            )
        except ValueError as exc:
            raise ErrorAPI("estado_invalido", 409, "No se pudo reintentar", str(exc)) from exc
        return analisis_a_api(actualizado, a_fecha_segura(corrida.get("fecha")))
    finally:
        repo.cerrar()


@router.post("/{corrida_id}/variante", response_model=EleccionVarianteResp)
def elegir_variante_corrida(corrida_id: int, pedido: EleccionVariantePedido) -> EleccionVarianteResp:
    repo = deps.abrir_repositorio()
    try:
        if not repo.leer_corrida(corrida_id):
            raise ErrorAPI("no_encontrado", 404, "Informe inexistente", f"No existe el informe #{corrida_id}.")
        if pedido.variante == "con_ajustes_ia":
            if pedido.analisis_version is None:
                raise ErrorAPI(
                    "validacion",
                    422,
                    "Falta versión de análisis",
                    "Indicá qué versión del análisis querés aplicar.",
                    campos={"analisis_version": "Obligatorio al elegir con_ajustes_ia."},
                )
            an = repo.leer_analisis(corrida_id, version=pedido.analisis_version)
            if not an or not an.get("variante"):
                raise ErrorAPI("no_encontrado", 404, "Variante inexistente", "Esa versión no tiene variante guardada.")
        eleccion = repo.elegir_variante(corrida_id, pedido.variante, pedido.analisis_version)
        repo.registrar_auditoria(
            "elegir_variante",
            f"corrida:{corrida_id}",
            {"variante": pedido.variante, "analisis_version": pedido.analisis_version},
        )
        return EleccionVarianteResp(
            corrida_id=corrida_id,
            variante=pedido.variante,
            analisis_version=pedido.analisis_version,
            momento=eleccion["momento"],
        )
    finally:
        repo.cerrar()
