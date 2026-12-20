"""Único punto de la capa API que conecta adaptadores con la aplicación."""

import json
import logging
import os
import sys
from pathlib import Path

from inversor.adaptadores.actualizaciones.velopack_adaptador import (
    AdaptadorVelopack,
    cargar_config_actualizaciones,
    limpiar_claves_windows,
)
from inversor.adaptadores.archivos import guardar_archivos
from inversor.adaptadores.base import (
    RepositorioSQLite,
    ahora,
    analisis_repo,
    aprobaciones_repo,
    auditoria,
    cartera_repo,
    comisiones_repo,
    consultas_repo,
    observatorio_repo,
    respaldos,
)
from inversor.adaptadores.fuentes import actualizar, chequeos
from inversor.adaptadores.fuentes import tarifarios as fuentes_tarifarios
from inversor.adaptadores.fuentes.calidad import evaluar_calidad_noticias
from inversor.adaptadores.fuentes.http import ClienteHttp
from inversor.adaptadores.fuentes.noticias import sondeo as sondeo_noticias
from inversor.adaptadores.fuentes.noticias.adaptador import DescargadorNoticias
from inversor.adaptadores.fuentes.noticias.urls import host_de_url, validar_url_publica_https
from inversor.adaptadores.ia import (
    GESTOR_LOCAL,
    ErrorIA,
    OllamaNoInstaladoError,
    PasarelaLegada,
    agregar_telemetria_periodo,
    construir_pasarela,
    crear_adaptador_proveedor,
    elegir_modelo_disponible,
    sdk_instalado,
    sin_seguimiento,
)
from inversor.adaptadores.ia.pasarela.telemetria import gasto_mes_actual_usd
from inversor.adaptadores.ia.proveedores import validar_url_https_remota, validar_url_local
from inversor.adaptadores.secretos import boveda as secretos_boveda
from inversor.adaptadores.secretos.almacen_windows import AlmacenCredenciales, verificar_backend_windows
from inversor.adaptadores.secretos.boveda import (
    CANTIDAD_PREGUNTAS,
    MIN_CONTRASENA,
    BovedaBloqueada,
    ClaveIncorrecta,
    ErrorSecretos,
)
from inversor.aplicacion import (
    analisis_ia,
    aprobacion_decision,
    consulta_ia,
    corrida_mensual,
    cuaderno_estudio,
    estimacion_ia,
    estudio_economico,
    lectura_observatorio,
)
from inversor.aplicacion import cartera as app_cartera
from inversor.aplicacion import contexto_decision as app_contexto_decision
from inversor.aplicacion import observatorio as app_observatorio
from inversor.aplicacion import ordenes as app_ordenes
from inversor.aplicacion import planes as app_planes
from inversor.aplicacion import renta_fija as app_renta_fija
from inversor.aplicacion import seguimiento as app_seguimiento
from inversor.aplicacion import tarifarios as app_tarifarios
from inversor.aplicacion.actualizaciones import ServicioActualizaciones, registrar_actualizacion_si_corresponde
from inversor.aplicacion.seguridad_pin import MigradorBovedaVieja, ServicioPIN
from inversor.config.carga import (
    cargar_agenda,
    cargar_ejes,
    cargar_fuentes_noticias,
    cargar_observatorio,
    config,
    guardar_ia_usuario,
    ia_config,
    migrar_perfil_ia_si_aplica,
)
from inversor.config.carga import perfil as cargar_perfil
from inversor.config.modelos_ia import Destino, Nivel, buscar_modelo_config
from inversor.nucleo import rutas
from inversor.nucleo.fechas import hoy as hoy_actual


def abrir_repositorio(ruta=None):
    return RepositorioSQLite.abrir(ruta)


def verificar_base():
    RepositorioSQLite.abrir().cerrar()


def ahora_iso():
    return ahora()


CLASES_IA = ("gemini", "claude", "openai", "openrouter", "local")


def corrida_mensual_adaptadores():
    return {
        "actualizar_fuentes": actualizar,
        "chequeos_datos": chequeos,
        "sin_seguimiento": sin_seguimiento,
        "guardar_informe": guardar_archivos,
        "ahora_fn": ahora,
        "ingestar_noticias_fn": _ingestar_noticias_en_corrida,
        "actualizar_tarifas_fn": _actualizar_tarifas_en_corrida,
        "preparar_dossier_fn": _preparar_dossiers_de_corrida,
        "evaluar_seguimiento_fn": _evaluar_seguimiento_de_corrida,
        "evaluar_pendientes_fn": _evaluar_pendientes_de_corrida,
    }


def cargar_ia_config():
    migrar_perfil_ia_si_aplica()
    return ia_config()


def guardar_ia_config(datos: dict):
    return guardar_ia_usuario(datos)


def preferidos_con_precio_ia(cfg_p) -> set[str] | None:
    if cfg_p is None or cfg_p.nivel != Nivel.PAGO:
        return None
    con_precio = {mid for mid, mcfg in cfg_p.modelos.items() if mcfg.precios.get(Nivel.PAGO) is not None}
    return con_precio or None


def tiene_precio_modelo_ia(cfg_p, modelo_id: str | None) -> bool:
    if cfg_p is None or not modelo_id:
        return False
    mcfg = buscar_modelo_config(cfg_p.modelos, modelo_id)
    return bool(mcfg and mcfg.precios.get(cfg_p.nivel) is not None)


def _persistir_modelo_actualizado(proveedor: str, anterior: str, nuevo: str) -> None:
    """Persiste un cambio automático de modelo en `ia_usuario.json` y deja constancia en auditoría."""
    ruta_usr = rutas.DATOS / "ia_usuario.json"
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
    prov_act["modelo_principal"] = nuevo
    provs[proveedor] = prov_act
    datos["proveedores"] = provs
    guardar_ia_config(datos)
    logging.getLogger("inversor.ia").info(
        "IA: modelo principal de %s actualizado automáticamente: %s -> %s",
        proveedor,
        anterior,
        nuevo,
    )
    repo = abrir_repositorio()
    try:
        repo.registrar_auditoria(
            "ia.modelo_actualizado_auto",
            proveedor,
            {"anterior": anterior, "nuevo": nuevo},
        )
    finally:
        repo.cerrar()


