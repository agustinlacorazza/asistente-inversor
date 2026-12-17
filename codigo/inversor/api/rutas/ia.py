"""Rutas `/api/v1/ia*` y `/api/v1/seguridad/pin*` (`16` §2.7 y §2.9)."""

from __future__ import annotations

import logging
import threading
import time
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Query, Response

from inversor.api import dependencias as deps
from inversor.api.errores import ErrorAPI
from inversor.api.esquemas.comunes import ProveedorId, a_momento
from inversor.api.esquemas.ia import (
    AgregadoTelemetria,
    CalidadIAMetricasAPI,
    ClaveEntrada,
    ConfigIAEntrada,
    ConfirmacionBorrado,
    DefinirPinEntrada,
    EstadoIAAPI,
    EstadoLocalAPI,
    EstadoPinAPI,
    EstimacionIAAPI,
    MigracionBoveda,
    ModelosProveedorResp,
    PreguntasBoveda,
    PrepararLocalPedido,
    ProveedorEntrada,
    ResultadoMigracionBoveda,
    RutasIAEntrada,
    VerificarPinEntrada,
)
from inversor.aplicacion.modelos_ia import (
    ErrorIA,
    ErrorLLM,
    EstadoProveedor,
    ModeloDisponible,
    ResultadoPrueba,
    TipoError,
)
from inversor.aplicacion.seguridad_pin import (
    BovedaNoLegible,
    DemasiadosIntentosSeguridad,
    PinIncorrecto,
)
from inversor.nucleo.errores import Conflicto, ErrorConfiguracion, ErrorSecretos

router = APIRouter(tags=["ia"])
log_ia = logging.getLogger("inversor.ia")


def _sincronizar_modelos_vivos(
    proveedor: ProveedorId,
    vivos_ids: list[str],
) -> tuple[str | None, str | None]:
    """Si `modelo_principal` no figura entre los modelos vivos, actualiza y persiste al más vigente."""
    if not vivos_ids:
        return None, None
    cfg = deps.cargar_ia_config()
    cfg_p = cfg.proveedores.get(proveedor)
    if cfg_p is None:
        return None, None
    actual = cfg_p.modelo_principal
    vivos_set = set(vivos_ids)
    eco_malo = bool(cfg_p.modelo_economico and cfg_p.modelo_economico not in vivos_set)
    principal_malo = not actual or actual not in vivos_set
    if not principal_malo and not eco_malo:
        return None, None

    elegido = actual
    anterior: str | None = None
    if principal_malo:
        candidato = deps.elegir_modelo_ia(
            proveedor,
            None,
            vivos_ids,
            preferidos_con_precio=deps.preferidos_con_precio_ia(cfg_p),
        )
        if candidato and candidato != actual:
            anterior = actual
            elegido = candidato
        else:
            principal_malo = False

    if not principal_malo and not eco_malo:
        return None, None

    import json

    ruta_usr = deps.carpeta_datos() / "ia_usuario.json"
    datos: dict = {}
    if ruta_usr.is_file():
        try:
            leido = json.loads(ruta_usr.read_text(encoding="utf-8-sig"))
            if isinstance(leido, dict):
                datos = leido
        except (OSError, ValueError):
            datos = {}
    provs = dict(datos.get("proveedores") or {})
    prov_act = dict(provs.get(proveedor) or {})
    if principal_malo and elegido:
        prov_act["modelo_principal"] = elegido
    if eco_malo:
        usa_eco = any(
            d.proveedor == proveedor and d.modelo == "economico" for r in cfg.rutas.values() for d in r.destinos
        )
        prov_act["modelo_economico"] = elegido if usa_eco else None
    provs[proveedor] = prov_act
    datos["proveedores"] = provs
    try:
        deps.guardar_ia_config(datos)
        if principal_malo and elegido:
            log_ia.info("Modelo principal de %s ajustado automáticamente: %s -> %s", proveedor, anterior, elegido)
            repo = deps.abrir_repositorio()
            try:
                repo.registrar_auditoria(
                    "ia.modelo_actualizado_auto",
                    proveedor,
                    {"anterior": anterior, "nuevo": elegido},
                )
            finally:
                repo.cerrar()
    except Exception as exc:
        log_ia.warning("No se pudo guardar ajuste automático de modelo en %s: %s", proveedor, exc)
        return None, None
    return (elegido if principal_malo else None), anterior


