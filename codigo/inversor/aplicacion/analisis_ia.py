"""Caso de uso de análisis con IA paralelo por secciones, caché por huella y variante (`14`, `16`)."""

from __future__ import annotations

import json
import logging
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from decimal import Decimal
from typing import Any, Callable

from inversor.aplicacion import estimacion_ia, mercado, observatorio_ia
from inversor.aplicacion import ia as agentes
from inversor.aplicacion.evidencia import (
    construir_catalogo,
    formatear_bloque_evidencia,
    validar_ajuste,
)
from inversor.aplicacion.modelos_ia import Mensaje, PedidoLLM, SeccionIA, TipoTarea
from inversor.config.carga import cargar_ejes, config
from inversor.dominio.cartera.asignacion import compras, construir_detallado
from inversor.dominio.costos import aplicar_costos_a_compras
from inversor.dominio.ia.estimador import estimar_duracion_plan
from inversor.dominio.informe.textos import clases
from inversor.dominio.observatorio.modelos import Clase
from inversor.dominio.proyecciones.simulacion import RIESGO, simular
from inversor.dominio.reglas.backtest import aprobadas
from inversor.nucleo.fechas import a_fecha
from inversor.nucleo.formato import num

CLASES_CARTERA: tuple[str, ...] = tuple(Clase.__args__)  # type: ignore[attr-defined]
REF_EJE = re.compile(r"\b[A-Z]{2}-[A-Z]{3}\b")

EJES_POR_ANALISTA: dict[str, tuple[str, ...]] = {
    "analista_argentina": ("AR-MON", "AR-INF", "AR-FIS", "AR-EXT", "AR-POL", "AR-ACT", "AR-REG"),
    "analista_renta_fija": ("AR-DEU", "AR-MON", "AR-FIS", "GL-TAS"),
    "analista_mundo": ("GL-TAS", "GL-CRE", "GL-GEO", "GL-COM", "GL-REG"),
    "analista_acciones": ("SC-TEC", "SC-ENE", "SC-FIN", "SC-OTR", "GL-CRE", "AR-ACT"),
}

_RESUMEN_PROYECCION_VACIA = None
log_ia = logging.getLogger("inversor.ia")


def _delta_aplicado(objetivo: str, base_filas: list[dict], var_filas: list[dict]) -> float:
    base_por_t = {f["ticker"]: float(f["peso"]) for f in base_filas}
    var_por_t = {f["ticker"]: float(f["peso"]) for f in var_filas}
    if objetivo in base_por_t or objetivo in var_por_t:
        return round(var_por_t.get(objetivo, 0.0) - base_por_t.get(objetivo, 0.0), 2)
    base_c = sum(float(f["peso"]) for f in base_filas if f.get("clase") == objetivo)
    var_c = sum(float(f["peso"]) for f in var_filas if f.get("clase") == objetivo)
    return round(var_c - base_c, 2)


def _precios_compra_desde_datos(filas: list[dict], datos: dict) -> dict[str, Any]:
    precios = {x["ticker"]: x["cedear"] for x in datos.get("renta_variable", ()) if x.get("cedear")}
    precios.update({b["ticker"]: b["precio_ars"] / 100 for b in datos.get("bonos", ()) if b.get("precio_ars")})
    precios.update(
        {
            letra["ticker"]: letra["precio"] / 100
            for letra in datos.get("pesos", {}).get("letras", ())
            if letra.get("precio")
        }
    )
    return {f["ticker"]: precios.get(f["ticker"]) for f in filas}


def _tope_agotado_pasarela(pasarela: Any) -> bool:
    if getattr(pasarela, "tope_agotado", False):
        return True
    if hasattr(pasarela, "estimar"):
        try:
            est = pasarela.estimar(
                [
                    PedidoLLM(
                        tarea=TipoTarea.ESTRATEGA,
                        mensajes=[Mensaje(rol="usuario", texto="evidencia")],
                        max_tokens_salida=600,
                    )
                ]
            )
            if getattr(est, "entra_en_tope", None) is False:
                return True
        except Exception:
            return False
    return False


def _tipo_objetivo_propuesta(objetivo: str, perfil: dict, datos: dict) -> str:
    if objetivo in CLASES_CARTERA or objetivo in (perfil.get("vehiculos") or {}):
        return "clase"
    tickers_v = {t for v in (perfil.get("vehiculos") or {}).values() for t in v}
    bonos_t = {b.get("ticker") for b in datos.get("bonos", ())}
    letras_t = {lt.get("ticker") for lt in datos.get("pesos", {}).get("letras", ())}
    if objetivo in tickers_v or objetivo in bonos_t or objetivo in letras_t:
        return "instrumento"
    return "desconocido"


def _arma_ejes_meta() -> dict[str, str]:
    try:
        ejes_cfg = cargar_ejes()
        return {str(e.id): str(e.nombre) for e in ejes_cfg.ejes}
    except Exception:
        return {}


def _armar_variante(
    repo: Any,
    datos: dict,
    perfil: dict,
    base_filas: list[dict],
    var_filas: list[dict],
    recortes: list[str],
    ajustes_ia: list[dict],
) -> dict[str, Any]:
    aporte = float((datos.get("recomendacion") or {}).get("aporte") or perfil["aporte_mensual_ars"])
    lista_compras, _ = compras(var_filas, aporte, _precios_compra_desde_datos(var_filas, datos))
    brokers_cfg = perfil.get("brokers") or {}
    if var_filas and brokers_cfg.get("seleccionados"):
        cat_com = config("comisiones")
        lista_compras = aplicar_costos_a_compras(lista_compras, var_filas, brokers_cfg, cat_com)["compras_actualizadas"]

    resumen_proy = _RESUMEN_PROYECCION_VACIA
    supuestos = datos.get("supuestos")
    ccl = datos.get("ccl")
    if var_filas and supuestos and ccl:
        historia = mercado.retornos_mensuales(repo, perfil) if repo is not None else {}
        con_riesgo = any(perfil["asignacion"].get(c) for c in RIESGO)
        if historia or not con_riesgo:
            pesos_clase = {c["clase"]: c["peso"] for c in clases(var_filas, perfil)}
            hoy = a_fecha(datos["fecha"])
            sup_var = (
                mercado.supuestos_actuales(
                    repo,
                    perfil,
                    datos.get("bonos", ()),
                    datos.get("pesos", {}),
                    var_filas,
                    hoy=hoy,
                )
                if repo is not None
                else supuestos
            )
            proy = simular(
                historia,
                sup_var,
                pesos_clase,
                aporte / float(ccl),
                anios=10,
                caminos=perfil["proyecciones"]["caminos"],
                semilla=7,
            )
            resumen_proy = {
                "p10": round(float(proy["p10"][-1]), 2),
                "p50": round(float(proy["p50"][-1]), 2),
                "p90": round(float(proy["p90"][-1]), 2),
                "prob_meta": proy.get("prob_meta"),
            }

    ajustes_norm = [
        {
            "objetivo": str(a["objetivo"]),
            "delta_pp_pedido": float(a["delta_pp"]),
            "delta_pp_aplicado": _delta_aplicado(str(a["objetivo"]), base_filas, var_filas),
            "motivo": str(a.get("motivo") or ""),
            "contradice_tesis": bool(a.get("contradice_tesis", False)),
        }
        for a in ajustes_ia
    ]
    return {
        "ajustes": ajustes_norm,
        "filas": var_filas,
        "compras": lista_compras,
        "recortes": list(recortes),
        "proyeccion": resumen_proy,
    }


def _uso_de_roles(
    registro: list[dict], roles: tuple[str, ...]
) -> tuple[int, int, int, Decimal, str | None, str | None]:
    ent = sal = dur = 0
    costo = Decimal("0")
    prov = mod = None
    for r in registro:
        if r.get("rol") in roles:
            ent += int(r.get("entrada") or 0)
            sal += int(r.get("salida") or 0)
            dur += int(r.get("duracion_ms") or 0)
            costo += Decimal(str(r.get("costo_usd") or 0))
            prov = prov or r.get("proveedor")
            mod = mod or r.get("modelo")
    return ent, sal, dur, costo, prov, mod


def _fuentes_de(titulos: dict[str, str], urls: list[str]) -> dict[str, str]:
    return {u: titulos.get(u, "") for u in urls}


def _registrar_y_notificar(
    repo: Any,
    analisis_id: int,
    sec: str,
    estado_s: str,
    *,
    contenido: dict | None = None,
    fuentes: dict[str, str] | None = None,
    proveedor: str | None = None,
    modelo: str | None = None,
    motivo: str | None = None,
    duracion_ms: int | None = None,
    tokens_entrada: int | None = None,
    tokens_salida: int | None = None,
    costo_usd: str | None = None,
    quitadas: int = 0,
    notificar_fn: Callable[[str, str, str | None], None] | None = None,
) -> None:
    repo.registrar_seccion_ia(
        analisis_id,
        sec,
        estado_s,
        contenido=contenido,
        fuentes=fuentes,
        proveedor=proveedor,
        modelo=modelo,
        motivo=motivo,
        duracion_ms=duracion_ms,
        tokens_entrada=tokens_entrada,
        tokens_salida=tokens_salida,
        costo_usd=costo_usd,
        quitadas=quitadas,
    )
    if notificar_fn is not None:
        notificar_fn(sec, estado_s, motivo)