def _guardar_preferencias_local_usuario(campos: dict) -> None:
    ruta_usr = rutas.DATOS / "ia_usuario.json"
    datos: dict = {}
    if ruta_usr.is_file():
        try:
            leido = json.loads(ruta_usr.read_text(encoding="utf-8-sig"))
            if isinstance(leido, dict):
                datos = leido
        except (OSError, ValueError):
            datos = {}
    provs = dict(datos.get("proveedores") or {})
    prov_act = dict(provs.get("local") or {})
    for k in ("activo", "nivel", "modelo_principal", "url_base", "usar_gpu", "contexto_tokens"):
        if k in campos:
            prov_act[k] = campos[k]
    provs["local"] = prov_act
    datos["proveedores"] = provs
    guardar_ia_config(datos)


def _auditar_evento_local(evento: str, detalle: dict) -> None:
    repo = abrir_repositorio()
    try:
        repo.registrar_auditoria(evento, "local", detalle)
    finally:
        repo.cerrar()


def consultas_decidir(repo, *, corrida_id: int | None = None, proveedor: str | None = None) -> dict | None:
    if corrida_id is None:
        ultima = repo.ultima_corrida()
        if not ultima:
            return None
        corrida_id = int(ultima["corrida"])
    corrida = repo.leer_corrida(corrida_id)
    if not corrida:
        return None
    datos = dict(corrida)
    chips = consulta_ia.resolver_chips(datos)
    cfg = cargar_ia_config()
    from inversor.nucleo.fechas import ahora_utc

    gastado = gasto_mes_actual_usd(abrir_repositorio, ahora_utc())
    try:
        pas = crear_pasarela_ia(proveedor, preparar_local=False)
    except Exception:
        pas = None
    est = consulta_ia.estimar_consulta(pas, cfg, gastado, proveedor=proveedor)
    consultas = consultas_repo.listar_consultas(repo.conexion, corrida_id)
    return {
        "corrida_id": corrida_id,
        "chips": chips,
        "estimacion": est,
        "consultas": consultas,
    }


def ejecutar_consulta_ia_trabajo(repo, ctx) -> dict:
    opts = dict(getattr(ctx, "opts", {}) or {})
    prov = opts.get("proveedor")
    pas = crear_pasarela_ia(prov, permitir_respaldo_externo=bool(opts.get("permitir_respaldo_externo")))

    def _paso_cb(paso: str, estado: str, texto: str | None = None) -> None:
        ctx.paso(paso, estado, espera=texto or paso)

    def _prop_cb(prop_id: int, estado: str) -> None:
        ctx.gestor_propuesta_lista(prop_id, estado) if hasattr(ctx, "gestor_propuesta_lista") else None

    return consulta_ia.consultar(
        repo,
        pas,
        corrida_id=int(opts["corrida_id"]),
        analisis_version=opts.get("analisis_version"),
        chip=opts.get("chip"),
        pregunta_saneada=str(opts["pregunta_saneada"]),
        consulta_id=opts.get("consulta_id"),
        paso_cb=_paso_cb,
        cancelado_cb=ctx.cancelado,
    )


def ejecutar_lectura_observatorio_trabajo(repo, ctx) -> dict:
    """Trabajo `lectura_observatorio`: solo lectores, pensador y crítico con el motor elegido."""
    opts = dict(getattr(ctx, "opts", {}) or {})
    corrida_id = int(opts["corrida_id"])
    corrida = repo.leer_corrida(corrida_id)
    if not corrida:
        raise ValueError(f"No existe la corrida #{corrida_id}.")
    prov = opts.get("proveedor")
    pas = crear_pasarela_ia(
        proveedor=prov,
        cancelado_fn=ctx.cancelado,
        trabajo_id=ctx.trabajo_id,
        permitir_respaldo_externo=bool(opts.get("permitir_respaldo_externo")),
    )

    def _emitir(paso: str, texto: str) -> None:
        ctx.detalle(paso, texto)

    res = lectura_observatorio.rehacer_lectura(
        repo,
        corrida_id,
        dict(corrida),
        cargar_perfil(),
        pas,
        repo_obs=observatorio_repo,
        preparar_dossier_fn=_preparar_dossiers_de_corrida,
        proveedor=prov,
        trabajo_id=ctx.trabajo_id,
        forzar=bool(opts.get("forzar", True)),
        emitir=_emitir,
        cancelado=ctx.cancelado,
    )
    if res["estado"] in ("fallida", "no_disponible"):
        raise ValueError(res.get("motivo") or "No se pudo rehacer la lectura del Observatorio.")
    return {"analisis_version": res.get("analisis_version")}


def ejecutar_estudio_trabajo(repo, ctx) -> dict:
    """Trabajo `estudio_economico`: cuaderno de datos, ocho módulos, jefe y comité con el motor elegido."""
    opts = dict(getattr(ctx, "opts", {}) or {})
    prov = opts.get("proveedor")
    pas = crear_pasarela_ia(
        proveedor=prov,
        cancelado_fn=ctx.cancelado,
        trabajo_id=ctx.trabajo_id,
        permitir_respaldo_externo=bool(opts.get("permitir_respaldo_externo")),
    )
    hoy_ = hoy_actual()
    cuaderno = cuaderno_estudio.construir_cuaderno(repo, hoy_)
    anterior = repo.leer_estudio_vigente()

    def _emitir(**kw) -> None:
        ctx.detalle("estudio", str(kw.get("detalle") or ""))

    estudio = estudio_economico.hacer_estudio(
        cuaderno,
        pas,
        hoy=hoy_,
        estudio_anterior=anterior["contenido"] if anterior else None,
        emitir=_emitir,
        cancelado=ctx.cancelado,
    )
    if estudio["estado"] in ("no_disponible", "cancelado"):
        raise ValueError(estudio.get("motivo") or "El estudio no se completó.")
    estudio_id = repo.guardar_estudio(estudio)
    if estudio["estado"] == "fallido":
        raise ValueError(estudio.get("motivo") or "No se pudo completar el estudio.")
    return {"estudio_id": estudio_id}