def _auto_ajustar_modelo_si_falta(proveedor: ProveedorId, res: ResultadoPrueba) -> ResultadoPrueba:
    """Si el modelo configurado no existe entre los disponibles en vivo, guarda el mejor real en ia_usuario.json."""
    if not getattr(res, "ok", False) or not getattr(res, "modelos_texto", None):
        return res
    elegido, _anterior = _sincronizar_modelos_vivos(proveedor, list(res.modelos_texto))
    if not elegido:
        return res
    aviso_nuevo = f"Conexión verificada. Modelo principal ajustado a {elegido}."
    if getattr(res, "aviso", None):
        aviso_nuevo = f"{res.aviso} {aviso_nuevo}"
    return res.model_copy(update={"aviso": aviso_nuevo})


_INTERVALO_PRUEBA_S = 10.0
_CERROJO_PRUEBA = threading.Lock()
_ULTIMA_PRUEBA: dict[str, float] = {}


def reiniciar_throttle_pruebas() -> None:
    """Limpia marcas temporales de throttle (solo para pruebas unitarias/API)."""
    with _CERROJO_PRUEBA:
        _ULTIMA_PRUEBA.clear()


def _verificar_throttle_prueba(proveedor: str) -> None:
    ahora = time.monotonic()
    with _CERROJO_PRUEBA:
        prev = _ULTIMA_PRUEBA.get(proveedor)
        if prev is not None and (ahora - prev) < _INTERVALO_PRUEBA_S:
            faltan = max(1, int(_INTERVALO_PRUEBA_S - (ahora - prev)) + 1)
            raise ErrorAPI(
                "demasiados_intentos",
                429,
                "Esperá unos segundos antes de volver a probar",
                f"Podés volver a probar {proveedor} en {faltan} s.",
                reintentar_en_s=faltan,
            )
        _ULTIMA_PRUEBA[proveedor] = ahora


def _gasto_mes_usd() -> Decimal:
    filas = deps.agregar_telemetria_ia(periodo="30d")
    total = Decimal("0")
    for f in filas:
        total += Decimal(str(f.get("costo_usd") or "0"))
    return total.quantize(Decimal("0.0001"))


def _construir_estado_ia() -> EstadoIAAPI:
    cfg = deps.cargar_ia_config()
    pas = deps.crear_pasarela_ia()
    bov = deps.migrador_boveda_vieja().estado_boveda()
    return EstadoIAAPI(
        proveedores=pas.estado(),
        rutas=cfg.rutas,
        respaldo_general=cfg.respaldo_general,
        respaldo_puede_gastar=cfg.respaldo_puede_gastar,
        tope_mensual_usd=cfg.tope_mensual_usd,
        gasto_mes_usd=_gasto_mes_usd(),
        boveda_vieja=bov,  # type: ignore[arg-type]
    )


@router.get("/api/v1/ia", response_model=EstadoIAAPI)
def estado_ia() -> EstadoIAAPI:
    return _construir_estado_ia()


@router.put("/api/v1/ia", response_model=EstadoIAAPI)
def actualizar_config_ia(pedido: ConfigIAEntrada) -> EstadoIAAPI:
    cfg = deps.cargar_ia_config()
    crudo = cfg.model_dump(mode="json")
    if pedido.respaldo_puede_gastar is not None:
        crudo["respaldo_puede_gastar"] = pedido.respaldo_puede_gastar
    if pedido.tope_mensual_usd is not None:
        crudo["tope_mensual_usd"] = str(pedido.tope_mensual_usd)
    if pedido.respaldo_general is not None:
        crudo["respaldo_general"] = [str(p) for p in pedido.respaldo_general]
    try:
        deps.guardar_ia_config(crudo)
    except Exception as exc:
        raise ErrorAPI("validacion", 422, "Configuración de IA inválida", str(exc)) from exc
    repo = deps.abrir_repositorio()
    try:
        repo.registrar_auditoria("ia.config_actualizada", "ia.json", {"tope_mensual_usd": crudo["tope_mensual_usd"]})
    finally:
        repo.cerrar()
    return _construir_estado_ia()