def _redactar_y_verificar_seccion(
    sesion: agentes.Sesion,
    seccion_id: str,
    material: str,
    disponibles: dict,
    *,
    verificar_con_ia: bool = True,
    hechos_validos: dict | None = None,
) -> tuple[dict, int, dict[str, Any]]:
    """Redacta y verifica una sección de forma independiente (`14` §3.2)."""
    t0 = time.monotonic()
    planes_spec = {
        "resumen": (
            "redactor_resumen",
            "redactar_resumen",
            SeccionIA.RESUMEN,
            agentes.SISTEMAS_REDACTOR["resumen"],
        ),
        "argentina": (
            "redactor_argentina",
            "redactar_region",
            SeccionIA.ARGENTINA,
            agentes.SISTEMAS_REDACTOR["argentina"],
        ),
        "mundo": (
            "redactor_mundo",
            "redactar_region",
            SeccionIA.MUNDO,
            agentes.SISTEMAS_REDACTOR["mundo"],
        ),
        "que_vigilar": (
            "redactor_que_vigilar",
            "redactar_vigilar",
            SeccionIA.QUE_VIGILAR,
            agentes.SISTEMAS_REDACTOR["que_vigilar"],
        ),
        "costos": (
            "redactor_costos",
            "redactar_costos",
            SeccionIA.COSTOS,
            agentes.SISTEMAS_REDACTOR["costos"],
        ),
    }
    rol, herr, seccion_enum, sist = planes_spec[seccion_id]
    datos_crudos = sesion.pedir(rol, sist, material, herr, seccion=seccion_enum)

    if verificar_con_ia:
        try:
            ctrl = sesion.pedir(
                "verificador",
                agentes.SISTEMA_VERIFICADOR,
                f"{material}\n\nSección '{seccion_id}': {json.dumps(datos_crudos, ensure_ascii=False)}",
                "verificar",
                "high",
                seccion=seccion_enum,
            )
            if not ctrl.get("correcto", True):
                datos_crudos = sesion.pedir(
                    rol,
                    sist,
                    f"{material}\n\nTu entrega previa: {json.dumps(datos_crudos, ensure_ascii=False)}\n"
                    f"Corrige estas observaciones: {json.dumps(ctrl.get('problemas', []), ensure_ascii=False)}",
                    herr,
                    seccion=seccion_enum,
                )
        except Exception:
            # Un fallo del verificador no anula la validación determinista por marcas (`06` §4).
            pass

    limpio, q_count = agentes.limpiar_objeto_seccion(datos_crudos, disponibles, hechos_validos=hechos_validos)
    dur_ms = max(1, int((time.monotonic() - t0) * 1000))
    return limpio, q_count, {"rol": rol, "duracion_ms": dur_ms}


def _etiquetas_dossier(dossier_contenido: dict[str, Any] | None) -> list[str]:
    huellas: list[str] = []
    if not isinstance(dossier_contenido, dict):
        return huellas
    for eje_info in (dossier_contenido.get("ejes") or {}).values():
        for hist in eje_info.get("historias") or ():
            for doc in hist.get("documentos") or ():
                h_url = doc.get("huella_url")
                if h_url:
                    huellas.append(str(h_url))
    return huellas


def _titulos_desde_hechos(hechos_validos: list[dict[str, Any]]) -> dict[str, str]:
    salida: dict[str, str] = {}
    for h in hechos_validos:
        for cita in h.get("citas") or ():
            url = cita.get("url")
            if url:
                salida[str(url)] = str(cita.get("titulo") or cita.get("fuente") or "")
    return salida


def _contexto_analista_con_observatorio(
    foto_compacta: str,
    rol_a: str,
    hechos_validos: list[dict[str, Any]],
    agenda: list[dict[str, Any]] | tuple[dict[str, Any], ...],
) -> str:
    ejes_rol = set(EJES_POR_ANALISTA.get(rol_a, ()))
    if not ejes_rol:
        return foto_compacta
    hechos_rol = [
        {
            **observatorio_ia.compactar_hecho_para_pensador(h),
            "eje": h.get("eje"),
            "url": next((c.get("url") for c in (h.get("citas") or ()) if c.get("url")), None),
        }
        for h in hechos_validos
        if h.get("eje") in ejes_rol
    ]
    agenda_rol = [
        ev for ev in (agenda or ()) if isinstance(ev, dict) and (ev.get("eje") in ejes_rol or ev.get("eje") is None)
    ]
    if not hechos_rol and not agenda_rol:
        return foto_compacta
    partes = [foto_compacta]
    if hechos_rol:
        partes.append(
            f"Hechos verificados del Observatorio para tu área:\n{json.dumps(hechos_rol, ensure_ascii=False)}"
        )
    if agenda_rol:
        partes.append(f"Agenda próxima relevante:\n{json.dumps(agenda_rol, ensure_ascii=False)}")
    return "\n\n".join(partes)


def _marcas_seguimiento(evaluaciones: Any) -> dict[str, tuple[str, str]]:
    """`{{seg.<codigo>.cambio}}`: cómo evolucionó cada señal de la tesis anterior (`15/03` §7)."""
    marcas: dict[str, tuple[str, str]] = {}
    for ev in evaluaciones or ():
        resultado_ev = ev.get("resultado")
        cs = ev.get("cambio_en_sigmas")
        try:
            valor = f"{resultado_ev} ({float(cs):+.1f}σ)" if cs is not None else str(resultado_ev)
        except (TypeError, ValueError):
            valor = str(resultado_ev)
        marcas[f"seg.{ev['codigo']}.cambio"] = (
            valor,
            f"Seguimiento de la señal {ev['codigo']} de la tesis anterior ({ev.get('serie')}).",
        )
    return marcas


def _normalizar_tarea(tarea: str) -> str:
    """Convierte un rol (p. ej. "redactor_resumen") en un valor válido de TipoTarea."""
    tipo = agentes._TAREA_POR_ROL.get(tarea)
    return tipo.value if tipo is not None else tarea