def calidad_ia_metricas(repo, *, meses: int = 3) -> dict:
    import calendar
    from decimal import Decimal

    from inversor.nucleo.fechas import ahora_ba, ahora_utc

    cfg = cargar_ia_config()
    crudo = consultas_repo.agregar_metricas_ia_ventana(repo.conexion, meses=meses, ahora_utc=ahora_utc())
    gastado_mes: Decimal = crudo["gastado_mes"]
    tope = Decimal(str(cfg.tope_mensual_usd))
    hoy_loc = ahora_ba()
    dias_transc = max(1, int(hoy_loc.day))
    dias_tot = calendar.monthrange(int(hoy_loc.year), int(hoy_loc.month))[1]
    dias_rest = max(0, dias_tot - int(hoy_loc.day))
    proy = gastado_mes + (gastado_mes / Decimal(dias_transc)) * Decimal(dias_rest)

    agrupado: dict[tuple[str, str, str], dict] = {}
    for row in crudo["llamadas"]:
        clave = (row["proveedor"], row["modelo"], row["rol"])
        bucket = agrupado.get(clave)
        if bucket is None:
            prov_cfg = cfg.proveedores.get(row["proveedor"])
            mod_cfg = buscar_modelo_config(prov_cfg.modelos, row["modelo"]) if prov_cfg else None
            tiene_precio = False
            if row["proveedor"] != "local" and mod_cfg is not None:
                try:
                    niv_enum = Nivel(row["nivel"])
                    tiene_precio = mod_cfg.precios.get(niv_enum) is not None
                except ValueError:
                    tiene_precio = False
            bucket = {
                "proveedor": row["proveedor"],
                "modelo": row["modelo"],
                "rol": row["rol"],
                "llamadas": 0,
                "tokens_entrada": 0,
                "tokens_salida": 0,
                "respaldos": 0,
                "errores_esquema": 0,
                "costo_acc": Decimal("0"),
                "tiene_precio": tiene_precio,
            }
            agrupado[clave] = bucket
        bucket["llamadas"] += 1
        bucket["tokens_entrada"] += int(row["tokens_entrada"])
        bucket["tokens_salida"] += int(row["tokens_salida"])
        if row["es_respaldo"]:
            bucket["respaldos"] += 1
        if row["estado"] in ("esquema_invalido", "error_esquema", "error_formato"):
            bucket["errores_esquema"] += 1
        if bucket["tiene_precio"]:
            bucket["costo_acc"] += Decimal(str(row["costo_usd"]))

    filas_pr = []
    for _k, b in sorted(agrupado.items()):
        tot_ll = max(1, b["llamadas"])
        filas_pr.append(
            {
                "proveedor": b["proveedor"],
                "modelo": b["modelo"],
                "rol": b["rol"],
                "llamadas": b["llamadas"],
                "tokens_entrada": b["tokens_entrada"],
                "tokens_salida": b["tokens_salida"],
                "costo_usd": f"{float(b['costo_acc']):.6f}" if b["tiene_precio"] else None,
                "tasa_respaldo_pct": round(b["respaldos"] * 100.0 / tot_ll, 1),
                "tasa_esquema_invalido_pct": round(b["errores_esquema"] * 100.0 / tot_ll, 1),
            }
        )

    por_analisis = crudo["analisis"]
    alerta_sr = False
    if por_analisis:
        ult = por_analisis[0]
        if ult["total_propuestas"] > 0 and (ult["sin_respaldo"] / ult["total_propuestas"]) > 0.30:
            alerta_sr = True

    return {
        "meses": int(meses),
        "gastado_mes_usd": f"{float(gastado_mes):.4f}",
        "tope_mensual_usd": f"{float(tope):.2f}",
        "proyeccion_fin_mes_usd": f"{float(proy):.4f}",
        "tope_agotado": gastado_mes >= tope,
        "por_proveedor_rol": filas_pr,
        "por_analisis": por_analisis,
        "alerta_sin_respaldo": alerta_sr,
    }


def resumen_topes_ordenes(repo) -> dict:
    return app_ordenes.resumen_topes_mensuales(repo)


def listar_lotes_ordenes(repo, *, limite: int = 20) -> list[dict]:
    return repo.listar_lotes_ordenes(limite=limite)


def obtener_lote_ordenes(repo, lote_id: int) -> dict | None:
    return repo.leer_lote_ordenes(lote_id)


def crear_lote_ordenes_manual(repo, *, aprobacion_id: int, broker: str | None = None, entorno: str = "manual") -> dict:
    return app_ordenes.crear_lote_manual(repo, aprobacion_id=aprobacion_id, broker=broker, entorno=entorno)


def editar_precio_orden_manual(repo, orden_id: int, *, precio_limite: str) -> dict:
    return app_ordenes.actualizar_precio_borrador(repo, orden_id, precio_limite=precio_limite)


def ejecutar_orden_manual(repo, orden_id: int, *, cantidad: int, precio: str) -> dict:
    return app_ordenes.ejecutar_orden_manual(repo, orden_id, cantidad=cantidad, precio=precio)


def cancelar_orden_manual(repo, orden_id: int, *, motivo: str = "") -> dict:
    return app_ordenes.cancelar_orden(repo, orden_id, motivo=motivo)


_PERFIL_HW_CACHE: str | None = None


def perfil_hardware_local_rapido(*, forzar: bool = False) -> str:
    """Detecta perfil de hardware local (`gpu_alta`/`gpu_media`/`cpu_estandar`) con caché en memoria."""
    global _PERFIL_HW_CACHE
    if _PERFIL_HW_CACHE is not None and not forzar:
        return _PERFIL_HW_CACHE
    try:
        from inversor.adaptadores.ia.local_gestor import (
            clasificar_perfil_hardware,
            detectar_equipo,
            detectar_gpu_nvidia,
        )

        gpu = detectar_gpu_nvidia()
        equipo = detectar_equipo()
        perfil_hw, _, _, _ = clasificar_perfil_hardware(gpu, equipo)
    except Exception:
        perfil_hw = "gpu_alta"
    _PERFIL_HW_CACHE = perfil_hw
    return perfil_hw


def estado_ia_local() -> dict:
    """Detecta hardware GPU NVIDIA, Ollama instalado/activo, modelos locales y actualizaciones gratuitas."""
    cfg = cargar_ia_config()
    return GESTOR_LOCAL.estado(cfg.proveedores["local"])


def preparar_ia_local(
    modelo: str,
    *,
    usar_gpu: bool = True,
    contexto_tokens: int | None = None,
    instalar_ollama_auto: bool = True,
) -> dict:
    """Activa un modelo local ya instalado o inicia instalación/descarga automática con GPU/CPU."""
    cfg = cargar_ia_config()
    return GESTOR_LOCAL.preparar(
        modelo,
        cfg_local=cfg.proveedores["local"],
        usar_gpu=usar_gpu,
        contexto_tokens=contexto_tokens,
        instalar_ollama_auto=instalar_ollama_auto,
        guardar_cb=_guardar_preferencias_local_usuario,
        auditar_cb=_auditar_evento_local,
    )


def servicio_pin() -> ServicioPIN:
    return ServicioPIN(almacen=almacen_credenciales(), repo_factory=abrir_repositorio)


def migrador_boveda_vieja() -> MigradorBovedaVieja:
    return MigradorBovedaVieja(boveda=boveda_ia(), almacen=almacen_credenciales(), repo_factory=abrir_repositorio)