@router.put("/api/v1/ia/proveedores/{proveedor}", response_model=EstadoProveedor)
def configurar_proveedor(proveedor: ProveedorId, pedido: ProveedorEntrada) -> EstadoProveedor:
    if not deps.proveedor_valido(proveedor):
        raise ErrorAPI("no_encontrado", 404, "Proveedor no encontrado", f"Proveedor desconocido: {proveedor}.")

    cfg = deps.cargar_ia_config()
    crudo = cfg.model_dump(mode="json")
    p_dict = dict(crudo["proveedores"].get(proveedor) or {})

    if proveedor == "local":
        url_val = pedido.url_base or p_dict.get("url_base") or "http://127.0.0.1:11434/v1"
        try:
            url_val = deps.validar_url_local(url_val)
        except ValueError as exc:
            raise ErrorAPI(
                "validacion", 422, "URL local no permitida", str(exc), campos={"url_base": str(exc)}
            ) from exc
        p_dict["url_base"] = url_val
    elif proveedor == "openrouter":
        url_val = pedido.url_base or p_dict.get("url_base") or "https://openrouter.ai/api/v1"
        try:
            url_val = deps.validar_url_https_remota(url_val)
        except ValueError as exc:
            raise ErrorAPI("validacion", 422, "URL remota inválida", str(exc), campos={"url_base": str(exc)}) from exc
        p_dict["url_base"] = url_val
    else:
        if pedido.url_base is not None:
            raise ErrorAPI(
                "validacion",
                422,
                "Este proveedor no admite URL personalizada",
                f"El proveedor {proveedor} solo usa su punto oficial.",
                campos={"url_base": "No editable"},
            )
        p_dict["url_base"] = None

    p_dict["activo"] = bool(pedido.activo)
    p_dict["nivel"] = pedido.nivel.value if hasattr(pedido.nivel, "value") else str(pedido.nivel)
    p_dict["modelo_principal"] = pedido.modelo_principal
    p_dict["modelo_economico"] = pedido.modelo_economico
    if pedido.usar_gpu is not None:
        p_dict["usar_gpu"] = bool(pedido.usar_gpu)
    if pedido.contexto_tokens is not None:
        p_dict["contexto_tokens"] = int(pedido.contexto_tokens)

    crudo["proveedores"][proveedor] = p_dict
    try:
        deps.guardar_ia_config(crudo)
    except Exception as exc:
        raise ErrorAPI("validacion", 422, "Datos del proveedor inválidos", str(exc)) from exc

    repo = deps.abrir_repositorio()
    try:
        repo.registrar_auditoria(
            "ia.proveedor_actualizado",
            proveedor,
            {"activo": p_dict["activo"], "nivel": p_dict["nivel"]},
        )
    finally:
        repo.cerrar()

    estados = {e.proveedor: e for e in deps.crear_pasarela_ia().estado()}
    return estados[proveedor]


