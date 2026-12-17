"""Rutas `/api/v1/mercado/*` y `/api/v1/fuentes`."""

from __future__ import annotations

from datetime import date
from typing import Any

from fastapi import APIRouter, Query

from inversor.api import dependencias as deps
from inversor.api.errores import ErrorAPI
from inversor.api.esquemas.comunes import ProcedenciaAPI
from inversor.api.esquemas.mercado import (
    RespuestaFlujosInstrumentoAPI,
    RespuestaInstrumentosAPI,
    RespuestaVerificacionesAPI,
)
from inversor.api.esquemas.sistema import PuntoSerieAPI, SerieMercadoAPI

router = APIRouter(tags=["mercado"])


@router.get("/api/v1/mercado/instrumentos", response_model=RespuestaInstrumentosAPI)
def listar_instrumentos_mercado(tipo: str | None = Query(default=None)) -> RespuestaInstrumentosAPI:
    repo = deps.abrir_repositorio()
    try:
        datos = deps.listar_instrumentos_mercado(repo, tipo=tipo)
        return RespuestaInstrumentosAPI(**datos)
    finally:
        repo.cerrar()


@router.get("/api/v1/mercado/instrumentos/{ticker}/flujos", response_model=RespuestaFlujosInstrumentoAPI)
def leer_flujos_instrumento(ticker: str) -> RespuestaFlujosInstrumentoAPI:
    repo = deps.abrir_repositorio()
    try:
        datos = deps.flujos_instrumento_mercado(repo, ticker)
        if datos is None:
            raise ErrorAPI("no_encontrado", 404, "Instrumento inexistente", f"No conocemos el ticker '{ticker}'.")
        return RespuestaFlujosInstrumentoAPI(**datos)
    finally:
        repo.cerrar()


@router.get("/api/v1/mercado/verificaciones", response_model=RespuestaVerificacionesAPI)
def listar_verificaciones_mercado() -> RespuestaVerificacionesAPI:
    repo = deps.abrir_repositorio()
    try:
        datos = deps.listar_verificaciones_mercado(repo)
        return RespuestaVerificacionesAPI(**datos)
    finally:
        repo.cerrar()


@router.get("/api/v1/mercado/series/{serie:path}", response_model=SerieMercadoAPI)
def leer_serie_mercado(serie: str, desde: date | None = Query(default=None)) -> SerieMercadoAPI:
    repo = deps.abrir_repositorio()
    try:
        puntos = repo.leer_serie(serie, desde=desde)
    finally:
        repo.cerrar()
    if not puntos:
        raise ErrorAPI("no_encontrado", 404, "Serie inexistente", f"No hay datos guardados para '{serie}'.")
    return SerieMercadoAPI(
        serie=serie,
        puntos=[PuntoSerieAPI(fecha=f, valor=float(v)) for f, v in puntos],
        procedencia=ProcedenciaAPI(
            fuente=serie.split(":", 1)[0],
            referencia=serie,
            fecha_dato=puntos[-1][0],
            obtenido=None,
            metodo="directo",
        ),
    )


@router.get("/api/v1/fuentes")
def salud_fuentes() -> dict[str, Any]:
    repo = deps.abrir_repositorio()
    try:
        foto, fecha = repo.leer_foto("fuentes")
        reciente = repo.salud_fuentes_reciente(limite=50)
    finally:
        repo.cerrar()
    return {"fecha": fecha, "fuentes": foto or [], "historial": reciente}