def crear_pasarela_ia(
    proveedor=None,
    cliente=None,
    *,
    on_aviso=None,
    cancelado_fn=None,
    trabajo_id=None,
    permitir_respaldo_externo: bool = False,
    preparar_local: bool = True,
):
    if cliente is not None:
        return PasarelaLegada(cargar_perfil()["ia"], proveedor=proveedor, cliente=cliente)
    cfg = cargar_ia_config()
    if proveedor and proveedor in cfg.proveedores:
        cfg_copia = cfg.model_copy(deep=True)
        cfg_copia.proveedores[proveedor].activo = True  # type: ignore[index]
        aislar_local = proveedor == "local" and not permitir_respaldo_externo
        for ruta in cfg_copia.rutas.values():
            dest_prov = next((d for d in ruta.destinos if d.proveedor == proveedor), None)
            modelo_pref = dest_prov.modelo if dest_prov is not None else "principal"
            if aislar_local:
                ruta.destinos = [Destino(proveedor="local", modelo=modelo_pref)]
                ruta.requiere = [r for r in ruta.requiere if r != "busqueda_web"]
            else:
                resto = [d for d in ruta.destinos if d.proveedor != proveedor]
                ruta.destinos = [Destino(proveedor=proveedor, modelo=modelo_pref), *resto]
        if aislar_local:
            cfg_copia.respaldo_general = ["local"]
            cfg_copia.max_espera_turno_s = max(float(cfg_copia.max_espera_turno_s), 600.0)
        else:
            cfg_copia.respaldo_general = [proveedor, *[p for p in cfg_copia.respaldo_general if p != proveedor]]
        if proveedor == "local" and preparar_local:
            GESTOR_LOCAL.asegurar_modelo_para_corrida(
                cfg_copia.proveedores["local"],
                guardar_cb=_guardar_preferencias_local_usuario,
            )
        cfg = cfg_copia
    perfil_hw_loc = perfil_hardware_local_rapido() if (proveedor == "local" or "local" in cfg.proveedores) else None
    return construir_pasarela(
        cfg,
        almacen_credenciales(),
        abrir_repositorio,
        on_aviso=on_aviso,
        cancelado_fn=cancelado_fn,
        trabajo_id=trabajo_id,
        on_modelo_actualizado=_persistir_modelo_actualizado,
        perfil_hw_local=perfil_hw_loc,
    )


def estimar_tiempo_ia(
    *,
    corrida_id: int | None = None,
    proveedor: str | None = None,
    modelo: str | None = None,
    reutilizar_analistas: bool = False,
    forzar: bool = False,
) -> dict:
    """Calcula banda pre-corrida P50/P85 y etapas ordenadas desde SQLite y perfil de hardware."""
    cfg = cargar_ia_config()
    prov_id = str(proveedor or "gemini")
    if prov_id not in cfg.proveedores:
        prov_id = "gemini" if "gemini" in cfg.proveedores else next(iter(cfg.proveedores))
    cfg_p = cfg.proveedores[prov_id]  # type: ignore[index]
    modelo_id = str(modelo or cfg_p.modelo_principal or prov_id)
    perfil_hw = perfil_hardware_local_rapido() if prov_id == "local" else "nube"
    repo = abrir_repositorio()
    try:
        est = estimacion_ia.estimar_analisis_ia(
            repo,
            repo_obs=observatorio_repo,
            corrida_id=corrida_id,
            proveedor=prov_id,
            modelo=modelo_id,
            perfil_hw=perfil_hw,
            reutilizar_analistas=reutilizar_analistas,
            forzar=forzar,
        )
        return estimacion_ia.serializar_estimacion(est)
    finally:
        repo.cerrar()


def correr_analisis_ia(
    repo,
    corrida_id,
    datos,
    *,
    trabajo_id=None,
    proveedor=None,
    cliente=None,
    reutilizar_analistas=False,
    forzar=False,
    log=print,
    avisar=None,
    cancelado=None,
):
    pasarela = crear_pasarela_ia(
        proveedor=proveedor,
        cliente=cliente,
        cancelado_fn=cancelado,
        trabajo_id=trabajo_id,
    )
    prov_ef = proveedor or getattr(pasarela, "proveedor_id", None) or cargar_perfil()["ia"].get("proveedor")
    perfil_hw = perfil_hardware_local_rapido() if prov_ef == "local" and cliente is None else "nube"
    return analisis_ia.ejecutar(
        repo,
        corrida_id,
        datos,
        cargar_perfil(),
        pasarela,
        trabajo_id=trabajo_id,
        proveedor=proveedor,
        reutilizar_analistas=reutilizar_analistas,
        forzar=forzar,
        log=log,
        avisar=avisar,
        cancelado=cancelado,
        sin_seguimiento=sin_seguimiento,
        repo_obs=observatorio_repo,
        preparar_dossier_fn=_preparar_dossiers_de_corrida,
        perfil_hw=perfil_hw,
    )


def correr_mensual(
    repo,
    ia=False,
    actualizar_datos=True,
    log=print,
    cliente=None,
    guardar=True,
    proveedor=None,
    *,
    avisar=None,
    cancelado=None,
):
    datos = corrida_mensual.mensual(
        repo,
        ia=False,
        actualizar=actualizar_datos,
        log=log,
        cliente=None,
        guardar=guardar,
        proveedor=None,
        avisar=avisar,
        cancelado=cancelado,
        **corrida_mensual_adaptadores(),
    )
    if ia and guardar and datos.get("corrida") and datos.get("recomendacion", {}).get("filas"):
        datos["analisis_ia"] = correr_analisis_ia(
            repo,
            datos["corrida"],
            datos,
            proveedor=proveedor,
            cliente=cliente,
            log=log,
            avisar=avisar,
            cancelado=cancelado,
        )
    return datos


def actualizar_fuentes_ahora(repo, log=print, completo=False):
    return actualizar(repo, config("universo"), config("bonos"), hoy_actual(), log=log, completo=completo)


def proveedor_valido(nombre):
    return isinstance(nombre, str) and nombre in CLASES_IA


