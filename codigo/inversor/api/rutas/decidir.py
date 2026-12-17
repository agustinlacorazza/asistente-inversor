"""Rutas `/api/v1/decidir` para propuestas de IA y flujo guiado (`v4` §5.1)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse

from inversor.api import dependencias as deps
from inversor.api.errores import ErrorAPI
from inversor.api.esquemas.decidir import (
    ContextoDecisionAPI,
    EvidenciaItemAPI,
    LimitePropuestaAPI,
    PataPropuestaAPI,
    PedidoAprobacionDecisionAPI,
    PropuestaTarjetaAPI,
    RespuestaAprobacionDecisionAPI,
    RespuestaPropuestasAPI,
)

router = APIRouter(prefix="/api/v1/decidir", tags=["decidir"])

_PRIORIDAD_ESTADO = {
    "sin_respaldo": 4,
    "fuera_de_cartera": 3,
    "contradice_tesis": 2,
    "acotada": 1,
    "aplicable": 0,
}


def _normalizar_evidencia_items(crudos: Any) -> list[EvidenciaItemAPI]:
    salida: list[EvidenciaItemAPI] = []
    vistos: set[str] = set()
    for item in crudos or ():
        if isinstance(item, dict):
            eid = str(item.get("id") or "").strip()
            tipo = str(item.get("tipo") or "desconocido")
            if tipo not in ("eje", "hecho", "marca", "desconocido"):
                tipo = "desconocido"
            titulo = str(item.get("titulo") or eid)
        else:
            eid = str(item).strip()
            tipo = "desconocido"
            titulo = eid
        if eid and eid not in vistos:
            vistos.add(eid)
            salida.append(EvidenciaItemAPI(id=eid, tipo=tipo, titulo=titulo))  # type: ignore[arg-type]
    return salida


def _agrupar_tarjetas(filas: list[dict[str, Any]]) -> list[PropuestaTarjetaAPI]:
    grupos: list[list[dict[str, Any]]] = []
    indice_por_grupo: dict[str, int] = {}
    for f in filas:
        g = str(f.get("grupo") or "").strip()
        clave = f"{f.get('origen', 'analisis')}:{f.get('consulta_id') or ''}:{g}" if g else ""
        if clave and clave in indice_por_grupo:
            grupos[indice_por_grupo[clave]].append(f)
        else:
            if clave:
                indice_por_grupo[clave] = len(grupos)
            grupos.append([f])

    tarjetas: list[PropuestaTarjetaAPI] = []
    for bloque in grupos:
        prim = bloque[0]
        patas = [
            PataPropuestaAPI(
                objetivo=str(item["objetivo"]),
                tipo_objetivo=item["tipo_objetivo"],  # type: ignore[arg-type]
                pedido_pp=float(item["pedido_pp"]),
                aplicable_pp=float(item["aplicable_pp"]),
            )
            for item in bloque
        ]
        evidencias: list[EvidenciaItemAPI] = []
        vistos_ev: set[str] = set()
        for item in bloque:
            for ev in _normalizar_evidencia_items(item.get("evidencia")):
                if ev.id not in vistos_ev:
                    vistos_ev.add(ev.id)
                    evidencias.append(ev)

        peor = max(bloque, key=lambda it: _PRIORIDAD_ESTADO.get(str(it["estado"]), 0))
        estado_grupo = str(peor["estado"])
        lim_raw = next((it.get("limite") for it in bloque if it.get("limite")), None)
        limite_obj = (
            LimitePropuestaAPI(tipo=lim_raw["tipo"], valor=lim_raw.get("valor"))
            if isinstance(lim_raw, dict) and lim_raw.get("tipo")
            else None
        )
        aplicar_defecto = str(prim.get("origen") or "analisis") == "analisis" and estado_grupo in (
            "aplicable",
            "acotada",
        )
        tarjetas.append(
            PropuestaTarjetaAPI(
                id=int(prim["id"]),
                origen=prim["origen"],  # type: ignore[arg-type]
                grupo=str(prim.get("grupo") or ""),
                patas=patas,
                motivo=str(prim.get("motivo") or ""),
                evidencia=evidencias,
                estado=estado_grupo,  # type: ignore[arg-type]
                limite=limite_obj,
                aplicar_por_defecto=aplicar_defecto,
            )
        )
    return tarjetas


@router.get("/propuestas", response_model=RespuestaPropuestasAPI)
def obtener_propuestas_decidir(
    corrida_id: int | None = Query(default=None, ge=1),
    analisis_version: int | None = Query(default=None, ge=1),
) -> RespuestaPropuestasAPI:
    repo = deps.abrir_repositorio()
    try:
        cid = corrida_id
        if cid is None:
            ultima = repo.ultima_corrida()
            if not ultima:
                raise ErrorAPI("no_encontrado", 404, "Sin corrida", "Todavía no hay corridas guardadas.")
            cid = int(ultima["corrida"])

        an = repo.leer_analisis(cid, analisis_version)
        ver = int(an["version"]) if an is not None else analisis_version
        veredicto: str | None = None
        if an is not None:
            for s in an.get("secciones") or ():
                if s.get("seccion") == "propuesta" and isinstance(s.get("contenido"), dict):
                    veredicto = s["contenido"].get("veredicto")
                    break

        filas = repo.listar_propuestas_ia(cid, ver)
        tarjetas = _agrupar_tarjetas(filas)
        return RespuestaPropuestasAPI(
            corrida_id=cid,
            analisis_version=ver,
            veredicto_revisor=veredicto,
            propuestas=tarjetas,
        )
    finally:
        repo.cerrar()


@router.get("/contexto", response_model=ContextoDecisionAPI)
def obtener_contexto_decidir(
    corrida_id: int | None = Query(default=None, ge=1),
) -> ContextoDecisionAPI:
    repo = deps.abrir_repositorio()
    try:
        ctx = deps.obtener_contexto_decision(repo, corrida_id=corrida_id)
        if ctx is None:
            raise ErrorAPI("no_encontrado", 404, "Sin corrida", "Todavía no hay corridas guardadas.")
        return ContextoDecisionAPI(**ctx)
    finally:
        repo.cerrar()


@router.post("/aprobaciones", status_code=201, response_model=RespuestaAprobacionDecisionAPI)
def aprobar_decision(pedido: PedidoAprobacionDecisionAPI):
    repo = deps.abrir_repositorio()
    try:
        estado, datos = deps.aprobar_decision_oficial(
            repo,
            corrida_id=pedido.corrida_id,
            huella_contexto=pedido.huella_contexto,
            entrada=pedido.entrada,
            resultado_cliente=pedido.resultado_cliente,
        )
        if estado == "sin_corrida":
            raise ErrorAPI("no_encontrado", 404, "Sin corrida", "Todavía no hay corridas guardadas.")
        if estado == "contexto_viejo":
            raise ErrorAPI(
                "contexto_viejo",
                409,
                "Contexto actualizado",
                "Los datos cambiaron desde que abriste la pantalla. Actualizá e intentá de nuevo.",
            )
        if estado == "resultado_distinto":
            return JSONResponse(
                status_code=409,
                media_type="application/problem+json",
                content={
                    "type": "urn:inversor:problema:resultado_distinto",
                    "title": "El cálculo final cambió",
                    "status": 409,
                    "detail": "Revisá la compra actualizada antes de aprobar.",
                    "codigo": "resultado_distinto",
                    "resultado": datos["resultado"],
                },
            )
        return RespuestaAprobacionDecisionAPI(**datos)
    finally:
        repo.cerrar()