@router.get("/api/v1/ia/proveedores/{proveedor}/modelos", response_model=ModelosProveedorResp)
def listar_modelos_proveedor(proveedor: ProveedorId) -> ModelosProveedorResp:
    if not deps.proveedor_valido(proveedor):
        raise ErrorAPI("no_encontrado", 404, "Proveedor no encontrado", f"Proveedor desconocido: {proveedor}.")
    if not deps.sdk_instalado(proveedor):
        raise ErrorAPI(
            "proveedor_no_instalado",
            422,
            "Paquete faltante",
            f"Falta el paquete oficial para {proveedor}.",
        )
    cfg = deps.cargar_ia_config()
    cfg_p = cfg.proveedores[proveedor]
    almacen = deps.almacen_credenciales()
    clave, origen = almacen.resolver_clave_ia(proveedor)
    modelos_cat = [ModeloDisponible(id=mid, nombre=mid, capacidades=m.capacidades) for mid, m in cfg_p.modelos.items()]
    if proveedor != "local" and not clave and origen != "sesion_ant":
        return ModelosProveedorResp(proveedor=proveedor, modelos=modelos_cat, verificado_en_vivo=False)

    adaptador = deps.crear_adaptador_proveedor(proveedor, clave=clave, origen=origen, config=cfg)
    if adaptador is None:
        raise ErrorAPI("proveedor_no_instalado", 422, "Paquete faltante", f"Falta el SDK de {proveedor}.")
    try:
        vivos = adaptador.listar_modelos()
        vivos_ids = [m["id"] if isinstance(m, dict) else m.id for m in vivos]
        modelo_nuevo, modelo_prev = _sincronizar_modelos_vivos(proveedor, vivos_ids)
        return ModelosProveedorResp(
            proveedor=proveedor,
            modelos=vivos or modelos_cat,
            verificado_en_vivo=bool(vivos),
            modelo_actualizado=modelo_nuevo,
            modelo_anterior=modelo_prev,
        )
    except Exception as exc:
        err = adaptador.clasificar_error(exc)
        log_ia.warning(
            "IA: error al listar modelos de %s (%s, tipo=%s, http=%s): %s",
            proveedor,
            type(exc).__name__,
            err.tipo.value,
            err.http_estado,
            err.mensaje_publico,
        )
        if err.tipo == TipoError.CLAVE:
            raise ErrorAPI("clave_rechazada", 400, "Clave rechazada", err.mensaje_publico) from exc
        if modelos_cat:
            return ModelosProveedorResp(proveedor=proveedor, modelos=modelos_cat, verificado_en_vivo=False)
        raise ErrorAPI("proveedor_no_disponible", 503, "No se pudo consultar modelos", err.mensaje_publico) from exc


@router.put("/api/v1/ia/claves/{proveedor}", response_model=ResultadoPrueba)
def guardar_clave_ia(proveedor: ProveedorId, pedido: ClaveEntrada) -> ResultadoPrueba:
    if not deps.proveedor_valido(proveedor):
        raise ErrorAPI("no_encontrado", 404, "Proveedor no encontrado", f"Proveedor desconocido: {proveedor}.")
    if proveedor == "local":
        raise ErrorAPI(
            "validacion", 422, "El proveedor local no usa clave de API", "Configurá la URL local en su lugar."
        )

    clave = pedido.clave.get_secret_value()
    cfg = deps.cargar_ia_config()
    adaptador = deps.crear_adaptador_proveedor(proveedor, clave=clave, origen="almacen", config=cfg)
    if adaptador is None:
        raise ErrorAPI("proveedor_no_instalado", 422, "Paquete faltante", f"Falta el paquete de {proveedor}.")

    if pedido.probar:
        try:
            res: ResultadoPrueba = adaptador.probar_conexion()
        except Exception as exc:
            err = adaptador.clasificar_error(exc)
            log_ia.warning(
                "IA: fallo al validar clave de %s (%s, tipo=%s, http=%s): %s",
                proveedor,
                type(exc).__name__,
                err.tipo.value,
                err.http_estado,
                err.mensaje_publico,
            )
            if err.tipo == TipoError.CLAVE:
                raise ErrorAPI("clave_rechazada", 400, "La clave fue rechazada", err.mensaje_publico) from exc
            raise ErrorAPI("proveedor_no_disponible", 503, "No se pudo validar la clave", err.mensaje_publico) from exc
        res = _auto_ajustar_modelo_si_falta(proveedor, res)
    else:
        res = ResultadoPrueba(proveedor=proveedor, ok=True, estado="listo", genero=False)

    try:
        deps.almacen_credenciales().guardar_clave_ia(proveedor, clave)
    except (ErrorConfiguracion, ErrorSecretos) as exc:
        raise ErrorAPI("validacion", 422, "No se pudo guardar la clave", str(exc)) from exc

    repo = deps.abrir_repositorio()
    try:
        repo.registrar_auditoria("ia.clave_guardada", proveedor, {"probada": pedido.probar})
    finally:
        repo.cerrar()
    return res


