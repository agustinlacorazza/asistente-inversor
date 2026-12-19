"""Rutas `/api/v1/perfil`, `/api/v1/preferencias`, `/api/v1/sistema/*` y `/api/v1/auditoria`."""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from fastapi import APIRouter, Query, Request, Response

from inversor import __version__
from inversor.api import dependencias as deps
from inversor.api.errores import ErrorAPI
from inversor.api.esquemas.comunes import a_momento
from inversor.api.esquemas.sistema import (
    AuditoriaItemAPI,
    AvisoSaludDatosAPI,
    DiagnosticoAPI,
    FuenteSaludAPI,
    ListaAuditoriaAPI,
    ListaRegistrosAPI,
    PreferenciaPedido,
    PreferenciaResp,
    PreferenciasAPI,
    RegistroClienteEntrada,
    RegistroEntradaAPI,
    RespaldoCreadoAPI,
    SaludDatosAPI,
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


SUPERFICIES_IA = ("vision", "escenarios", "estudio", "consulta", "informe")
MOTORES_IA = ("gemini", "claude", "openai", "openrouter", "local")


def _validar_motor_por_superficie(valor: object) -> dict[str, str]:
    """`{superficie: proveedor}` con superficies y proveedores conocidos (nada se guarda a ciegas)."""
    error = ErrorAPI(
        "validacion",
        422,
        "Motor de IA no válido",
        "Indicá un motor conocido para cada pantalla (vision, escenarios, estudio, consulta, informe).",
        campos={"ia_motor_por_superficie": "valor no válido"},
    )
    if not isinstance(valor, dict):
        raise error
    for superficie, motor in valor.items():
        if superficie not in SUPERFICIES_IA or motor not in MOTORES_IA:
            raise error
    return dict(valor)


_ID_BROKER = re.compile(r"^[A-Za-z0-9_.-]{1,40}$")


def _validar_decidir_brokers(valor: object) -> object:
    """`"todos"` o una lista de ids de broker (la palabra se guarda tal cual: crece con el catálogo)."""
    error = ErrorAPI(
        "validacion",
        422,
        "Brokers no válidos",
        'Indicá "todos" o una lista de brokers del catálogo.',
        campos={"decidir_brokers": "valor no válido"},
    )
    if valor == "todos":
        return valor
    if not isinstance(valor, list) or len(valor) > 50:
        raise error
    if any(not isinstance(b, str) or not _ID_BROKER.match(b) for b in valor):
        raise error
    return list(dict.fromkeys(valor))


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
    if preferencia == "ia_motor_por_superficie":
        valor_guardar = _validar_motor_por_superficie(pedido.valor)
    if preferencia == "decidir_brokers":
        valor_guardar = _validar_decidir_brokers(pedido.valor)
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


def _normalizar_fuente_salud(raw: Any) -> FuenteSaludAPI:
    if not isinstance(raw, dict):
        nombre = str(raw)
        return FuenteSaludAPI(id=nombre.lower(), nombre=nombre, estado="pendiente")
    fid = str(raw.get("id") or raw.get("fuente") or raw.get("nombre") or "fuente").strip()
    nombre = str(raw.get("nombre") or raw.get("fuente") or fid)
    est_raw = str(raw.get("estado") or ("ok" if raw.get("ok", True) else "error")).lower()
    if est_raw in ("ok", "actualizada"):
        est: Any = "ok"
    elif est_raw in ("vieja", "desactualizada", "cache"):
        est = "vieja"
    elif est_raw in ("error", "fallida", "caida"):
        est = "error"
    else:
        est = "pendiente"
    ultimo = raw.get("ultimo_dato") or raw.get("fecha") or raw.get("fecha_dato")
    texto = raw.get("texto") or raw.get("detalle") or raw.get("error")
    return FuenteSaludAPI(
        id=fid,
        nombre=nombre,
        ultimo_dato=str(ultimo) if ultimo else None,
        estado=est,
        texto=str(texto)[:220] if texto else None,
    )


def _parsear_aviso_salud(raw: Any, nivel_defecto: str = "cautela") -> AvisoSaludDatosAPI:
    if isinstance(raw, dict):
        return AvisoSaludDatosAPI(
            instrumento=str(raw["instrumento"]) if raw.get("instrumento") else None,
            texto=str(raw.get("texto") or raw.get("mensaje") or ""),
            nivel=raw.get("nivel") if raw.get("nivel") in ("info", "cautela", "negativo") else nivel_defecto,  # type: ignore[arg-type]
        )
    txt = str(raw)
    instrumento: str | None = None
    if ":" in txt:
        pref = txt.split(":", 1)[0].strip()
        if 2 <= len(pref) <= 12 and " " not in pref:
            instrumento = pref
    return AvisoSaludDatosAPI(instrumento=instrumento, texto=txt, nivel=nivel_defecto)  # type: ignore[arg-type]


@router.get("/api/v1/salud/datos", response_model=SaludDatosAPI)
def obtener_salud_datos() -> SaludDatosAPI:
    """Resumen compacto de frescura, fuentes y avisos de calidad (`B` §1.3.2 y §5.1)."""
    repo = deps.abrir_repositorio()
    try:
        corrida = repo.ultima_corrida()
        foto_fuentes, fecha_foto = repo.leer_foto("fuentes")
        if not foto_fuentes:
            reciente = repo.salud_fuentes_reciente(limite=20)
            vistos: dict[str, dict[str, Any]] = {}
            for r in reciente:
                fid = str(r.get("fuente") or "")
                if fid and fid not in vistos:
                    vistos[fid] = {
                        "id": fid,
                        "nombre": fid,
                        "estado": "ok" if r.get("ok") else "error",
                        "ultimo_dato": r.get("momento"),
                        "texto": r.get("detalle"),
                    }
            foto_fuentes = list(vistos.values())
    finally:
        repo.cerrar()

    fuentes_api = [_normalizar_fuente_salud(f) for f in (foto_fuentes or ())]
    if corrida is None:
        return SaludDatosAPI(
            estado="con_avisos",
            fecha_datos=str(fecha_foto) if fecha_foto else None,
            fuentes=fuentes_api,
            avisos=[],
        )

    fecha_datos = str(corrida.get("fecha") or fecha_foto or "") or None
    criticos_raw = list(corrida.get("criticos") or ())
    avisos_raw = list(corrida.get("avisos") or ())
    avisos_api = [_parsear_aviso_salud(c, "negativo") for c in criticos_raw] + [
        _parsear_aviso_salud(a, "cautela") for a in avisos_raw
    ]

    sin_ccl = corrida.get("ccl") is None
    sin_bonos = len(corrida.get("bonos") or ()) == 0
    corrida_fallida = str(corrida.get("estado") or "").lower() == "fallida"
    if criticos_raw or corrida_fallida or (sin_ccl and sin_bonos):
        estado: Any = "critico"
    elif avisos_api or any(f.estado != "ok" for f in fuentes_api):
        estado = "con_avisos"
    else:
        estado = "al_dia"

    return SaludDatosAPI(
        estado=estado,
        fecha_datos=fecha_datos,
        fuentes=fuentes_api,
        avisos=avisos_api,
    )