def ejecutar(
    repo: Any,
    corrida_id: int,
    datos: dict,
    perfil: dict,
    pasarela: Any,
    *,
    trabajo_id: str | None = None,
    proveedor: str | None = None,
    reutilizar_analistas: bool = False,
    forzar: bool = False,
    log: Callable[[str], Any] = print,
    avisar: Callable[..., Any] | None = None,
    cancelado: Callable[[], bool] | None = None,
    sin_seguimiento: Callable[[str], str] = lambda u: u,
    repo_obs: Any = None,
    preparar_dossier_fn: Callable[[Any, int, dict], Any] | None = None,
    perfil_hw: str | None = None,
) -> dict[str, Any]:
    """Ejecuta el grafo de análisis IA paralelo sobre una corrida guardada y registra sus 8 secciones fijas.

    `repo_obs` es el módulo `observatorio_repo` inyectado (el mismo patrón que `preparar_dossier_fn`):
    si se omite, el Observatorio está apagado y la sección `vision` queda `no_disponible`, exactamente
    como antes de que existiera (`15/04` §2.4).
    """
    prov_id = proveedor or getattr(pasarela, "proveedor_id", None) or getattr(pasarela, "id", None)
    parametros = agentes.ajustes_ia(perfil["ia"], prov_id)
    prov_nombre_id = parametros["proveedor"]
    modelo = parametros["modelo"]
    cfg_pas = getattr(pasarela, "_config", None)
    if cfg_pas is not None and getattr(cfg_pas, "proveedores", None):
        cfg_p = cfg_pas.proveedores.get(prov_nombre_id)
        if cfg_p is not None and cfg_p.modelo_principal:
            modelo = cfg_p.modelo_principal
    log_ia.info("Análisis IA iniciado para corrida #%s (proveedor=%s, modelo=%s)", corrida_id, prov_nombre_id, modelo)

    es_local = prov_nombre_id == "local"
    base_obs = getattr(repo, "conexion", None) if repo_obs is not None else None
    dossier_para_huella: dict[str, Any] | None = None
    docs_tot_obs = 0
    if base_obs is not None:
        try:
            dossier_para_huella = repo_obs.leer_dossier(base_obs, corrida_id, perfil="normal")
        except Exception as exc:
            log_ia.warning("Observatorio: no se pudo leer el dossier para la huella (%s).", exc)
        try:
            est_obs = repo_obs.estado_observatorio(base_obs)
            docs_tot_obs = int(est_obs.get("documentos_totales") or 0)
        except Exception as exc:
            est_obs = {}
            log_ia.warning("Observatorio: no se pudo consultar el estado (%s).", exc)
        # Si ya hay noticias en la base pero falta dossier (o entraron más nuevas),
        # lo refrescamos en el hilo principal.
        if preparar_dossier_fn is not None and docs_tot_obs > 0:
            try:
                d_creado = str((dossier_para_huella or {}).get("creado") or "")
                u_ingesta = str(est_obs.get("ultima_ingesta") or "")
                sin_docs = int((dossier_para_huella or {}).get("documentos") or 0) == 0
                mas_nuevo = bool(u_ingesta and d_creado and u_ingesta > d_creado)
                if dossier_para_huella is None or sin_docs or mas_nuevo or forzar:
                    preparar_dossier_fn(repo, corrida_id, datos)
                    dossier_para_huella = repo_obs.leer_dossier(base_obs, corrida_id, perfil="normal")
            except Exception as exc:
                log_ia.warning("Observatorio: no se pudo actualizar el dossier previo (%s).", exc)
        log_ia.info(
            "Observatorio pre-chequeo (corrida #%s): docs_tot=%d, dossier=%s, docs_dossier=%d, ejes=%d",
            corrida_id,
            docs_tot_obs,
            dossier_para_huella["id"] if dossier_para_huella else "no",
            int((dossier_para_huella or {}).get("documentos") or 0),
            len(((dossier_para_huella or {}).get("contenido") or {}).get("ejes") or {}),
        )
    huella_dossier = dossier_para_huella["huella"] if dossier_para_huella else None
    huella_tesis_anterior: str | None = None
    if base_obs is not None:
        try:
            tesis_ant_huella = repo_obs.leer_ultima_tesis(base_obs, corrida_id)
            huella_tesis_anterior = tesis_ant_huella["huella"] if tesis_ant_huella else None
        except Exception as exc:
            log_ia.warning("Observatorio: no se pudo leer la tesis anterior para la huella (%s).", exc)
    textos_observatorio = (
        {
            "lector": observatorio_ia.huella_textos_lector(),
            "pensador": observatorio_ia.huella_textos_pensador(),
            "critico": observatorio_ia.huella_textos_critico(),
        }
        if repo_obs is not None
        else {}
    )
    es_legada = type(pasarela).__name__ == "PasarelaLegada"
    disponibles_pre = agentes.marcas(datos)
    if not es_legada and (repo_obs is not None or hasattr(pasarela, "generar")):
        cat_pre = construir_catalogo(None, (), disponibles_pre)
        textos_observatorio["catalogo_evidencia_base"] = cat_pre.huella
    h_foto, h_cfg, h_txt = agentes.calcular_huellas_analisis(
        datos,
        perfil,
        prov_nombre_id,
        modelo,
        huella_dossier=huella_dossier,
        huella_tesis_anterior=huella_tesis_anterior,
        textos_extra=textos_observatorio,
    )

    # 1. Reutilización por huella cuando no cambia ni foto ni configuración ni textos (14 §5.1.6)
    if not forzar and not reutilizar_analistas and hasattr(repo, "buscar_analisis_por_huella"):
        previo = repo.buscar_analisis_por_huella(corrida_id, h_foto, h_cfg, h_txt)
        if previo is not None:
            an_reu = repo.crear_analisis(
                corrida_id,
                trabajo_id=trabajo_id,
                proveedor=previo.get("proveedor") or prov_nombre_id,
                modelo=previo.get("modelo") or modelo,
                reutilizado_de=previo["id"],
                huella_foto=h_foto,
                huella_config=h_cfg,
                huella_textos=h_txt,
            )
            aid_r = an_reu["id"]
            ver_r = an_reu["version"]
            if previo.get("variante") is not None:
                repo.guardar_variante_analisis(aid_r, previo["variante"])
            if hasattr(repo, "listar_propuestas_ia") and hasattr(repo, "guardar_propuestas_ia"):
                props_prev = repo.listar_propuestas_ia(corrida_id, int(previo["version"]))
                if props_prev:
                    copias_prop = repo.guardar_propuestas_ia(corrida_id, ver_r, props_prev)
                    if avisar is not None:
                        for pr in copias_prop:
                            avisar(
                                tipo="propuesta_lista",
                                paso=f"propuesta:{pr['id']}",
                                datos={"propuesta_id": pr["id"], "estado": pr["estado"]},
                            )
            for sec_prev in previo.get("secciones", ()):
                estado_s = sec_prev["estado"]
                repo.registrar_seccion_ia(
                    aid_r,
                    sec_prev["seccion"],
                    estado_s,
                    contenido=sec_prev.get("contenido"),
                    fuentes=sec_prev.get("fuentes"),
                    proveedor=sec_prev.get("proveedor"),
                    modelo=sec_prev.get("modelo"),
                    respaldo_de=sec_prev.get("respaldo_de"),
                    motivo=sec_prev.get("motivo"),
                    duracion_ms=0,
                    tokens_entrada=0,
                    tokens_salida=0,
                    costo_usd="0",
                    quitadas=int(sec_prev.get("quitadas") or 0),
                )
                if avisar is not None:
                    avisar(
                        tipo="seccion_lista",
                        paso=f"seccion:{sec_prev['seccion']}",
                        datos={"seccion": sec_prev["seccion"], "version": ver_r, "estado": estado_s},
                    )
            repo.cerrar_analisis(aid_r, "reutilizado", "0")
            if avisar is not None:
                snap_reu = {
                    "proveedor": previo.get("proveedor") or prov_nombre_id,
                    "modelo": previo.get("modelo") or modelo,
                    "perfil_hardware": "nube" if prov_nombre_id != "local" else (perfil_hw or "gpu_alta"),
                    "origen": "prior_hardware",
                    "p50_segundos": 0,
                    "p85_segundos": 0,
                    "etiqueta_rango": "Al instante (en caché)",
                    "paso_indice": 0,
                    "pasos_totales_estimados": 0,
                    "progreso_ponderado": 1.0,
                    "eta_p50_segundos": 0,
                    "eta_p85_segundos": 0,
                    "etiqueta_eta": "Finalizado",
                    "transcurrido_total_ms": 0,
                    "etapas": [],
                }
                avisar(
                    tipo="detalle",
                    paso="linea_tiempo",
                    datos={
                        "texto": "Análisis reutilizado desde caché",
                        "avance": 1.0,
                        "metricas": {"snapshot_json": json.dumps(snap_reu, ensure_ascii=False)},
                    },
                )
            log("IA: análisis reutilizado al instante (sin cambios en datos ni configuración).")
            return repo.leer_analisis(corrida_id, ver_r)

    # 2. Preparación de analistas previos si pidió reutilizar_analistas ("Regenerar solo la redacción")
    analistas_de_id: int | None = None
    cache_analistas: dict[str, dict] = {}
    if reutilizar_analistas and hasattr(repo, "ultimo_analisis_con_analistas"):
        hallado = repo.ultimo_analisis_con_analistas(corrida_id)
        if hallado is not None:
            analistas_de_id, _, cache_analistas = hallado

    analisis = repo.crear_analisis(
        corrida_id,
        trabajo_id=trabajo_id,
        proveedor=prov_nombre_id,
        modelo=modelo,
        huella_foto=h_foto,
        huella_config=h_cfg,
        huella_textos=h_txt,
        analistas_de=analistas_de_id,
    )
    analisis_id = analisis["id"]
    version = analisis["version"]

    def notificar_seccion(sec: str, estado_sec: str, motivo_sec: str | None = None) -> None:
        if avisar is not None:
            datos_ev: dict[str, Any] = {"seccion": sec, "version": version, "estado": estado_sec}
            if estado_sec == "fallida":
                datos_ev["nivel"] = "error"
                if motivo_sec:
                    datos_ev["motivo"] = motivo_sec
                    datos_ev["texto"] = f"Sección {sec} fallida: {motivo_sec}"
                else:
                    datos_ev["texto"] = f"Sección {sec} fallida"
            avisar(
                tipo="seccion_lista",
                paso=f"seccion:{sec}",
                datos=datos_ev,
            )

    if cancelado and cancelado():
        repo.cerrar_analisis(analisis_id, "cancelado", "0")
        return repo.leer_analisis(corrida_id, version)

    tendencias = None
    if "tendencia" in aprobadas(datos.get("backtests", {})):
        tendencias = {x["ticker"]: x["tendencia"] for x in datos.get("renta_variable", ())}

    def armar_detallado(ajustes: list[dict]) -> tuple[list[dict], list[str], list[dict]]:
        return construir_detallado(
            perfil, datos.get("bonos", ()), datos.get("pesos", {}).get("letras", ()), tendencias, ajustes
        )

    base_filas, _, _ = armar_detallado([])
    parametros_efectivos = {**parametros, "modelo": modelo}
    sesion = agentes.Sesion(pasarela, parametros_efectivos, repo=repo, log=log)
    disponibles = agentes.marcas(datos)
    foto_compacta = agentes.construir_foto_compacta(datos, disponibles)
    titulos: dict[str, str] = {}

    if hasattr(pasarela, "generar"):
        # Emitimos señal temprana en <= 2s para cumplir presupuesto de respuesta inmediata (14 §5.5)
        if avisar is not None:
            avisar(
                tipo="detalle",
                paso="ia:inicio",
                datos={"texto": f"Iniciando grafo con {prov_nombre_id}", "avance": 0.05},
            )

    # 3. Pre-carga Observatorio en hilo principal (cero SQLite en hilos trabajadores)
    ejes_dossier = ((dossier_para_huella or {}).get("contenido") or {}).get("ejes") or {}
    agenda_dossier = ((dossier_para_huella or {}).get("contenido") or {}).get("agenda") or ()
    tiene_dossier_con_ejes = bool(
        repo_obs is not None and base_obs is not None and dossier_para_huella and ejes_dossier
    )

    documentos_por_tag: dict[str, dict[str, Any]] = {}
    cache_por_eje_obs: dict[str, list[dict[str, Any]]] | None = None
    tesis_anterior: dict[str, Any] | None = None
    disponibles_obs = disponibles
    series_disponibles: set[str] = set()

    if tiene_dossier_con_ejes and dossier_para_huella is not None:
        huellas_urls = _etiquetas_dossier(dossier_para_huella.get("contenido"))
        try:
            documentos_por_tag = repo_obs.leer_documentos_por_huellas_url(base_obs, huellas_urls)
        except Exception as exc:
            log_ia.warning("Observatorio: no se pudieron leer textos completos del dossier (%s).", exc)
        cache_por_eje_obs = {}
        ht_lector = observatorio_ia.huella_textos_lector()
        for eid_c in sorted(ejes_dossier):
            bloque_c = str(ejes_dossier[eid_c].get("bloque_texto") or "").strip()
            if not bloque_c:
                continue
            hb_c = observatorio_ia.huella_bloque_eje(eid_c, bloque_c)
            try:
                prev_eje = repo_obs.buscar_hechos_reutilizables(
                    base_obs,
                    huella_bloque=hb_c,
                    huella_textos=ht_lector,
                    modelo=modelo,
                )
            except Exception as exc:
                log_ia.warning("Observatorio: no se pudo consultar caché del eje %s (%s).", eid_c, exc)
                prev_eje = []
            if prev_eje:
                cache_por_eje_obs[eid_c] = prev_eje
        try:
            tesis_anterior = repo_obs.leer_ultima_tesis(base_obs, corrida_id)
        except Exception as exc:
            log_ia.warning("Observatorio: no se pudo leer la tesis anterior (%s).", exc)
        if tesis_anterior is not None:
            try:
                evaluaciones = repo_obs.listar_evaluaciones_con_senal(base_obs, tesis_id=tesis_anterior["id"])
            except Exception as exc:
                log_ia.warning("Observatorio: no se pudo leer el seguimiento de señales (%s).", exc)
                evaluaciones = []
            marcas_seg = _marcas_seguimiento(evaluaciones)
            if marcas_seg:
                disponibles_obs = {**disponibles, **marcas_seg}
        series_disponibles = {
            f"{prefijo}.{f['clave']}"
            for region, prefijo in (("argentina", "ar"), ("mundo", "mundo"))
            for f in (datos.get("tablero") or {}).get(region) or ()
        }

    # Etapa t=0: `explicar_planes` + lectores del Observatorio por eje en paralelo (sin SQLite en hilos)
    plan_est, muestras_est = estimacion_ia.construir_plan_ejecucion(
        repo,
        repo_obs=repo_obs,
        corrida_id=corrida_id,
        proveedor=prov_nombre_id,
        modelo=modelo,
        perfil_hw=perfil_hw or ("gpu_alta" if es_local else "nube"),
        reutilizar_analistas=reutilizar_analistas,
        forzar=forzar,
        tiene_planes=bool(datos.get("planes")),
        ejes_explicito=ejes_dossier if tiene_dossier_con_ejes else {},
        ejes_cacheados_explicito=set(cache_por_eje_obs or ()),
        analistas_cacheados_explicito=set(cache_analistas.keys()),
    )
    est_inicial = estimar_duracion_plan(plan_est, muestras_est)
    rastreador = estimacion_ia.RastreadorProgresoIA(plan_est, est_inicial)

    def _emitir_snapshot(snap: dict[str, Any], *, texto: str) -> None:
        if avisar is None:
            return
        avisar(
            tipo="detalle",
            paso="linea_tiempo",
            datos={
                "texto": texto[:200],
                "avance": float(snap.get("progreso_ponderado") or 0.0),
                "metricas": {"snapshot_json": json.dumps(snap, ensure_ascii=False)},
            },
        )

    def _emitir_ia_avance(
        paso_id: str,
        *,
        tarea: str,
        etapa_id: str,
        seccion: str | None = None,
        ok: bool = True,
        duracion_ms: int = 0,
        tokens_entrada: int = 0,
        tokens_salida: int = 0,
        palabras: int = 0,
        detalle_subpaso: str | None = None,
        proveedor_step: str | None = None,
        modelo_step: str | None = None,
        persistir: bool = False,
    ) -> None:
        snap = rastreador.registrar_paso(
            paso_id,
            ok=ok,
            duracion_ms=duracion_ms,
            tokens_entrada=tokens_entrada,
            tokens_salida=tokens_salida,
            etapa_id=etapa_id,
        )
        if avisar is None:
            return
        tarea = _normalizar_tarea(tarea)
        avisar(
            tipo="ia_avance",
            paso=tarea,
            datos={
                "tarea": tarea,
                "seccion": seccion,
                "proveedor": proveedor_step or prov_nombre_id,
                "modelo": modelo_step or modelo,
                "tokens_salida": int(tokens_salida),
                "palabras": int(palabras),
                "transcurrido_ms": int(duracion_ms),
                "paso_indice": snap["paso_indice"],
                "pasos_totales_estimados": snap["pasos_totales_estimados"],
                "progreso_ponderado": snap["progreso_ponderado"],
                "eta_p50_segundos": snap["eta_p50_segundos"],
                "eta_p85_segundos": snap["eta_p85_segundos"],
                "etiqueta_eta": snap["etiqueta_eta"],
                "detalle_subpaso": detalle_subpaso,
                "etapas": snap["etapas"],
            },
        )
        if persistir:
            _emitir_snapshot(snap, texto=detalle_subpaso or f"Avance IA: {tarea}")

    if hasattr(pasarela, "generar") and avisar is not None:
        snap_ini = rastreador.snapshot_actual()
        avisar(
            tipo="ia_avance",
            paso="inicio",
            datos={
                "tarea": "explicar_planes" if datos.get("planes") else "analista_argentina",
                "seccion": None,
                "proveedor": prov_nombre_id,
                "modelo": modelo,
                "tokens_salida": 0,
                "palabras": 0,
                "transcurrido_ms": 0,
                "paso_indice": snap_ini["paso_indice"],
                "pasos_totales_estimados": snap_ini["pasos_totales_estimados"],
                "progreso_ponderado": snap_ini["progreso_ponderado"],
                "eta_p50_segundos": snap_ini["eta_p50_segundos"],
                "eta_p85_segundos": snap_ini["eta_p85_segundos"],
                "etiqueta_eta": snap_ini["etiqueta_eta"],
                "detalle_subpaso": f"Estimado inicial: {snap_ini['etiqueta_rango']}",
                "etapas": snap_ini["etapas"],
            },
        )
        _emitir_snapshot(snap_ini, texto=f"Línea de tiempo iniciada ({snap_ini['etiqueta_rango']})")

    informes: dict[str, dict] = {}
    fuentes_por_a: dict[str, list[str]] = {}
    errores_analistas: list[str] = []
    planes_resuelto = False

    def _correr_planes() -> tuple[list[str], str | None]:
        rastreador.iniciar_etapa("planes")
        try:
            parr = agentes.explicar_planes(datos["planes"], sesion, log)
            return parr, None
        except Exception as exc:
            log_ia.warning("Análisis IA: explicar_planes falló: %s", exc)
            return [], str(exc)

    def _correr_lectores() -> tuple[dict[str, Any] | None, str | None]:
        if not tiene_dossier_con_ejes or dossier_para_huella is None:
            return None, None
        rastreador.iniciar_etapa("observatorio_lectores")
        ejes_tot = max(1, len(ejes_dossier))
        cont_lectores = {"n": 0}
        cerrojo_lec = sesion._lock

        def _on_eje_inicio(eid: str, texto_eje: str) -> None:
            if avisar is not None:
                avisar(tipo="detalle", paso="observatorio", datos={"texto": texto_eje})

        def _on_eje_fin(info_eje: dict[str, Any]) -> None:
            with cerrojo_lec:
                cont_lectores["n"] += 1
                idx_l = cont_lectores["n"]
            eid = str(info_eje.get("eje") or "")
            uso_l = info_eje.get("uso") or {}
            t_sal_l = int(uso_l.get("salida") or 0)
            _emitir_ia_avance(
                f"lector:{eid}",
                tarea="lector_noticias",
                etapa_id="observatorio_lectores",
                ok=bool(info_eje.get("ok")),
                duracion_ms=int(info_eje.get("duracion_ms") or 0),
                tokens_entrada=int(uso_l.get("entrada") or 0),
                tokens_salida=t_sal_l,
                palabras=int(t_sal_l * 0.7),
                detalle_subpaso=f"Observatorio: eje {idx_l}/{ejes_tot} ({eid})",
                proveedor_step=info_eje.get("proveedor") or prov_nombre_id,
                modelo_step=info_eje.get("modelo") or modelo,
                persistir=False,
            )

        try:
            res_l = observatorio_ia.leer_dossier_con_lectores(
                dossier_para_huella["contenido"],
                pasarela,
                base=None,
                repo_obs=None,
                analisis_id=None,
                dossier_id=None,
                documentos_por_tag=documentos_por_tag,
                modelo_cache=modelo,
                reutilizar=True,
                progreso_cb=_on_eje_inicio,
                eje_completado_cb=_on_eje_fin,
                cache_por_eje=cache_por_eje_obs,
                persistir=False,
                max_trabajadores=1 if es_local else 4,
            )
            return res_l, None
        except Exception as exc:
            log_ia.warning("Observatorio: los lectores fallaron (%s).", exc)
            return None, str(exc)

    lectores_obs: dict[str, Any] | None = None
    err_lectores: str | None = None

    with ThreadPoolExecutor(max_workers=1 if es_local else 2) as grupo_t0:
        fut_planes = grupo_t0.submit(_correr_planes) if datos.get("planes") else None
        fut_lectores = grupo_t0.submit(_correr_lectores) if tiene_dossier_con_ejes else None

        if fut_planes is not None:
            parr, err_p = fut_planes.result()
            ent, sal, dur, costo_s, p_s, m_s = _uso_de_roles(sesion.registro, ("planes",))
            if err_p is None and parr:
                _registrar_y_notificar(
                    repo,
                    analisis_id,
                    "planes",
                    "lista",
                    contenido={"parrafos": parr},
                    proveedor=p_s or prov_nombre_id,
                    modelo=m_s or modelo,
                    duracion_ms=dur,
                    tokens_entrada=ent,
                    tokens_salida=sal,
                    costo_usd=str(costo_s),
                    notificar_fn=notificar_seccion,
                )
            else:
                _registrar_y_notificar(
                    repo,
                    analisis_id,
                    "planes",
                    "fallida",
                    contenido={"parrafos": []},
                    proveedor=p_s or prov_nombre_id,
                    modelo=m_s or modelo,
                    motivo=err_p or "La IA no entregó explicación de los planes.",
                    duracion_ms=dur,
                    tokens_entrada=ent,
                    tokens_salida=sal,
                    costo_usd=str(costo_s),
                    notificar_fn=notificar_seccion,
                )
            _emitir_ia_avance(
                "planes",
                tarea="explicar_planes",
                etapa_id="planes",
                seccion="planes",
                ok=(err_p is None and bool(parr)),
                duracion_ms=dur,
                tokens_entrada=ent,
                tokens_salida=sal,
                palabras=sum(len(str(x).split()) for x in (parr or ())),
                detalle_subpaso="Explicación de planes completada",
                proveedor_step=p_s or prov_nombre_id,
                modelo_step=m_s or modelo,
                persistir=True,
            )
            planes_resuelto = True

        if fut_lectores is not None:
            lectores_obs, err_lectores = fut_lectores.result()
            rastreador.cerrar_etapa("observatorio_lectores")
            _emitir_snapshot(
                rastreador.snapshot_actual(),
                texto="Lectura del Observatorio completada",
            )

    if not planes_resuelto:
        _registrar_y_notificar(
            repo,
            analisis_id,
            "planes",
            "no_disponible",
            motivo="No hay planes generados para explicar.",
            notificar_fn=notificar_seccion,
        )

    # Persistencia de hechos en hilo principal tras t=0
    hechos_validos: list[dict[str, Any]] = []
    if lectores_obs is not None:
        hechos_validos = list(lectores_obs.get("hechos_validos") or ())
        desc_obs = list(lectores_obs.get("hechos_descartados") or ())
        avisos_obs = list(lectores_obs.get("avisos") or ())
        log_ia.info(
            "Observatorio t=0: hechos_validos=%d, descartados=%d, llamadas=%d, reutilizados=%d, avisos=%d",
            len(hechos_validos),
            len(desc_obs),
            int(lectores_obs.get("llamadas") or 0),
            int(lectores_obs.get("reutilizados") or 0),
            len(avisos_obs),
        )
        log(
            f"Observatorio lectores: {len(hechos_validos)} hechos válidos, "
            f"{len(desc_obs)} descartados, {len(avisos_obs)} avisos."
        )
        for av in avisos_obs:
            log_ia.warning("Observatorio aviso: %s", av)
        lote_hechos = lectores_obs.get("registros_bd") or ()
        if lote_hechos and base_obs is not None and repo_obs is not None and dossier_para_huella is not None:
            try:
                repo_obs.guardar_lote_hechos(
                    base_obs,
                    analisis_id=analisis_id,
                    dossier_id=dossier_para_huella["id"],
                    registros=lote_hechos,
                )
            except Exception as exc:
                log_ia.warning("Observatorio: no se pudieron guardar los hechos (%s).", exc)
        titulos_obs = _titulos_desde_hechos(hechos_validos)
        if titulos_obs:
            titulos.update(titulos_obs)
            with sesion._lock:
                sesion.urls.update(titulos_obs)

    hechos_map: dict[str, dict[str, Any]] = {h["codigo"]: h for h in hechos_validos if h.get("codigo")}
    hechos_arg: dict[str, dict[str, Any]] | None = hechos_map or None

    # Etapa t=1: los 4 analistas (alimentados por hechos/agenda de sus ejes) + Pensador/Crítico en paralelo
    for rol_a, info_a in cache_analistas.items():
        if rol_a in agentes.ANALISTAS:
            informes[rol_a] = info_a["contenido"]
            f_val = info_a.get("fuentes") or ()
            if isinstance(f_val, dict):
                titulos.update(f_val)
                fuentes_por_a[rol_a] = list(f_val.keys())
            else:
                fuentes_por_a[rol_a] = list(f_val)

    analistas_faltantes = [r for r in agentes.ANALISTAS if r not in informes]

    def _correr_analista(rol_a: str) -> tuple[dict | None, str | None]:
        try:
            ctx_rol = _contexto_analista_con_observatorio(foto_compacta, rol_a, hechos_validos, agenda_dossier)
            resp = sesion.pedir(rol_a, agentes.ANALISTAS[rol_a], ctx_rol, "entregar_informe", buscar=True)
            return resp, None
        except Exception as exc:
            log_ia.warning("Análisis IA: %s falló: %s", rol_a, exc)
            return None, str(exc)

    def _correr_pensador() -> dict[str, Any] | None:
        if not hechos_validos:
            return None
        try:
            return observatorio_ia.pensar_sobre_dossier(
                hechos_validos=hechos_validos,
                foto_compacta=foto_compacta,
                agenda=agenda_dossier,
                tesis_anterior=tesis_anterior,
                series_disponibles=series_disponibles,
                disponibles=disponibles_obs,
                pasarela=pasarela,
            )
        except Exception as exc:
            log_ia.warning("Observatorio: el pensador falló (%s).", exc)
            return {
                "tesis": None,
                "revision": None,
                "estado": "fallida",
                "motivo": str(exc)[:250],
                "quitadas": 0,
                "avisos": [str(exc)],
                "uso": {"entrada": 0, "salida": 0, "busquedas": 0},
                "costo_usd": 0.0,
                "proveedor": None,
                "modelo": None,
            }

    pensamiento_obs: dict[str, Any] | None = None
    rastreador.iniciar_etapa("analistas")
    if hechos_validos:
        rastreador.iniciar_etapa("observatorio_vision")
    with ThreadPoolExecutor(max_workers=1 if es_local else 5) as grupo_t1:
        fut_a_nombre: dict[Any, str] = {}
        for rol_a in analistas_faltantes:
            fut_a_nombre[grupo_t1.submit(_correr_analista, rol_a)] = rol_a
        if hechos_validos:
            fut_a_nombre[grupo_t1.submit(_correr_pensador)] = "__pensador__"

        for fut in as_completed(fut_a_nombre):
            clave = fut_a_nombre[fut]
            if clave == "__pensador__":
                pensamiento_obs = fut.result()
                uso_v = (pensamiento_obs or {}).get("uso") or {}
                _emitir_ia_avance(
                    "vision",
                    tarea="pensador",
                    etapa_id="observatorio_vision",
                    seccion="vision",
                    ok=bool((pensamiento_obs or {}).get("estado") in ("lista", "parcial")),
                    duracion_ms=int((pensamiento_obs or {}).get("duracion_ms") or 0),
                    tokens_entrada=int(uso_v.get("entrada") or 0),
                    tokens_salida=int(uso_v.get("salida") or 0),
                    palabras=int(int(uso_v.get("salida") or 0) * 0.7),
                    detalle_subpaso="Visión económica del Observatorio",
                    proveedor_step=(pensamiento_obs or {}).get("proveedor") or prov_nombre_id,
                    modelo_step=(pensamiento_obs or {}).get("modelo") or modelo,
                    persistir=True,
                )
            else:
                res_a, err_a = fut.result()
                ent_a, sal_a, dur_a, _, p_a, m_a = _uso_de_roles(sesion.registro, (clave,))
                if res_a is not None:
                    informes[clave] = res_a
                    titulos.update(sesion.urls)
                    f_list = list(
                        dict.fromkeys(u for u in map(sin_seguimiento, res_a.get("fuentes", ())) if u in sesion.urls)
                    )
                    fuentes_por_a[clave] = f_list
                    if hasattr(repo, "guardar_resultado_analista"):
                        repo.guardar_resultado_analista(
                            analisis_id,
                            clave,
                            res_a,
                            _fuentes_de(titulos, f_list),
                        )
                elif err_a:
                    errores_analistas.append(f"{clave}: {err_a}")
                _emitir_ia_avance(
                    clave,
                    tarea=clave,
                    etapa_id="analistas",
                    ok=(res_a is not None),
                    duracion_ms=dur_a,
                    tokens_entrada=ent_a,
                    tokens_salida=sal_a,
                    palabras=int(sal_a * 0.7),
                    detalle_subpaso=f"Analista completado: {clave}",
                    proveedor_step=p_a or prov_nombre_id,
                    modelo_step=m_a or modelo,
                    persistir=False,
                )
    rastreador.cerrar_etapa("analistas")
    _emitir_snapshot(rastreador.snapshot_actual(), texto="Analistas especializados completados")

    # 3b. Sección `vision`: la tesis del Observatorio, si hubo material (`15/04` §2.4)
    tesis_para_estratega: dict[str, Any] | None = None
    if not tiene_dossier_con_ejes:
        if repo_obs is None or base_obs is None:
            mot_sin_dos = "El Observatorio está apagado o no tiene documentos de este período."
        elif docs_tot_obs == 0:
            mot_sin_dos = (
                "No hay noticias descargadas en el Observatorio. Actualizá noticias primero y volvé a analizar."
            )
        else:
            mot_sin_dos = (
                "Hay documentos guardados en el Observatorio, pero ninguno clasificó en ejes para esta ventana."
            )
        log_ia.info(
            "Observatorio visión no disponible: docs_tot=%d, ejes_dossier=%d (%s)",
            docs_tot_obs,
            len(ejes_dossier),
            mot_sin_dos,
        )
        _registrar_y_notificar(
            repo,
            analisis_id,
            "vision",
            "no_disponible",
            motivo=mot_sin_dos,
            notificar_fn=notificar_seccion,
        )
    elif lectores_obs is None:
        mot_err_lec = (err_lectores or "Los lectores del Observatorio no pudieron completar el período.")[:250]
        log_ia.warning("Observatorio visión fallida en lectores: %s", mot_err_lec)
        _registrar_y_notificar(
            repo,
            analisis_id,
            "vision",
            "fallida" if err_lectores else "no_disponible",
            motivo=mot_err_lec,
            notificar_fn=notificar_seccion,
        )
    elif pensamiento_obs is None:
        ent_l = int(lectores_obs.get("uso", {}).get("entrada", 0))
        sal_l = int(lectores_obs.get("uso", {}).get("salida", 0))
        costo_l = Decimal(str(lectores_obs.get("costo_usd", 0)))
        avisos_l = [str(a) for a in (lectores_obs.get("avisos") or ()) if str(a).strip()]
        desc_l = list(lectores_obs.get("hechos_descartados") or ())
        if avisos_l and not desc_l:
            estado_sin_hechos = "fallida"
            mot_sin_hechos = avisos_l[0][:250]
            log_ia.warning("Observatorio visión fallida: %s", mot_sin_hechos)
        elif desc_l:
            estado_sin_hechos = "no_disponible"
            cont_m: dict[str, int] = {}
            for hd in desc_l:
                m = str(hd.get("motivo") or "otro")
                cont_m[m] = cont_m.get(m, 0) + 1
            resumen_m = ", ".join(f"{k}={v}" for k, v in sorted(cont_m.items()))
            mot_sin_hechos = (
                f"Se extrajeron {len(desc_l)} hechos pero ninguno pasó la verificación estricta de citas/cifras "
                f"({resumen_m})."
            )[:250]
            log_ia.warning("Observatorio visión sin hechos válidos: %s", mot_sin_hechos)
        else:
            estado_sin_hechos = "no_disponible"
            mot_sin_hechos = "Sin hechos verificados en los documentos de este período."
            log_ia.info("Observatorio visión registrada: estado=%s, motivo=%s", estado_sin_hechos, mot_sin_hechos)
        _registrar_y_notificar(
            repo,
            analisis_id,
            "vision",
            estado_sin_hechos,
            proveedor=prov_nombre_id,
            modelo=modelo,
            motivo=mot_sin_hechos,
            tokens_entrada=ent_l,
            tokens_salida=sal_l,
            costo_usd=str(costo_l),
            notificar_fn=notificar_seccion,
        )
    else:
        estado_vision = pensamiento_obs["estado"]
        for av_p in pensamiento_obs.get("avisos") or ():
            log_ia.warning("Observatorio pensador aviso: %s", av_p)
        log_ia.info(
            "Observatorio visión registrada: estado=%s, motivo=%s",
            estado_vision,
            pensamiento_obs.get("motivo"),
        )
        if estado_vision in ("lista", "parcial"):
            tesis_para_estratega = pensamiento_obs["tesis"]
            if base_obs is not None:
                try:
                    tesis_anterior_id = (tesis_anterior or {}).get("id")
                    repo_obs.guardar_tesis(
                        base_obs,
                        pensamiento_obs["tesis"],
                        analisis_id=analisis_id,
                        corrida_id=corrida_id,
                        dossier_id=dossier_para_huella["id"] if dossier_para_huella else None,
                        tesis_anterior_id=tesis_anterior_id,
                        fecha=str(datos.get("fecha") or ""),
                        estado=estado_vision,
                        revision=pensamiento_obs.get("revision"),
                        quitadas=int(pensamiento_obs.get("quitadas") or 0),
                        proveedor=pensamiento_obs.get("proveedor"),
                        modelo=pensamiento_obs.get("modelo"),
                        huella=h_txt,
                    )
                except Exception as exc:
                    log_ia.warning("Observatorio: no se pudo guardar la tesis (%s).", exc)
        ent_vis = int(lectores_obs.get("uso", {}).get("entrada", 0)) + int(
            pensamiento_obs.get("uso", {}).get("entrada", 0)
        )
        sal_vis = int(lectores_obs.get("uso", {}).get("salida", 0)) + int(
            pensamiento_obs.get("uso", {}).get("salida", 0)
        )
        costo_vis = Decimal(str(lectores_obs.get("costo_usd", 0))) + Decimal(str(pensamiento_obs.get("costo_usd") or 0))
        _registrar_y_notificar(
            repo,
            analisis_id,
            "vision",
            estado_vision,
            contenido=(
                {"tesis": pensamiento_obs["tesis"], "revision": pensamiento_obs.get("revision")}
                if estado_vision in ("lista", "parcial")
                else None
            ),
            proveedor=pensamiento_obs.get("proveedor") or prov_nombre_id,
            modelo=pensamiento_obs.get("modelo") or modelo,
            motivo=pensamiento_obs.get("motivo"),
            tokens_entrada=ent_vis,
            tokens_salida=sal_vis,
            costo_usd=str(costo_vis),
            quitadas=int(pensamiento_obs.get("quitadas") or 0),
            notificar_fn=notificar_seccion,
        )

    if not informes:
        motivo_tot = "; ".join(errores_analistas or ("Ningún analista respondió.",))[:250]
        for sec in ("resumen", "argentina", "mundo", "que_vigilar", "costos", "propuesta"):
            _registrar_y_notificar(
                repo,
                analisis_id,
                sec,
                "fallida",
                proveedor=prov_nombre_id,
                modelo=modelo,
                motivo=motivo_tot,
                notificar_fn=notificar_seccion,
            )
        sesion.guardar(corrida_id)
        snap_sin = rastreador.finalizar_snapshot()
        _emitir_snapshot(snap_sin, texto="Análisis IA finalizado sin analistas")
        estado_prev = "parcial" if repo.leer_analisis(corrida_id, version)["secciones_listas"] > 0 else "fallido"
        log_ia.error("Análisis IA #%s cerrado con estado=%s (sin analistas): %s", analisis_id, estado_prev, motivo_tot)
        repo.cerrar_analisis(analisis_id, estado_prev, str(Decimal(str(sesion.costo()))))
        return repo.leer_analisis(corrida_id, version)

    if cancelado and cancelado():
        sesion.guardar(corrida_id)
        repo.cerrar_analisis(analisis_id, "cancelado", str(Decimal(str(sesion.costo()))))
        return repo.leer_analisis(corrida_id, version)

    # 4. Estratega -> Código acota y arma variante -> Revisor -> Guarda `propuesta` apenas cierra
    ajustes_finales: list[dict] = []
    razonamiento_p: list[str] = []
    riesgos_p: list[str] = []
    veredicto_p: str | None = None
    objeciones_p: list[str] = []
    recortes_p: list[str] = []
    propuesta_ok = False
    motivo_propuesta: str | None = None
    filas_cartera = base_filas
    propuesta_cruda: dict[str, Any] = {"ajustes": [], "razonamiento": [], "riesgos": []}

    # 4a. Tesis compacta para el estratega y el revisor, solo si el Observatorio produjo una (`15/04` §2.2-2.3)
    tesis_compacta_estratega: dict[str, Any] | None = None
    escenario_adverso_estratega: dict[str, Any] | None = None
    implicancias_base_estratega: dict[str, str] = {}
    if tesis_para_estratega is not None:
        tesis_compacta_estratega = {
            "ejes": [
                {"eje": e.get("eje"), "estado": e.get("estado"), "conviccion": e.get("conviccion")}
                for e in tesis_para_estratega.get("ejes") or ()
            ],
            "escenarios": [
                {
                    "nombre": e.get("nombre"),
                    "implicancias": [
                        {"clase": i.get("clase"), "efecto": i.get("efecto")} for i in e.get("implicancias") or ()
                    ],
                }
                for e in tesis_para_estratega.get("escenarios") or ()
            ],
            "senales": list(tesis_para_estratega.get("senales") or ()),
        }
        for e in tesis_para_estratega.get("escenarios") or ():
            if e.get("nombre") == "base":
                implicancias_base_estratega = {i.get("clase"): i.get("efecto") for i in e.get("implicancias") or ()}
            if e.get("nombre") == "adverso":
                escenario_adverso_estratega = e

    def _clase_de_objetivo(objetivo: str) -> str | None:
        if objetivo in CLASES_CARTERA:
            return objetivo
        for f in base_filas:
            if f.get("ticker") == objetivo:
                return f.get("clase")
        return None

    def _marcar_coherencia(ajustes_marcar: list[dict]) -> None:
        if not implicancias_base_estratega:
            return
        for a in ajustes_marcar:
            clase = _clase_de_objetivo(str(a.get("objetivo") or ""))
            efecto = implicancias_base_estratega.get(clase) if clase else None
            delta = float(a.get("delta_pp") or 0)
            if (efecto == "perjudica" and delta > 0) or (efecto == "favorece" and delta < 0):
                a["contradice_tesis"] = True

    catalogo_ev = construir_catalogo(
        tesis_para_estratega,
        hechos_validos,
        disponibles,
        base_filas=base_filas,
        ejes_meta=_arma_ejes_meta(),
    )
    bloque_ev = formatear_bloque_evidencia(catalogo_ev)
    usar_enum_esquema = True
    if cfg_pas is not None and getattr(cfg_pas, "proveedores", None):
        cfg_prov = cfg_pas.proveedores.get(prov_nombre_id)
        if cfg_prov is not None:
            usar_enum_esquema = bool(getattr(cfg_prov, "esquema_enum", True))
    esquema_est = agentes.esquema_proponer(catalogo_ev.ids_citables, usar_enum=usar_enum_esquema)

    def _evaluar_y_reparar_evidencia(ajustes_crudos: list[dict]) -> list[tuple[dict, Any]]:
        evaluados = [(aj, validar_ajuste(aj, catalogo_ev)) for aj in ajustes_crudos]
        indices_sin = [i for i, (_, res_e) in enumerate(evaluados) if res_e.estado == "sin_respaldo"]
        if indices_sin and not es_legada and hasattr(pasarela, "generar") and not _tope_agotado_pasarela(pasarela):
            pendientes = [
                {
                    "indice": i,
                    "objetivo": str(evaluados[i][0].get("objetivo") or ""),
                    "delta_pp": float(evaluados[i][0].get("delta_pp") or 0.0),
                    "motivo": str(evaluados[i][0].get("motivo") or ""),
                }
                for i in indices_sin
            ]
            try:
                resp_rep = sesion.pedir(
                    "estratega_evidencia",
                    agentes.SISTEMA_ESTRATEGA_BASE
                    + "\n- Indicá el id exacto del bloque de evidencia que respalda cada ajuste.",
                    f"{bloque_ev}\n\nAjustes sin evidencia válida:\n{json.dumps(pendientes, ensure_ascii=False)}",
                    "reparar_evidencia",
                    "medium",
                    esquema=agentes.esquema_reparar_evidencia(catalogo_ev.ids_citables, usar_enum=usar_enum_esquema),
                )
                por_idx = {
                    int(item["indice"]): list(item.get("evidencia") or ())
                    for item in (resp_rep.get("ajustes") or ())
                    if isinstance(item, dict) and "indice" in item
                }
                nuevos_ev = []
                for idx_e, (aj_e, res_e) in enumerate(evaluados):
                    if idx_e in por_idx and res_e.estado == "sin_respaldo":
                        aj_copia = dict(aj_e)
                        aj_copia["evidencia"] = por_idx[idx_e]
                        nuevos_ev.append((aj_copia, validar_ajuste(aj_copia, catalogo_ev)))
                    else:
                        nuevos_ev.append((aj_e, res_e))
                evaluados = nuevos_ev
            except Exception as exc_rep:
                log_ia.warning("Análisis IA: reparación de evidencia omitida (%s).", exc_rep)
        return evaluados

    rastreador.iniciar_etapa("propuesta")
    try:
        limites_json = json.dumps(perfil["limites"], ensure_ascii=False)
        pedido_est = (
            f"{bloque_ev}\n\n"
            f"{foto_compacta}\n\nInformes de los analistas:\n{json.dumps(informes, ensure_ascii=False)}\n\n"
            f"Cartera por reglas: {json.dumps([(f['ticker'], f['clase'], round(f['peso'], 1)) for f in base_filas])}\n"
            f"Límites que el código aplica siempre: {limites_json}"
            + (
                f"\n\nTesis del Observatorio: {json.dumps(tesis_compacta_estratega, ensure_ascii=False)}"
                if tesis_compacta_estratega is not None
                else ""
            )
        )
        sistema_est = agentes.SISTEMA_ESTRATEGA_BASE + (
            "\n- Cada ajuste debe citar al menos un ID exacto del bloque 'Evidencia que podés citar' en el campo "
            "evidencia (y opcionalmente repetirlo en motivo como [[id]] o {{id}})."
        )
        propuesta_cruda = sesion.pedir("estratega", sistema_est, pedido_est, "proponer", "high", esquema=esquema_est)
        ajustes_orig = list(propuesta_cruda.get("ajustes") or ())
        evaluados_ev = _evaluar_y_reparar_evidencia(ajustes_orig)
        ajustes_todos = [aj for aj, _ in evaluados_ev]
        _marcar_coherencia(ajustes_todos)
        exigir_estricto = (hasattr(pasarela, "generar") and not es_legada) or (tesis_para_estratega is not None)
        ajustes_validos = [aj for aj, res_e in evaluados_ev if (res_e.estado == "ok" or not exigir_estricto)]
        propuesta_cruda["ajustes"] = ajustes_validos
        filas_cartera, recortes_cand, recortes_detalle = armar_detallado(ajustes_validos)

        revision = sesion.pedir(
            "riesgo",
            agentes.SISTEMA_REVISOR_RIESGO_BASE
            + (
                "\n- Evaluá específicamente el impacto del escenario adverso de la tesis sobre la propuesta."
                if escenario_adverso_estratega is not None
                else ""
            ),
            f"{pedido_est}\n\nPropuesta: {json.dumps(propuesta_cruda, ensure_ascii=False)}\n"
            f"Cartera resultante: {json.dumps([(f['ticker'], round(f['peso'], 1)) for f in filas_cartera])}\n"
            f"Recortes del código: {json.dumps(recortes_cand, ensure_ascii=False)}"
            + (
                f"\n\nEscenario adverso de la tesis: {json.dumps(escenario_adverso_estratega, ensure_ascii=False)}"
                if escenario_adverso_estratega is not None
                else ""
            ),
            "revisar",
            "high",
        )
        veredicto_p = revision["veredicto"]
        if veredicto_p == "observar":
            objeciones_p = list(revision.get("objeciones") or ())
            propuesta_cruda = sesion.pedir(
                "estratega_revision",
                sistema_est,
                f"{pedido_est}\n\nTu propuesta anterior: {json.dumps(propuesta_cruda, ensure_ascii=False)}\n"
                f"Objeciones del revisor: {json.dumps(objeciones_p, ensure_ascii=False)}\n"
                "Corrige o mantén, explicando por qué.",
                "proponer",
                "high",
                esquema=esquema_est,
            )
            evaluados_ev = _evaluar_y_reparar_evidencia(list(propuesta_cruda.get("ajustes") or ()))
            ajustes_todos = [aj for aj, _ in evaluados_ev]
            _marcar_coherencia(ajustes_todos)
            ajustes_validos = [aj for aj, res_e in evaluados_ev if (res_e.estado == "ok" or not exigir_estricto)]
            propuesta_cruda["ajustes"] = ajustes_validos
            filas_cartera, recortes_cand, recortes_detalle = armar_detallado(ajustes_validos)

        recortes_p = list(recortes_cand)
        ajustes_finales = list(propuesta_cruda.get("ajustes") or ())
        q_prop = 0
        for aj in ajustes_todos:
            limp, mal = agentes.completar(aj.get("motivo", ""), disponibles, hechos_validos=hechos_arg)
            aj["motivo"] = limp or "Ajuste propuesto por la IA"
            q_prop += len(mal)

        if hasattr(repo, "guardar_propuestas_ia") and evaluados_ev:
            filas_prop_bd: list[dict[str, Any]] = []
            for aj_ev, res_ev in evaluados_ev:
                obj_p = str(aj_ev.get("objetivo") or "")
                grupo_p = str(aj_ev.get("grupo") or "")
                pedido_pp = float(aj_ev.get("delta_pp") or 0.0)
                ev_lista = [
                    {
                        "id": it_id,
                        "tipo": catalogo_ev.por_id[it_id].tipo,
                        "titulo": catalogo_ev.por_id[it_id].titulo,
                    }
                    for it_id in res_ev.validos
                    if it_id in catalogo_ev.por_id
                ]
                tipo_obj = _tipo_objetivo_propuesta(obj_p, perfil, datos)
                det_match = next(
                    (
                        d
                        for d in recortes_detalle
                        if d.get("objetivo") == obj_p and (str(d.get("grupo") or "") == grupo_p or not d.get("grupo"))
                    ),
                    None,
                )
                limite_p: dict[str, Any] | None = None
                if res_ev.estado == "sin_respaldo":
                    est_p = "sin_respaldo"
                    aplicable_pp = 0.0
                elif det_match and det_match.get("tipo") == "fuera_de_cartera":
                    est_p = "fuera_de_cartera"
                    aplicable_pp = 0.0
                elif det_match and det_match.get("tipo") in ("banda_instrumento", "banda_clase"):
                    est_p = "acotada"
                    aplicable_pp = float(det_match["aplicado_pp"])
                    limite_p = {"tipo": det_match["tipo"], "valor": det_match["limite"]}
                elif aj_ev.get("contradice_tesis"):
                    est_p = "contradice_tesis"
                    aplicable_pp = pedido_pp
                else:
                    est_p = "aplicable"
                    aplicable_pp = pedido_pp
                filas_prop_bd.append(
                    {
                        "origen": "analisis",
                        "consulta_id": None,
                        "grupo": grupo_p,
                        "objetivo": obj_p,
                        "tipo_objetivo": tipo_obj,
                        "pedido_pp": pedido_pp,
                        "aplicable_pp": aplicable_pp,
                        "motivo": str(aj_ev.get("motivo") or ""),
                        "evidencia": ev_lista,
                        "estado": est_p,
                        "limite": limite_p,
                    }
                )
            guardadas_p = repo.guardar_propuestas_ia(corrida_id, version, filas_prop_bd)
            if avisar is not None:
                for pr_g in guardadas_p:
                    avisar(
                        tipo="propuesta_lista",
                        paso=f"propuesta:{pr_g['id']}",
                        datos={"propuesta_id": pr_g["id"], "estado": pr_g["estado"]},
                    )
        razonamiento_p, q_r = agentes.limpiar_objeto_seccion(
            {"r": list(propuesta_cruda.get("razonamiento") or ())}, disponibles, hechos_validos=hechos_arg
        )
        riesgos_p, q_rp = agentes.limpiar_objeto_seccion(
            {"r": list(propuesta_cruda.get("riesgos") or ())}, disponibles, hechos_validos=hechos_arg
        )
        obj_limp, q_o = agentes.limpiar_objeto_seccion({"r": objeciones_p}, disponibles, hechos_validos=hechos_arg)
        q_prop += q_r + q_rp + q_o

        variante = _armar_variante(repo, datos, perfil, base_filas, filas_cartera, recortes_p, ajustes_finales)
        repo.guardar_variante_analisis(analisis_id, variante)
        ent, sal, dur, costo_s, p_s, m_s = _uso_de_roles(
            sesion.registro, ("estratega", "estratega_evidencia", "riesgo", "estratega_revision")
        )
        _registrar_y_notificar(
            repo,
            analisis_id,
            "propuesta",
            "lista",
            contenido={
                "ajustes": variante["ajustes"],
                "razonamiento": razonamiento_p["r"],
                "riesgos": riesgos_p["r"],
                "veredicto": veredicto_p,
                "objeciones": obj_limp["r"],
                "recortes": recortes_p,
            },
            proveedor=p_s or prov_nombre_id,
            modelo=m_s or modelo,
            duracion_ms=dur,
            tokens_entrada=ent,
            tokens_salida=sal,
            costo_usd=str(costo_s),
            quitadas=q_prop,
            notificar_fn=notificar_seccion,
        )
        propuesta_ok = True
    except Exception as exc:
        motivo_propuesta = str(exc)[:250]
        ent, sal, dur, costo_s, p_s, m_s = _uso_de_roles(
            sesion.registro, ("estratega", "estratega_evidencia", "riesgo", "estratega_revision")
        )
        _registrar_y_notificar(
            repo,
            analisis_id,
            "propuesta",
            "fallida",
            proveedor=p_s or prov_nombre_id,
            modelo=m_s or modelo,
            motivo=motivo_propuesta,
            duracion_ms=dur,
            tokens_entrada=ent,
            tokens_salida=sal,
            costo_usd=str(costo_s),
            notificar_fn=notificar_seccion,
        )
        filas_cartera = base_filas

    if not propuesta_ok:
        variante_base = _armar_variante(repo, datos, perfil, base_filas, base_filas, [], [])
        repo.guardar_variante_analisis(analisis_id, variante_base)

    ent_p, sal_p, dur_p, _, p_p, m_p = _uso_de_roles(sesion.registro, ("estratega", "riesgo", "estratega_revision"))
    _emitir_ia_avance(
        "propuesta",
        tarea="estratega",
        etapa_id="propuesta",
        seccion="propuesta",
        ok=propuesta_ok,
        duracion_ms=dur_p,
        tokens_entrada=ent_p,
        tokens_salida=sal_p,
        palabras=int(sal_p * 0.7),
        detalle_subpaso="Propuesta y revisión de riesgo",
        proveedor_step=p_p or prov_nombre_id,
        modelo_step=m_p or modelo,
        persistir=True,
    )

    # 5. Redacción y verificación en paralelo de las 5 secciones restantes
    disponibles.update(
        {f"cartera.{f['ticker']}.peso": (f"{num(f['peso'], 1)}%", f"peso de {f['ticker']}") for f in filas_cartera}
    )
    material_base = (
        f"{foto_compacta}\n\n"
        f"Informes: {json.dumps(informes, ensure_ascii=False)}\n\n"
        f"Propuesta final: {json.dumps(propuesta_cruda, ensure_ascii=False)}\n"
        "Cartera final: "
        f"{json.dumps([(f['ticker'], round(f['peso'], 1), f['motivo']) for f in filas_cartera], ensure_ascii=False)}"
    )

    urls_por_seccion = {
        "resumen": [],
        "argentina": list(
            dict.fromkeys([*fuentes_por_a.get("analista_argentina", ()), *fuentes_por_a.get("analista_renta_fija", ())])
        ),
        "mundo": list(
            dict.fromkeys([*fuentes_por_a.get("analista_mundo", ()), *fuentes_por_a.get("analista_acciones", ())])
        ),
        "que_vigilar": [],
        "costos": [],
    }

    secciones_redactor = ("resumen", "argentina", "mundo", "que_vigilar", "costos")
    bloque_obs_red = ""
    if tesis_para_estratega is not None or hechos_validos:
        partes_obs_r: list[str] = []
        if hechos_validos:
            hechos_comp_r = [observatorio_ia.compactar_hecho_para_pensador(h) for h in hechos_validos]
            partes_obs_r.append(f"Hechos verificados del Observatorio: {json.dumps(hechos_comp_r, ensure_ascii=False)}")
        if tesis_para_estratega is not None:
            tesis_r = {
                "panorama": tesis_para_estratega.get("panorama"),
                "ejes": [
                    {"eje": e.get("eje"), "estado": e.get("estado"), "conviccion": e.get("conviccion")}
                    for e in (tesis_para_estratega.get("ejes") or ())
                ],
                "escenarios": [
                    {
                        "nombre": e.get("nombre"),
                        "verosimilitud": e.get("verosimilitud"),
                        "narrativa": e.get("narrativa"),
                    }
                    for e in (tesis_para_estratega.get("escenarios") or ())
                ],
            }
            partes_obs_r.append(f"Tesis del Observatorio: {json.dumps(tesis_r, ensure_ascii=False)}")
        bloque_obs_red = "\n\n" + "\n\n".join(partes_obs_r)

    def _material_seccion(sec_id: str) -> str:
        mat = material_base + bloque_obs_red
        if sec_id == "que_vigilar" and (tesis_para_estratega is not None or agenda_dossier):
            extra_v: list[str] = []
            if agenda_dossier:
                extra_v.append(f"Agenda próxima: {json.dumps(list(agenda_dossier), ensure_ascii=False)}")
            if tesis_para_estratega is not None and tesis_para_estratega.get("senales"):
                senales_txt = json.dumps(list(tesis_para_estratega.get("senales") or ()), ensure_ascii=False)
                extra_v.append(f"Señales de la tesis: {senales_txt}")
            if extra_v:
                mat = mat + "\n\n" + "\n".join(extra_v)
        return mat

    rastreador.iniciar_etapa("redaccion")
    with ThreadPoolExecutor(max_workers=1 if es_local else 5) as grupo_red:
        futuros_red = {
            grupo_red.submit(
                _redactar_y_verificar_seccion,
                sesion,
                sec,
                _material_seccion(sec),
                disponibles,
                verificar_con_ia=True,
                hechos_validos=hechos_arg,
            ): sec
            for sec in secciones_redactor
        }
        for fut in as_completed(futuros_red):
            sec = futuros_red[fut]
            rol_esperado = f"redactor_{sec}"
            try:
                cont, q_cnt, meta = fut.result()
                ent, sal, dur, costo_s, p_s, m_s = _uso_de_roles(sesion.registro, (rol_esperado,))
                _registrar_y_notificar(
                    repo,
                    analisis_id,
                    sec,
                    "lista",
                    contenido=cont,
                    fuentes=_fuentes_de(titulos, urls_por_seccion[sec]),
                    proveedor=p_s or prov_nombre_id,
                    modelo=m_s or modelo,
                    duracion_ms=meta.get("duracion_ms") or dur,
                    tokens_entrada=ent,
                    tokens_salida=sal,
                    costo_usd=str(costo_s),
                    quitadas=q_cnt,
                    notificar_fn=notificar_seccion,
                )
                _emitir_ia_avance(
                    f"redaccion:{sec}",
                    tarea="redactor",
                    etapa_id="redaccion",
                    seccion=sec,
                    ok=True,
                    duracion_ms=int(meta.get("duracion_ms") or dur),
                    tokens_entrada=ent,
                    tokens_salida=sal,
                    palabras=int(sal * 0.7),
                    detalle_subpaso=f"Sección redactada: {sec}",
                    proveedor_step=p_s or prov_nombre_id,
                    modelo_step=m_s or modelo,
                    persistir=False,
                )
            except Exception as exc:
                log_ia.warning("Análisis IA: sección %s falló: %s", sec, exc)
                ent, sal, dur, costo_s, p_s, m_s = _uso_de_roles(sesion.registro, (rol_esperado,))
                _registrar_y_notificar(
                    repo,
                    analisis_id,
                    sec,
                    "fallida",
                    fuentes=_fuentes_de(titulos, urls_por_seccion[sec]),
                    proveedor=p_s or prov_nombre_id,
                    modelo=m_s or modelo,
                    motivo=str(exc)[:250],
                    duracion_ms=dur,
                    tokens_entrada=ent,
                    tokens_salida=sal,
                    costo_usd=str(costo_s),
                    notificar_fn=notificar_seccion,
                )
                _emitir_ia_avance(
                    f"redaccion:{sec}",
                    tarea="redactor",
                    etapa_id="redaccion",
                    seccion=sec,
                    ok=False,
                    duracion_ms=dur,
                    tokens_entrada=ent,
                    tokens_salida=sal,
                    palabras=0,
                    detalle_subpaso=f"Sección fallida: {sec}",
                    proveedor_step=p_s or prov_nombre_id,
                    modelo_step=m_s or modelo,
                    persistir=False,
                )

    rastreador.cerrar_etapa("redaccion")
    snap_fin = rastreador.finalizar_snapshot()
    _emitir_snapshot(snap_fin, texto=f"Línea de tiempo IA completada ({snap_fin['transcurrido_total_ms'] // 1000} s)")

    sesion.guardar(corrida_id)
    visibles = repo.leer_analisis(corrida_id, version)["secciones"]
    fallidas = [s for s in visibles if s["estado"] == "fallida"]
    listas = [s for s in visibles if s["estado"] in ("lista", "parcial")]
    if not fallidas:
        estado_final = "completo"
    elif listas:
        estado_final = "parcial"
    else:
        estado_final = "fallido"
    costo_total = str(Decimal(str(sesion.costo())))
    log_ia.info(
        "Análisis IA #%s finalizado: estado=%s, listas=%d/8, costo_usd=%s",
        analisis_id,
        estado_final,
        len(listas),
        costo_total,
    )
    repo.cerrar_analisis(analisis_id, estado_final, costo_total)
    return repo.leer_analisis(corrida_id, version)