def estado_ia(ia_cfg=None):
    _ = ia_cfg
    pas = crear_pasarela_ia()
    estados = pas.estado()
    bov = boveda_ia()
    bov_est = bov.estado()
    en_boveda = set(bov.obtener().keys()) if bov_est.get("desbloqueada") else set()
    opciones = []
    for e in estados:
        tiene_bov = e.proveedor in en_boveda and bool(bov_est.get("desbloqueada"))
        origen = (
            "guardada"
            if (e.origen_clave == "almacen" or tiene_bov)
            else ("sesion" if e.origen_clave == "sesion_ant" else e.origen_clave)
        )
        listo = e.estado == "listo" or tiene_bov or (e.proveedor != "local" and e.origen_clave is not None)
        opciones.append(
            {
                "id": e.proveedor,
                "listo": listo,
                "modelo": e.modelo_principal or "",
                "origen": origen,
                "aviso": "Listo" if listo else e.texto,
                "estado": "listo" if listo else e.estado,
                "nombre": e.proveedor.capitalize(),
            }
        )
    return {
        "proveedor": next((o["id"] for o in opciones if o["listo"]), "claude"),
        "opciones": opciones,
        "boveda": {
            "existe": bool(bov_est.get("existe")),
            "desbloqueada": bool(bov_est.get("desbloqueada")),
            "disponible": bool(bov_est.get("disponible")),
            "tiene_recuperacion": bool(bov_est.get("tiene_recuperacion")),
        },
    }


def probar_ia(proveedor, clave, ia_cfg=None):
    _ = ia_cfg
    cfg = cargar_ia_config()
    if not clave:
        activa, origen = almacen_credenciales().resolver_clave_ia(proveedor)
        if not activa:
            raise ValueError("Ingresa tu clave de API.")
        clave_usar, origen_usar = activa, origen
    else:
        clave_usar, origen_usar = clave, "almacen"
    adaptador = crear_adaptador_proveedor(proveedor, clave=clave_usar, origen=origen_usar, config=cfg)
    if adaptador is None:
        raise ErrorIA(f"Falta el paquete de {proveedor}.", codigo="proveedor_no_instalado")
    try:
        res = adaptador.probar_conexion()
        return {"ok": res.ok, "aviso": res.aviso or "", "modelos": res.modelos_texto, "estado": res.estado}
    except Exception as exc:
        err = adaptador.clasificar_error(exc)
        raise ErrorIA(err.mensaje_publico, codigo=str(err.tipo.value)) from exc


def agregar_telemetria_ia(periodo: str = "24h", proveedor: str | None = None):
    filas = agregar_telemetria_periodo(abrir_repositorio, periodo=periodo)
    if proveedor is not None:
        return [f for f in filas if f.get("proveedor") == proveedor]
    return filas


def elegir_modelo_ia(
    proveedor: str,
    modelo_actual: str | None,
    disponibles: list[str],
    *,
    preferidos_con_precio: set[str] | None = None,
) -> str | None:
    return elegir_modelo_disponible(
        proveedor,
        modelo_actual,
        disponibles,
        preferidos_con_precio=preferidos_con_precio,
    )


def boveda_ia():
    return secretos_boveda.BOVEDA_IA


def carpeta_datos():
    return rutas.DATOS


def carpeta_descargas():
    return rutas.resolver_rutas().descargas


def abrir_carpeta_sistema(carpeta: Path) -> None:
    ruta = Path(carpeta).resolve()
    ruta.mkdir(parents=True, exist_ok=True)
    if os.name == "nt" and hasattr(os, "startfile"):
        os.startfile(str(ruta))  # type: ignore[attr-defined]


def carpeta_informes():
    return rutas.INFORMES


def carpeta_web():
    return rutas.WEB


def verificar_cadena_auditoria(repo):
    return auditoria.verificar_cadena(repo.conexion)


def migrar_comisiones_si_aplica(repo):
    return comisiones_repo.migrar_desde_perfil(repo.conexion, rutas.DATOS / "perfil_usuario.json")


def ruta_novedades(programa_dir: Path | None = None) -> Path:
    candidatos: list[Path] = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidatos.append(Path(meipass) / "NOVEDADES.md")
    if programa_dir is not None:
        candidatos.append(Path(programa_dir) / "NOVEDADES.md")
    candidatos.append(rutas.RAIZ / "NOVEDADES.md")
    for ruta in candidatos:
        if ruta.is_file():
            return ruta
    return candidatos[-1]


def crear_servicio_actualizaciones(
    *,
    modo: str,
    bloqueo_fn=None,
    apagar_cb=None,
    version_actual: str | None = None,
    origen_override: str | None = None,
    canal_override: str | None = None,
) -> ServicioActualizaciones:
    from inversor import __version__

    programa_dir = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else rutas.RAIZ
    cfg = cargar_config_actualizaciones(programa_dir)
    canal_def = "prueba" if modo == "prueba" else str(cfg.get("canal") or "estable")
    return ServicioActualizaciones(
        modo=modo,
        canal=canal_override or canal_def,
        origen_defecto=origen_override or str(cfg.get("origen") or (rutas.RAIZ / "publicaciones")),
        adaptador=AdaptadorVelopack(),
        repo_factory=abrir_repositorio,
        ruta_novedades=ruta_novedades(programa_dir),
        bloqueo_fn=bloqueo_fn,
        apagar_fn=apagar_cb,
        version_actual=version_actual or __version__,
    )


def registrar_si_actualizada(repo, *, programa_dir: Path | None = None, local_dir: Path | None = None) -> str | None:
    marca = (Path(local_dir) / "recien_actualizada.marca") if local_dir else None
    return registrar_actualizacion_si_corresponde(repo, ruta_novedades(programa_dir), marca_reinicio=marca)


def inspeccionar_bd_solo_lectura(ruta_bd: Path) -> tuple[int, str | None]:
    return respaldos.inspeccionar_bd_solo_lectura(ruta_bd)


def copiar_bd_consistente(origen_bd: Path, destino_bd: Path) -> None:
    respaldos.copiar_bd_consistente(origen_bd, destino_bd)


def origen_desarrollo_defecto() -> Path | None:
    programa_dir = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else rutas.RAIZ
    cfg = cargar_config_actualizaciones(programa_dir)
    valor = cfg.get("origen_desarrollo")
    return Path(valor) if valor else None


def limpiar_credenciales() -> None:
    AlmacenCredenciales().borrar_todo()
    limpiar_claves_windows("inversor")


def almacen_credenciales() -> AlmacenCredenciales:
    return AlmacenCredenciales()


def verificar_almacen_windows() -> str:
    return type(verificar_backend_windows()).__name__