@router.delete("/api/v1/ia/claves/{proveedor}", status_code=204)
def borrar_clave_ia(proveedor: ProveedorId) -> Response:
    if not deps.proveedor_valido(proveedor):
        raise ErrorAPI("no_encontrado", 404, "Proveedor no encontrado", f"Proveedor desconocido: {proveedor}.")
    deps.almacen_credenciales().borrar_clave_ia(proveedor)
    repo = deps.abrir_repositorio()
    try:
        repo.registrar_auditoria("ia.clave_borrada", proveedor, {})
    finally:
        repo.cerrar()
    return Response(status_code=204)


@router.post("/api/v1/ia/claves/{proveedor}/prueba", response_model=ResultadoPrueba)
def probar_conexion_ia(proveedor: ProveedorId) -> ResultadoPrueba:
    if not deps.proveedor_valido(proveedor):
        raise ErrorAPI("no_encontrado", 404, "Proveedor no encontrado", f"Proveedor desconocido: {proveedor}.")
    _verificar_throttle_prueba(proveedor)
    pasarela = deps.crear_pasarela_ia(proveedor=proveedor)
    res = pasarela.probar(proveedor, generar=False)
    res = _auto_ajustar_modelo_si_falta(proveedor, res)
    if not res.ok:
        log_ia.warning("IA: prueba de conexión fallida para %s (%s): %s", proveedor, res.estado, res.aviso)
    return res


@router.post("/api/v1/ia/proveedores/{proveedor}/prueba-generacion", response_model=ResultadoPrueba)
def probar_generacion_ia(proveedor: ProveedorId) -> ResultadoPrueba:
    if not deps.proveedor_valido(proveedor):
        raise ErrorAPI("no_encontrado", 404, "Proveedor no encontrado", f"Proveedor desconocido: {proveedor}.")
    _verificar_throttle_prueba(f"gen:{proveedor}")
    pasarela = deps.crear_pasarela_ia(proveedor=proveedor)
    res = pasarela.probar(proveedor, generar=True)
    if not res.ok:
        log_ia.warning("IA: prueba de generación fallida para %s (%s): %s", proveedor, res.estado, res.aviso)
    return res


@router.get("/api/v1/ia/local/estado", response_model=EstadoLocalAPI)
def estado_local_ia() -> EstadoLocalAPI:
    return EstadoLocalAPI.model_validate(deps.estado_ia_local())


@router.post("/api/v1/ia/local/preparar", response_model=EstadoLocalAPI)
def preparar_local_ia(pedido: PrepararLocalPedido) -> EstadoLocalAPI:
    try:
        datos = deps.preparar_ia_local(
            pedido.modelo,
            usar_gpu=pedido.usar_gpu,
            contexto_tokens=pedido.contexto_tokens,
            instalar_ollama_auto=pedido.instalar_ollama_auto,
        )
    except deps.OllamaNoInstaladoError as exc:
        raise ErrorAPI(
            "proveedor_no_instalado",
            409,
            "Falta instalar Ollama",
            str(exc),
        ) from exc
    except (ValueError, ErrorConfiguracion) as exc:
        raise ErrorAPI("validacion", 422, "Pedido de IA local inválido", str(exc)) from exc
    return EstadoLocalAPI.model_validate(datos)


@router.put("/api/v1/ia/rutas", response_model=EstadoIAAPI)
def actualizar_rutas_ia(pedido: RutasIAEntrada) -> EstadoIAAPI:
    cfg = deps.cargar_ia_config()
    crudo = cfg.model_dump(mode="json")
    if pedido.rutas is not None:
        crudo["rutas"] = {
            (k.value if hasattr(k, "value") else str(k)): v.model_dump(mode="json") for k, v in pedido.rutas.items()
        }
    if pedido.respaldo_general is not None:
        crudo["respaldo_general"] = [str(p) for p in pedido.respaldo_general]
    if pedido.respaldo_puede_gastar is not None:
        crudo["respaldo_puede_gastar"] = pedido.respaldo_puede_gastar
    try:
        deps.guardar_ia_config(crudo)
    except Exception as exc:
        raise ErrorAPI("validacion", 422, "Rutas de IA inválidas", str(exc)) from exc
    repo = deps.abrir_repositorio()
    try:
        repo.registrar_auditoria("ia.rutas_actualizadas", "ia.json", {})
    finally:
        repo.cerrar()
    return _construir_estado_ia()