def reintentar_seccion(
    repo: Any,
    corrida_id: int,
    version: int,
    seccion: str,
    datos: dict,
    perfil: dict,
    pasarela: Any,
    *,
    avisar: Callable[..., Any] | None = None,
    repo_obs: Any = None,
    preparar_dossier_fn: Callable[[Any, int, dict], Any] | None = None,
    perfil_hw: str | None = None,
) -> dict[str, Any]:
    """Reintenta una sección de un análisis `parcial` creando un intento nuevo (`16` D-19)."""
    actual = repo.leer_analisis(corrida_id, version)
    if not actual:
        raise ValueError("Análisis inexistente.")
    analisis_id = actual["id"]
    prov_id = getattr(pasarela, "proveedor_id", None) or actual.get("proveedor") or perfil["ia"]["proveedor"]
    parametros = agentes.ajustes_ia(perfil["ia"], prov_id)
    sesion = agentes.Sesion(pasarela, parametros, repo=repo, log=lambda _: None)

    estado_notificado = "lista"
    if seccion == "planes" and datos.get("planes"):
        parrafos = agentes.explicar_planes(datos["planes"], sesion, log=lambda _: None)
        repo.registrar_seccion_ia(
            analisis_id,
            "planes",
            "lista",
            contenido={"parrafos": parrafos},
            proveedor=prov_id,
            modelo=parametros["modelo"],
            costo_usd=str(Decimal(str(sesion.costo()))),
        )
    elif seccion in ("resumen", "argentina", "mundo", "que_vigilar", "costos"):
        disponibles = agentes.marcas(datos)
        cache_a = repo.leer_resultados_analistas(analisis_id) if hasattr(repo, "leer_resultados_analistas") else {}
        foto = agentes.construir_foto_compacta(datos, disponibles)
        material = (
            f"{foto}\n\nInformes: {json.dumps({k: v['contenido'] for k, v in cache_a.items()}, ensure_ascii=False)}"
        )
        cont, q_cnt, meta = _redactar_y_verificar_seccion(
            sesion,
            seccion,
            material,
            disponibles,
            verificar_con_ia=True,
        )
        repo.registrar_seccion_ia(
            analisis_id,
            seccion,
            "lista",
            contenido=cont,
            proveedor=prov_id,
            modelo=parametros["modelo"],
            duracion_ms=meta.get("duracion_ms"),
            costo_usd=str(Decimal(str(sesion.costo()))),
            quitadas=q_cnt,
        )
    elif seccion == "vision":
        es_local_reint = prov_id == "local"
        base_obs = getattr(repo, "conexion", None) if repo_obs is not None else None
        dossier_v = repo_obs.leer_dossier(base_obs, corrida_id, perfil="normal") if base_obs is not None else None
        if (
            base_obs is not None
            and preparar_dossier_fn is not None
            and (dossier_v is None or int(dossier_v.get("documentos") or 0) == 0)
        ):
            est_r = repo_obs.estado_observatorio(base_obs)
            if int(est_r.get("documentos_totales") or 0) > 0:
                preparar_dossier_fn(repo, corrida_id, datos)
                dossier_v = repo_obs.leer_dossier(base_obs, corrida_id, perfil="normal")
        ejes_v = ((dossier_v or {}).get("contenido") or {}).get("ejes") or {}
        if base_obs is None or dossier_v is None or not ejes_v:
            raise ValueError("No hay noticias o dossier del Observatorio para reintentar la Visión.")
        docs_tag = repo_obs.leer_documentos_por_huellas_url(base_obs, _etiquetas_dossier(dossier_v.get("contenido")))
        res_l = observatorio_ia.leer_dossier_con_lectores(
            dossier_v["contenido"],
            pasarela,
            base=base_obs,
            repo_obs=repo_obs,
            analisis_id=analisis_id,
            dossier_id=dossier_v["id"],
            documentos_por_tag=docs_tag,
            modelo_cache=parametros["modelo"],
            reutilizar=True,
            max_trabajadores=1 if es_local_reint else 4,
        )
        hechos_v = res_l.get("hechos_validos") or []
        if not hechos_v:
            avisos_r = [str(a) for a in (res_l.get("avisos") or ()) if str(a).strip()]
            if avisos_r:
                raise ValueError(avisos_r[0])
            raise ValueError("No se verificaron hechos en las noticias para armar la Visión.")
        disponibles = agentes.marcas(datos)
        foto = agentes.construir_foto_compacta(datos, disponibles)
        tesis_ant = repo_obs.leer_ultima_tesis(base_obs, corrida_id)
        if tesis_ant is not None:
            evals_r = repo_obs.listar_evaluaciones_con_senal(base_obs, tesis_id=tesis_ant["id"])
            m_seg_r = _marcas_seguimiento(evals_r)
            if m_seg_r:
                disponibles = {**disponibles, **m_seg_r}
        series_disp = {
            f"{pref}.{f['clave']}"
            for reg, pref in (("argentina", "ar"), ("mundo", "mundo"))
            for f in (datos.get("tablero") or {}).get(reg) or ()
        }
        pens = observatorio_ia.pensar_sobre_dossier(
            hechos_validos=hechos_v,
            foto_compacta=foto,
            agenda=(dossier_v.get("contenido") or {}).get("agenda") or (),
            tesis_anterior=tesis_ant,
            series_disponibles=series_disp,
            disponibles=disponibles,
            pasarela=pasarela,
        )
        estado_vis = pens["estado"]
        if estado_vis not in ("lista", "parcial"):
            raise ValueError(pens.get("motivo") or "No se pudo completar la Visión económica.")
        if repo_obs.leer_tesis_de_analisis(base_obs, analisis_id) is None:
            try:
                repo_obs.guardar_tesis(
                    base_obs,
                    pens["tesis"],
                    analisis_id=analisis_id,
                    corrida_id=corrida_id,
                    dossier_id=dossier_v["id"],
                    tesis_anterior_id=(tesis_ant or {}).get("id"),
                    fecha=str(datos.get("fecha") or ""),
                    estado=estado_vis,
                    revision=pens.get("revision"),
                    quitadas=int(pens.get("quitadas") or 0),
                    proveedor=pens.get("proveedor"),
                    modelo=pens.get("modelo"),
                    huella=str(actual.get("huella_textos") or observatorio_ia.huella_textos_pensador()),
                )
            except Exception as exc:
                log_ia.warning("Observatorio: no se pudo guardar la tesis en reintento (%s).", exc)
        estado_notificado = estado_vis
        repo.registrar_seccion_ia(
            analisis_id,
            "vision",
            estado_vis,
            contenido={"tesis": pens["tesis"], "revision": pens.get("revision")},
            proveedor=pens.get("proveedor") or prov_id,
            modelo=pens.get("modelo") or parametros["modelo"],
            motivo=pens.get("motivo"),
            costo_usd=str(Decimal(str(pens.get("costo_usd") or 0))),
            quitadas=int(pens.get("quitadas") or 0),
        )
    else:
        raise ValueError(f"La sección '{seccion}' requiere regenerar todo el análisis.")

    if avisar is not None:
        avisar(
            tipo="seccion_lista",
            paso=f"seccion:{seccion}",
            datos={"seccion": seccion, "version": version, "estado": estado_notificado},
        )
    actualizado = repo.leer_analisis(corrida_id, version)
    if actual["estado"] == "parcial" and not any(s["estado"] == "fallida" for s in actualizado["secciones"]):
        repo.cerrar_analisis(analisis_id, "completo", actualizado.get("costo_usd"))
        actualizado = repo.leer_analisis(corrida_id, version)
    return actualizado