def aplicar_actualizacion_prueba(origen: str, canal: str = "prueba") -> dict[str, object]:
    """Busca, descarga, respalda e instala una actualización en silencio para `probar_actualizacion.ps1`."""
    from inversor import __version__

    adaptador = AdaptadorVelopack()
    servicio = ServicioActualizaciones(
        modo="prueba",
        canal=canal,
        origen_defecto=origen,
        adaptador=adaptador,
        repo_factory=abrir_repositorio,
        ruta_novedades=ruta_novedades(),
        version_actual=__version__,
    )
    estado = servicio.buscar_sincrono(origen=origen, canal=canal, es_manual=True)
    if estado["estado"] != "lista" or not estado["disponible"]:
        raise RuntimeError(estado.get("error") or "No se encontró actualización lista para aplicar.")
    version_nueva = str(estado["disponible"])
    servicio._crear_respaldo_verificado(version_nueva)
    info = servicio._info_pendiente
    return {
        "aplicando": version_nueva,
        "info": info,
        "adaptador": adaptador,
    }


def obtener_cartera_estado(repo, *, aporte_ars=None, permitir_ventas: bool = False) -> dict:
    """Arma el estado valuado, rebalanceo y resultados 1/3/6/12m de la cartera real."""
    perfil = cargar_perfil()
    universo = config("universo")
    tenencias = cartera_repo.listar_tenencias(repo.conexion)
    precios = cartera_repo.ultimos_precios_por_ticker(repo.conexion)
    ccl = None
    for clave_ccl in ("CCL", "USD_CCL", "DOLAR_CCL"):
        if clave_ccl in precios:
            ccl = precios[clave_ccl][0]
            break
    if ccl is None:
        ultima = repo.ultima_corrida()
        if ultima and isinstance(ultima.get("ccl"), (int, float)) and ultima["ccl"] > 0:
            ccl = float(ultima["ccl"])
    corridas = cartera_repo.corridas_con_recomendacion(repo.conexion)
    tickers_series = set(
        tk.upper()
        for tickers in (perfil.get("vehiculos") or {}).values()
        if isinstance(tickers, dict)
        for tk in tickers
    )
    series = {tk: cartera_repo.serie_precios_ordenada(repo.conexion, tk) for tk in sorted(tickers_series)}
    return app_cartera.armar_estado_cartera(
        tenencias=tenencias,
        precios_crudos=precios,
        corridas_crudo=corridas,
        series_por_ticker=series,
        perfil=perfil,
        universo=universo,
        ccl_ars=ccl,
        aporte_ars=aporte_ars,
        permitir_ventas=permitir_ventas,
        fecha_referencia=hoy_actual(),
    )


def agregar_tenencia_real(
    repo, *, fecha: str, broker: str, ticker: str, cantidad: float, moneda: str, precio_promedio=None
):
    creada = cartera_repo.agregar_tenencia(
        repo.conexion,
        fecha=fecha,
        broker=broker,
        ticker=ticker,
        tipo="manual",
        cantidad=cantidad,
        moneda=moneda,
        origen="manual",
        precio_promedio=precio_promedio,
    )
    auditoria.registrar(repo.conexion, "cartera.tenencia_agregada", None, {"origen": "manual"})
    return creada


def aprobar_decision_oficial(
    repo,
    *,
    corrida_id: int,
    huella_contexto: str,
    entrada: dict,
    resultado_cliente: dict,
) -> tuple[str, dict]:
    """Recalcula y verifica paridad contra Python antes de aprobar (`POST /api/v1/decidir/aprobaciones`)."""
    ctx = obtener_contexto_decision(repo, corrida_id=corrida_id)
    if ctx is None:
        return ("sin_corrida", {})
    if str(huella_contexto) != str(ctx["huella"]):
        return ("contexto_viejo", {"huella_vigente": ctx["huella"]})

    an = repo.leer_analisis(corrida_id)
    ver = int(an["version"]) if an is not None else None
    propuestas = repo.listar_propuestas_ia(corrida_id, ver)
    try:
        coincide, oficial = aprobacion_decision.evaluar_y_comparar_aprobacion(
            ctx,
            propuestas,
            entrada,
            resultado_cliente,
        )
    except aprobacion_decision.HorizonteInvalido as error:
        return ("horizonte_invalido", {"detalle": str(error)})
    if not coincide:
        return ("resultado_distinto", {"resultado": oficial})

    guardada = aprobaciones_repo.guardar_aprobacion(
        repo.conexion,
        corrida_id,
        huella_contexto,
        entrada,
        oficial,
        True,
    )
    aporte_raw = str(entrada.get("aporte_ars") or entrada.get("aporteArs") or entrada.get("aporte") or "0")
    try:
        monto_f = float(aporte_raw)
    except ValueError:
        monto_f = 0.0
    mes = str(ctx.get("fecha") or "")[:7]
    if mes and monto_f > 0:
        repo.guardar_aporte(mes, monto_f)
    con_ia = bool(entrada.get("propuestas_aplicadas") or entrada.get("propuestasAplicadas") or entrada.get("ajustes"))
    analisis_repo.elegir_variante(
        repo.conexion,
        corrida_id,
        "con_ajustes_ia" if con_ia else "reglas",
        ver,
    )
    auditoria.registrar(
        repo.conexion,
        "decision.aprobada",
        f"corrida:{corrida_id}",
        {"aprobacion_id": guardada["aprobacion_id"], "huella_contexto": huella_contexto},
    )
    plan_id, motivo_plan = _seguir_lo_aprobado(repo, corrida_id, entrada, oficial)
    return ("ok", {**guardada, "resultado": oficial, "plan_seguido_id": plan_id, "plan_seguido_motivo": motivo_plan})


def _seguir_lo_aprobado(repo, corrida_id, entrada, oficial) -> tuple[int | None, str]:
    """Lo aprobado pasa a ser el plan que se sigue. Si no se puede, la aprobación sigue valiendo y se dice por qué."""
    try:
        plan, motivo = app_planes.seguir_aprobada(repo, corrida_id, entrada, oficial)
    except Exception:  # un problema al guardar el plan no puede tirar abajo una aprobación ya guardada
        return None, "No pudimos guardar el plan para seguirlo."
    if plan is None:
        return None, motivo
    auditoria.registrar(
        repo.conexion,
        "plan.seguido",
        f"plan:{plan['id']}",
        {"corrida": corrida_id, "plan": plan["plan"], "horizonte": plan["horizonte"], "origen": "aprobacion"},
    )
    return int(plan["id"]), ""


def obtener_contexto_decision(repo, *, corrida_id: int | None = None) -> dict | None:
    """Devuelve la fotografía de contexto para el motor TS (`GET /api/v1/decidir/contexto`)."""
    tenencias = cartera_repo.listar_tenencias(repo.conexion)
    precios = cartera_repo.ultimos_precios_por_ticker(repo.conexion)
    propias = comisiones_repo.listar_comisiones_persona(repo.conexion)
    return app_contexto_decision.construir_contexto_decision(
        repo,
        corrida_id=corrida_id,
        tenencias=tenencias,
        precios_cartera=precios,
        comisiones_persona=propias,
    )


