"""Rutas `/api/v1/perfil`, `/api/v1/ia`, `/api/v1/preferencias`, `/api/v1/sistema/*` y `/api/v1/auditoria`."""

from __future__ import annotations

import json
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Query, Request, Response

from inversor import __version__
from inversor.api import dependencias as deps
from inversor.api.errores import ErrorAPI
from inversor.api.esquemas.comunes import ProveedorId, a_momento
from inversor.api.esquemas.ia import EstadoIAAPI, PedidoClaveIA, RespuestaGuardadoClaveIA
from inversor.api.esquemas.sistema import (
    AuditoriaItemAPI,
    DiagnosticoAPI,
    ListaAuditoriaAPI,
    PreferenciaPedido,
    PreferenciaResp,
    PreferenciasAPI,
    RespaldoCreadoAPI,
)
from inversor.api.rutas._comun import obtener_estado
from inversor.aplicacion.actualizaciones import validar_origen_actualizacion
from inversor.aplicacion.modelos_ia import ResultadoPrueba
from inversor.config.carga import perfil as cargar_perfil
from inversor.config.validacion import validar_perfil
from inversor.nucleo.errores import ErrorConfiguracion
from inversor.nucleo.fechas import ahora_utc

router = APIRouter(tags=["sistema"])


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


@router.get("/api/v1/ia", response_model=EstadoIAAPI)
def estado_ia() -> EstadoIAAPI:
    pasarela = deps.crear_pasarela_ia()
    return EstadoIAAPI(
        proveedores=pasarela.estado(),
        tope_mensual_usd=Decimal("0"),
        gasto_mes_usd=Decimal("0"),
        proveedor_preferido=cargar_perfil()["ia"].get("proveedor"),
    )


@router.put("/api/v1/ia/claves/{proveedor}", response_model=RespuestaGuardadoClaveIA)
def guardar_clave_ia(proveedor: ProveedorId, pedido: PedidoClaveIA) -> RespuestaGuardadoClaveIA:
    if not deps.proveedor_valido(proveedor):
        raise ErrorAPI("validacion", 422, "Proveedor no soportado todavía", f"Proveedor '{proveedor}' sin adaptador.")
    clave = pedido.clave.get_secret_value().strip()
    if pedido.probar:
        try:
            deps.probar_ia(proveedor, clave, cargar_perfil()["ia"])
        except deps.ErrorIA as exc:
            raise ErrorAPI("clave_rechazada", 400, "Clave rechazada", str(exc)) from exc
    boveda = deps.boveda_ia()
    estado_b = boveda.estado()
    if estado_b["disponible"]:
        if estado_b["existe"] and not estado_b["desbloqueada"]:
            raise ErrorAPI("estado_invalido", 409, "Bóveda bloqueada", "Desbloqueá la bóveda antes de guardar claves.")
        if estado_b["existe"]:
            boveda.guardar_clave(proveedor, clave)
    return RespuestaGuardadoClaveIA(
        ok=True,
        prueba=ResultadoPrueba(proveedor=proveedor, ok=True, estado="listo", aviso="Clave verificada."),
    )


@router.post("/api/v1/ia/claves/{proveedor}/prueba", response_model=ResultadoPrueba)
def probar_clave_ia(proveedor: ProveedorId) -> ResultadoPrueba:
    if not deps.proveedor_valido(proveedor):
        raise ErrorAPI("validacion", 422, "Proveedor no soportado todavía", f"Proveedor '{proveedor}' sin adaptador.")
    pasarela = deps.crear_pasarela_ia(proveedor=proveedor)
    res = pasarela.probar(proveedor)
    if not res.ok:
        raise ErrorAPI(
            "clave_rechazada" if res.estado in ("clave_rechazada", "sin_clave") else "proveedor_no_disponible",
            400,
            "No se pudo validar la clave",
            res.aviso or "La prueba falló.",
        )
    return res


@router.delete("/api/v1/ia/claves/{proveedor}", status_code=204)
def borrar_clave_ia(proveedor: ProveedorId) -> Response:
    if deps.proveedor_valido(proveedor):
        deps.boveda_ia().quitar_clave(proveedor)
    return Response(status_code=204)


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