@router.get("/api/v1/ia/telemetria", response_model=list[AgregadoTelemetria])
def telemetria_ia(
    periodo: Literal["24h", "30d"] = Query(default="24h"),
    proveedor: ProveedorId | None = Query(default=None),
) -> list[AgregadoTelemetria]:
    filas = deps.agregar_telemetria_ia(periodo=periodo, proveedor=proveedor)
    return [
        AgregadoTelemetria(
            proveedor=f["proveedor"],
            modelo=f["modelo"],
            pedidos=int(f["pedidos"]),
            exito=float(f["exito"]),
            latencia_p50_ms=f.get("latencia_p50_ms"),
            latencia_p95_ms=f.get("latencia_p95_ms"),
            errores_429=int(f.get("errores_429", 0)),
            errores_503_529=int(f.get("errores_503_529", 0)),
            respaldos=int(f.get("respaldos", 0)),
            tokens_entrada=int(f.get("tokens_entrada", 0)),
            tokens_salida=int(f.get("tokens_salida", 0)),
            costo_usd=Decimal(str(f.get("costo_usd") or "0")),
            cuota_usada=int(f.get("cuota_usada", 0)),
            cuota_limite=f.get("cuota_limite"),
        )
        for f in filas
    ]


@router.get("/api/v1/ia/estimacion", response_model=EstimacionIAAPI)
def obtener_estimacion_ia(
    corrida_id: int | None = Query(default=None, ge=1),
    proveedor: ProveedorId | None = Query(default=None),
    modelo: str | None = Query(default=None, max_length=120),
    reutilizar_analistas: bool = Query(default=False),
    forzar: bool = Query(default=False),
) -> EstimacionIAAPI:
    est = deps.estimar_tiempo_ia(
        corrida_id=corrida_id,
        proveedor=proveedor,
        modelo=modelo,
        reutilizar_analistas=reutilizar_analistas,
        forzar=forzar,
    )
    return EstimacionIAAPI(**est)


@router.get("/api/v1/ia/boveda-vieja/preguntas", response_model=PreguntasBoveda)
def preguntas_boveda_vieja() -> PreguntasBoveda:
    mig = deps.migrador_boveda_vieja()
    if mig.estado_boveda() == "no_hay":
        raise ErrorAPI("no_encontrado", 404, "No hay bóveda anterior", "No se encontró el archivo secrets/ia.bin.")
    try:
        pregs = mig.preguntas()
    except BovedaNoLegible as exc:
        raise ErrorAPI("boveda_no_legible", 409, "Bóveda ilegible", str(exc)) from exc
    return PreguntasBoveda(preguntas=(pregs[0], pregs[1]))


@router.post("/api/v1/ia/boveda-vieja/migracion", response_model=ResultadoMigracionBoveda)
def migrar_boveda_vieja(pedido: MigracionBoveda) -> ResultadoMigracionBoveda:
    mig = deps.migrador_boveda_vieja()
    try:
        res = mig.migrar(
            pin=pedido.pin.get_secret_value() if pedido.pin else None,
            respuestas=(
                (pedido.respuestas[0].get_secret_value(), pedido.respuestas[1].get_secret_value())
                if pedido.respuestas
                else None
            ),
        )
    except BovedaNoLegible as exc:
        raise ErrorAPI("boveda_no_legible", 409, "Bóveda ilegible", str(exc)) from exc
    except DemasiadosIntentosSeguridad as exc:
        raise ErrorAPI(
            "demasiados_intentos",
            429,
            "Demasiados intentos",
            str(exc),
            reintentar_en_s=exc.reintentar_en_s,
        ) from exc
    except PinIncorrecto as exc:
        raise ErrorAPI("pin_incorrecto", 401, "Datos incorrectos", str(exc)) from exc
    except Conflicto as exc:
        raise ErrorAPI("estado_invalido", 409, "Conflicto al migrar", str(exc)) from exc
    except ErrorConfiguracion as exc:
        raise ErrorAPI("validacion", 422, "Pedido de migración inválido", str(exc)) from exc
    return ResultadoMigracionBoveda(
        migradas=res["migradas"],
        falta_confirmar_borrado=bool(res["falta_confirmar_borrado"]),
    )