def eliminar_tenencia_real(repo, tenencia_id: int) -> bool:
    ok = cartera_repo.eliminar_tenencia(repo.conexion, tenencia_id)
    if ok:
        auditoria.registrar(repo.conexion, "cartera.tenencia_eliminada", str(tenencia_id), {})
    return ok


def confirmar_importacion_tenencias(
    repo,
    *,
    archivo_huella: str,
    filas: list[dict],
    mapeo: dict[str, str],
    broker_defecto: str,
    guardar_mapeo_nombre: str | None = None,
) -> dict:
    mapeo_id = None
    if guardar_mapeo_nombre and guardar_mapeo_nombre.strip():
        guardado = cartera_repo.guardar_mapeo(
            repo.conexion,
            nombre=guardar_mapeo_nombre.strip(),
            broker=broker_defecto,
            columnas=mapeo,
        )
        mapeo_id = int(guardado["id"])
    imp_id = cartera_repo.registrar_importacion(
        repo.conexion,
        archivo_huella=archivo_huella,
        filas=len(filas),
        mapeo_id=mapeo_id,
        estado="confirmada",
    )
    for f in filas:
        cartera_repo.agregar_tenencia(
            repo.conexion,
            fecha=f["fecha"],
            broker=f["broker"],
            ticker=f["ticker"],
            tipo="csv",
            cantidad=f["cantidad"],
            moneda=f["moneda"],
            origen="csv",
            precio_promedio=f.get("precio_promedio"),
            importacion_id=imp_id,
            fila_origen=f["fila_origen"],
        )
    auditoria.registrar(
        repo.conexion,
        "cartera.importacion_confirmada",
        str(imp_id),
        {"filas": len(filas), "archivo_huella": archivo_huella},
    )
    return {
        "importacion_id": imp_id,
        "archivo_huella": archivo_huella,
        "filas_importadas": len(filas),
        "mapeo_id": mapeo_id,
    }


def listar_mapeos_importacion(repo) -> list[dict]:
    return cartera_repo.listar_mapeos(repo.conexion)


def sondear_feed(url: str) -> sondeo_noticias.ResultadoSondeo:
    """Sondea una dirección de feed (¿RSS/Atom?, ¿cuántos ítems?, ¿qué feeds ofrece?). Sin caché ni base."""
    with ClienteHttp() as cli:
        return sondeo_noticias.sondear_feed(url, cliente=cli)


def sondear_fuente_noticias(fuente) -> sondeo_noticias.ResultadoSondeo:
    """Prueba una fuente ya cargada (botón «Probar ahora»). Sin caché ni base."""
    with ClienteHttp() as cli:
        return sondeo_noticias.sondear_fuente(fuente, cliente=cli)


def estado_tarifarios_ahora(repo) -> dict:
    """Estado de los tarifarios por broker (qué tarifa se usa, de cuándo y qué avisos hay)."""
    return app_tarifarios.estado_tarifarios(
        repo,
        motivo_no_legible=fuentes_tarifarios.motivo_no_legible,
        ids_legibles=fuentes_tarifarios.ids_legibles(),
    )


def actualizar_tarifarios_ahora(repo, *, brokers=None, cliente=None) -> dict:
    """Baja, valida y guarda los tarifarios de IOL, PPI y Bull. Un fallo de una fuente no detiene a las demás."""
    legibles = fuentes_tarifarios.ids_legibles()
    ids = [b for b in (brokers or legibles) if b in legibles]
    propio = cliente is None
    cli = cliente if cliente is not None else ClienteHttp(repo)
    try:
        resultados = app_tarifarios.actualizar_tarifas(
            repo, lambda b: fuentes_tarifarios.leer_tarifa(b, cli), ids, catalogo=config("comisiones")
        )
    finally:
        if propio:
            cli.cerrar()
    return {"resultados": resultados, "estado": estado_tarifarios_ahora(repo)}


def confirmar_tarifario_broker(repo, broker: str) -> dict | None:
    return app_tarifarios.confirmar_tarifa(repo, broker)


def _actualizar_tarifas_en_corrida(repo, *, log=print) -> list[str]:
    """Paso «Tarifas de brokers» de la corrida: devuelve los avisos para el informe. Los fallos no lanzan."""
    res = actualizar_tarifarios_ahora(repo)
    avisos = app_tarifarios.resumen_para_informe(res["resultados"], res["estado"])
    for a in avisos:
        log(a)
    return avisos


def ingestar_noticias_ahora(
    repo,
    *,
    fuente_id: str | None = None,
    completo: bool = False,
    cliente: ClienteHttp | None = None,
    cancelar_cb=None,
    progreso_cb=None,
    ahora_dt=None,
) -> dict:
    """Ejecuta la ingesta incremental de noticias y comunicados del Observatorio."""
    propio = cliente is None
    cli = cliente if cliente is not None else ClienteHttp(repo)
    try:
        return app_observatorio.ingestar(
            repo.conexion,
            repo_obs=observatorio_repo,
            descargador=DescargadorNoticias(cli),
            ejes=cargar_ejes(),
            fuentes=cargar_fuentes_noticias(),
            observatorio_cfg=cargar_observatorio(),
            universo=config("universo"),
            bonos=config("bonos"),
            evaluar_calidad_fn=evaluar_calidad_noticias,
            fuente_id=fuente_id,
            completo=completo,
            ahora_dt=ahora_dt,
            cancelar_cb=cancelar_cb,
            progreso_cb=progreso_cb,
        )
    finally:
        if propio:
            cli.cerrar()


def estado_noticias_ahora(repo) -> dict:
    """Devuelve el estado consolidado de fuentes y documentos del Observatorio."""
    return app_observatorio.estado_noticias(
        repo.conexion,
        repo_obs=observatorio_repo,
        fuentes=cargar_fuentes_noticias(),
    )


def _series_tablero_desde_datos(datos: dict | None) -> dict[str, object] | None:
    if not isinstance(datos, dict):
        return None
    tablero = datos.get("tablero")
    if not isinstance(tablero, dict):
        return None
    salida: dict[str, object] = {}
    for prefijo, grupo in (("ar", "argentina"), ("mundo", "mundo")):
        for item in tablero.get(grupo) or ():
            if isinstance(item, dict) and item.get("id"):
                salida[f"{prefijo}.{item['id']}"] = item.get("valor")
    return salida or None


