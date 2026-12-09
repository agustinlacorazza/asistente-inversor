"""Rutas `/api/v1/perfil`, `/api/v1/preferencias`, `/api/v1/sistema/*` y `/api/v1/auditoria`."""

from __future__ import annotations

import json
import logging
from typing import Any

from fastapi import APIRouter, Query, Request, Response

from inversor import __version__
from inversor.api import dependencias as deps
from inversor.api.errores import ErrorAPI
from inversor.api.esquemas.comunes import a_momento
from inversor.api.esquemas.sistema import (
    AuditoriaItemAPI,
    DiagnosticoAPI,
    ListaAuditoriaAPI,
    ListaRegistrosAPI,
    PreferenciaPedido,
    PreferenciaResp,
    PreferenciasAPI,
    RegistroClienteEntrada,
    RegistroEntradaAPI,
    RespaldoCreadoAPI,
)
from inversor.api.rutas._comun import obtener_estado
from inversor.aplicacion.actualizaciones import validar_origen_actualizacion
from inversor.config.carga import perfil as cargar_perfil
from inversor.config.validacion import validar_perfil
from inversor.nucleo import rutas
from inversor.nucleo.errores import ErrorConfiguracion
from inversor.nucleo.fechas import ahora_utc
from inversor.nucleo.registro import leer_registros_recientes, redactar_texto

router = APIRouter(tags=["sistema"])
log_interfaz = logging.getLogger("inversor.interfaz")


@router.get("/api/v1/perfil")
def leer_perfil() -> dict[str, Any]:
    return cargar_perfil()


@router.put("/api/v1/perfil")
def guardar_perfil(pedido: dict[str, Any]) -> dict[str, Any]:
    errores = validar_perfil(pedido, archivo="perfil_usuario.json")
    if errores:
        raise ErrorAPI(
            "validacion",
            422,
            "Perfil inválido",
            " ".join(errores),
            campos={"perfil": "; ".join(errores)},
        )
    destino = deps.carpeta_datos() / "perfil_usuario.json"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(pedido, ensure_ascii=False, indent=2), encoding="utf-8")
    repo = deps.abrir_repositorio()
    try:
        repo.registrar_auditoria("guardar_perfil", "perfil_usuario.json", {})
    finally:
        repo.cerrar()
    return cargar_perfil()


@router.get("/api/v1/preferencias", response_model=PreferenciasAPI)
def obtener_preferencias() -> PreferenciasAPI:
    repo = deps.abrir_repositorio()
    try:
        return PreferenciasAPI(preferencias=repo.leer_preferencias())
    finally:
        repo.cerrar()


@router.put("/api/v1/preferencias/{preferencia}", response_model=PreferenciaResp)
def guardar_preferencia(preferencia: str, pedido: PreferenciaPedido) -> PreferenciaResp:
    valor_guardar = pedido.valor
    if preferencia == "actualizaciones_origen":
        try:
            valor_guardar = validar_origen_actualizacion(str(pedido.valor))
        except ErrorConfiguracion as exc:
            raise ErrorAPI(
                "validacion",
                422,
                "Origen de actualizaciones inválido",
                str(exc),
                campos={"actualizaciones_origen": str(exc)},
            ) from exc
    repo = deps.abrir_repositorio()
    try:
        try:
            res = repo.guardar_preferencia(preferencia, valor_guardar)
        except ValueError as exc:
            raise ErrorAPI(
                "validacion",
                422,
                "Preferencia no válida",
                str(exc),
                campos={"preferencia": str(exc)},
            ) from exc
        return PreferenciaResp(
            clave=str(res["clave"]),
            valor=res["valor"],
            actualizado=a_momento(res["actualizado"]),  # type: ignore[arg-type]
        )
    finally:
        repo.cerrar()


@router.get("/api/v1/sistema/diagnostico", response_model=DiagnosticoAPI)
def diagnostico_sistema(request: Request) -> DiagnosticoAPI:
    est = obtener_estado(request)
    repo = deps.abrir_repositorio()
    try:
        corridas = len(repo.listar_corridas(limite=200))
        planes = len(repo.listar_planes(limite=200))
        trabajos = len(repo.listar_trabajos(limite=200))
        cadena_ok = deps.verificar_cadena_auditoria(repo)
        ver_esquema = repo.version_esquema()
    finally:
        repo.cerrar()
    return DiagnosticoAPI(
        version=__version__,
        huella=est.huella,
        version_esquema=int(ver_esquema),
        modo=est.modo,
        corridas_guardadas=corridas,
        planes_guardados=planes,
        trabajos_recientes=trabajos,
        cadena_auditoria_ok=cadena_ok,
    )


@router.post("/api/v1/sistema/respaldo", status_code=201, response_model=RespaldoCreadoAPI)
def crear_respaldo() -> RespaldoCreadoAPI:
    repo = deps.abrir_repositorio()
    try:
        ruta = repo.respaldo()
        repo.registrar_auditoria("respaldo_manual", str(ruta.name) if ruta else "copia", {})
        return RespaldoCreadoAPI(archivo=str(ruta.name) if ruta else "copia", momento=ahora_utc())
    finally:
        repo.cerrar()


@router.get("/api/v1/auditoria", response_model=ListaAuditoriaAPI)
def listar_auditoria(
    antes_de: int | None = Query(default=None, ge=1),
    limite: int = Query(default=50, ge=1, le=200),
) -> ListaAuditoriaAPI:
    repo = deps.abrir_repositorio()
    try:
        filas = repo.listar_auditoria(antes_de=antes_de, limite=limite)
        items = [
            AuditoriaItemAPI(
                id=int(f["id"]),
                momento=a_momento(f["momento"]),  # type: ignore[arg-type]
                accion=str(f["accion"]),
                objeto=f.get("objeto"),
                detalle=dict(f.get("detalle") or {}),
                hash_anterior=str(f["hash_anterior"]),
                hash=str(f["hash"]),
            )
            for f in filas
        ]
        siguiente = items[-1].id if len(items) == limite else None
        return ListaAuditoriaAPI(items=items, siguiente_antes_de=siguiente)
    finally:
        repo.cerrar()


@router.get("/api/v1/sistema/registros", response_model=ListaRegistrosAPI)
def listar_registros(
    limite: int = Query(default=200, ge=1, le=500),
    nivel: str | None = Query(default=None, max_length=16),
    buscar: str | None = Query(default=None, max_length=120),
) -> ListaRegistrosAPI:
    entradas, archivo = leer_registros_recientes(
        rutas.DATOS,
        limite=limite,
        nivel=nivel,
        buscar=buscar,
    )
    items = [RegistroEntradaAPI(**entrada) for entrada in entradas]
    return ListaRegistrosAPI(items=items, archivo=archivo)


@router.post("/api/v1/sistema/registros/cliente", status_code=204)
def registrar_error_cliente(pedido: RegistroClienteEntrada) -> Response:
    origen = redactar_texto(pedido.origen.strip())
    ruta_txt = f" ({redactar_texto(pedido.ruta.strip())})" if pedido.ruta else ""
    mensaje = redactar_texto(pedido.mensaje.strip())
    detalle = f" | {redactar_texto(pedido.detalle.strip())}" if pedido.detalle else ""
    texto = f"[{origen}]{ruta_txt} {mensaje}{detalle}"
    if pedido.nivel == "INFO":
        log_interfaz.info("%s", texto)
    elif pedido.nivel == "WARNING":
        log_interfaz.warning("%s", texto)
    else:
        log_interfaz.error("%s", texto)
    return Response(status_code=204)