@router.post("/api/v1/ia/boveda-vieja/borrado", status_code=204)
def borrar_boveda_vieja(pedido: ConfirmacionBorrado) -> Response:
    try:
        deps.migrador_boveda_vieja().borrar_boveda(pedido.confirmacion)
    except ErrorConfiguracion as exc:
        raise ErrorAPI("confirmacion_requerida", 422, "Confirmación inválida", str(exc)) from exc
    return Response(status_code=204)


@router.get("/api/v1/seguridad/pin", response_model=EstadoPinAPI)
def estado_pin() -> EstadoPinAPI:
    est = deps.servicio_pin().estado()
    bloq = est.get("bloqueado_hasta")
    return EstadoPinAPI(
        configurado=bool(est["configurado"]),
        bloqueado_hasta=a_momento(bloq) if bloq else None,  # type: ignore[arg-type]
    )


@router.put("/api/v1/seguridad/pin", status_code=204)
def definir_pin(pedido: DefinirPinEntrada) -> Response:
    srv = deps.servicio_pin()
    try:
        srv.definir_pin(
            pedido.pin_actual.get_secret_value() if pedido.pin_actual else None,
            pedido.pin_nuevo.get_secret_value(),
        )
    except DemasiadosIntentosSeguridad as exc:
        raise ErrorAPI(
            "demasiados_intentos",
            429,
            "Demasiados intentos",
            str(exc),
            reintentar_en_s=exc.reintentar_en_s,
        ) from exc
    except PinIncorrecto as exc:
        raise ErrorAPI("pin_incorrecto", 401, "PIN actual incorrecto", str(exc)) from exc
    except Conflicto as exc:
        raise ErrorAPI("pin_requerido", 409, "Se requiere el PIN actual", str(exc)) from exc
    except ErrorConfiguracion as exc:
        raise ErrorAPI("validacion", 422, "PIN inválido", str(exc)) from exc
    return Response(status_code=204)


@router.post("/api/v1/seguridad/pin/verificar", status_code=204)
def verificar_pin(pedido: VerificarPinEntrada) -> Response:
    srv = deps.servicio_pin()
    try:
        srv.verificar_pin(pedido.pin.get_secret_value())
    except DemasiadosIntentosSeguridad as exc:
        raise ErrorAPI(
            "demasiados_intentos",
            429,
            "Demasiados intentos",
            str(exc),
            reintentar_en_s=exc.reintentar_en_s,
        ) from exc
    except PinIncorrecto as exc:
        raise ErrorAPI("pin_incorrecto", 401, "PIN incorrecto", str(exc)) from exc
    except (Conflicto, ErrorConfiguracion) as exc:
        raise ErrorAPI("estado_invalido", 409, "No hay PIN configurado", str(exc)) from exc
    return Response(status_code=204)


@router.post("/api/v1/seguridad/pin/olvido", status_code=204)
def olvido_pin(pedido: ConfirmacionBorrado) -> Response:
    try:
        deps.servicio_pin().olvido_pin(pedido.confirmacion)
    except ErrorConfiguracion as exc:
        raise ErrorAPI("confirmacion_requerida", 422, "Confirmación inválida", str(exc)) from exc
    return Response(status_code=204)


@router.get("/api/v1/ia/calidad", response_model=CalidadIAMetricasAPI)
def obtener_calidad_ia(meses: int = Query(default=3, ge=1, le=12)) -> CalidadIAMetricasAPI:
    repo = deps.abrir_repositorio()
    try:
        datos = deps.calidad_ia_metricas(repo, meses=meses)
        return CalidadIAMetricasAPI(**datos)
    finally:
        repo.cerrar()


__all__ = ["ErrorIA", "ErrorLLM", "reiniciar_throttle_pruebas", "router"]