def preparar_dossier_ahora(
    repo,
    *,
    corrida_id: int | None = None,
    perfil: str = "normal",
    desde_dt=None,
    hasta_dt=None,
    guardar: bool = True,
    series_tablero: dict | None = None,
) -> dict:
    """Arma (y persiste opcionalmente) el dossier del Observatorio."""
    perf = "compacto" if perfil == "compacto" else "normal"
    return app_observatorio.preparar_dossier(
        repo.conexion,
        repo_obs=observatorio_repo,
        ejes=cargar_ejes(),
        observatorio_cfg=cargar_observatorio(),
        corrida_id=corrida_id,
        bonos_datos=config("bonos"),
        agenda_eventos=cargar_agenda().eventos,
        series_tablero=series_tablero,
        perfil=perf,
        desde_dt=desde_dt,
        hasta_dt=hasta_dt,
        guardar=guardar,
    )


def evaluar_seguimiento_ahora(repo, *, fecha_corrida: str | None = None) -> dict:
    """Evalúa sin IA las señales ya vencidas (`15/04` §5); no cambia rutas, pesos ni bandas."""
    return app_observatorio.evaluar_senales_vencidas(
        repo.conexion,
        repo_obs=observatorio_repo,
        repo_mercado=repo,
        observatorio_cfg=cargar_observatorio(),
        reglas_publicacion=config("universo").get("publicacion"),
        feriados=repo.leer_feriados() if hasattr(repo, "leer_feriados") else frozenset(),
        fecha_corrida=fecha_corrida or hoy_actual().isoformat(),
    )


def leer_dossier_ahora(repo, corrida_id: int, *, perfil: str = "normal") -> dict | None:
    """Lee un dossier guardado para `corrida_id` y `perfil`, o `None` si no existe."""
    perf = "compacto" if perfil == "compacto" else "normal"
    return observatorio_repo.leer_dossier(repo.conexion, corrida_id, perfil=perf)


def _ingestar_noticias_en_corrida(repo, *, log=print) -> None:
    cfg = cargar_observatorio()
    if not cfg.activo:
        return
    from concurrent.futures import ThreadPoolExecutor

    rutadb = getattr(repo, "ruta", None)
    espera = max(1, int(cfg.espera_ingesta_s or 1))
    pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="inv-obs-corrida")
    fut = None
    log_obs = logging.getLogger("inversor.observatorio")
    try:
        if rutadb:

            def _correr():
                r_loc = abrir_repositorio(rutadb)
                try:
                    return ingestar_noticias_ahora(r_loc, completo=False)
                finally:
                    r_loc.cerrar()

            fut = pool.submit(_correr)
            res_ing = fut.result(timeout=espera)
        else:
            res_ing = ingestar_noticias_ahora(repo, completo=False)
        if res_ing.get("omitida_por_enfriamiento"):
            msg_ing = "Noticias en corrida: actualización omitida por enfriamiento reciente."
        else:
            msg_ing = (
                f"Noticias en corrida: {res_ing.get('fuentes_ok', 0)}/{res_ing.get('fuentes_procesadas', 0)} fuentes, "
                f"{res_ing.get('nuevos', 0)} nuevos, {res_ing.get('duplicados', 0)} duplicados."
            )
        log(msg_ing)
        log_obs.info("%s", msg_ing)
    except Exception as exc:
        if fut is not None and not fut.done():
            msg_t = f"Noticias en corrida: espera de {espera}s alcanzada; se continúa con lo guardado."
            log(msg_t)
            log_obs.warning("%s", msg_t)
        else:
            msg_e = f"Noticias en corrida: se usan documentos guardados ({exc})."
            log(msg_e)
            log_obs.warning("%s", msg_e)
    finally:
        pool.shutdown(wait=False)


def _preparar_dossiers_de_corrida(repo, corrida_id: int, datos: dict) -> None:
    cfg = cargar_observatorio()
    if not cfg.activo:
        return
    series_tab = _series_tablero_desde_datos(datos)
    for perf in ("normal", "compacto"):
        preparar_dossier_ahora(
            repo,
            corrida_id=corrida_id,
            perfil=perf,
            guardar=True,
            series_tablero=series_tab,
        )


def _evaluar_seguimiento_de_corrida(repo, corrida_id: int, datos: dict) -> None:
    cfg = cargar_observatorio()
    if not cfg.activo:
        return
    evaluar_seguimiento_ahora(repo, fecha_corrida=datos.get("fecha"))


def _evaluar_pendientes_de_corrida(repo, *, hoy=None) -> None:
    app_seguimiento.evaluar_pendientes(repo, hoy=hoy)


def listar_seguimiento_recomendaciones(repo, *, horizonte: int = 3):
    return app_seguimiento.listar_seguimiento(repo, horizonte=horizonte)


def correr_estrategias_ampliadas(repo):
    from inversor.aplicacion import mercado

    return mercado.backtest_correr(repo, cargar_perfil(), incluir_ampliadas=True)


def listar_instrumentos_mercado(repo, *, tipo: str | None = None):
    return app_renta_fija.listar_instrumentos(repo, tipo=tipo)


def flujos_instrumento_mercado(repo, ticker: str):
    return app_renta_fija.obtener_flujos_instrumento(repo, ticker)


def listar_verificaciones_mercado(repo):
    return app_renta_fija.listar_verificaciones(repo)


__all__ = [
    "CANTIDAD_PREGUNTAS",
    "CLASES_IA",
    "MIN_CONTRASENA",
    "BovedaBloqueada",
    "ClaveIncorrecta",
    "ErrorIA",
    "ErrorSecretos",
    "OllamaNoInstaladoError",
    "abrir_carpeta_sistema",
    "abrir_repositorio",
    "actualizar_fuentes_ahora",
    "ahora_iso",
    "boveda_ia",
    "carpeta_datos",
    "carpeta_descargas",
    "carpeta_informes",
    "carpeta_web",
    "correr_analisis_ia",
    "correr_mensual",
    "corrida_mensual_adaptadores",
    "crear_pasarela_ia",
    "estado_ia",
    "estado_ia_local",
    "estado_noticias_ahora",
    "ingestar_noticias_ahora",
    "leer_dossier_ahora",
    "migrar_comisiones_si_aplica",
    "preparar_dossier_ahora",
    "preparar_ia_local",
    "probar_ia",
    "proveedor_valido",
    "sdk_instalado",
    "host_de_url",
    "sondear_feed",
    "sondear_fuente_noticias",
    "validar_url_https_remota",
    "validar_url_local",
    "validar_url_publica_https",
    "verificar_base",
    "verificar_cadena_auditoria",
]
