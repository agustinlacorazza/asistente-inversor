"""Caso de uso de análisis con IA paralelo por secciones, caché por huella y variante (`14`, `16`)."""

from __future__ import annotations

import json
import logging
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from decimal import Decimal
from typing import Any, Callable

from inversor.aplicacion import ia as agentes
from inversor.aplicacion import mercado, observatorio_ia
from inversor.aplicacion.modelos_ia import SeccionIA
from inversor.config.carga import config
from inversor.dominio.cartera.asignacion import compras, construir
from inversor.dominio.costos import aplicar_costos_a_compras
from inversor.dominio.informe.textos import clases
from inversor.dominio.observatorio.modelos import Clase
from inversor.dominio.proyecciones.simulacion import RIESGO, simular
from inversor.dominio.reglas.backtest import aprobadas
from inversor.nucleo.fechas import a_fecha
from inversor.nucleo.formato import num

CLASES_CARTERA: tuple[str, ...] = tuple(Clase.__args__)  # type: ignore[attr-defined]
REF_EJE = re.compile(r"\b[A-Z]{2}-[A-Z]{3}\b")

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
) -> tuple[dict, int, dict[str, Any]]:
    """Redacta y verifica una sección de forma independiente (`14` §3.2)."""
    t0 = time.monotonic()
    planes_spec = {
        "resumen": (
            "redactor_resumen",
            "redactar_resumen",
            SeccionIA.RESUMEN,
            "Eres el redactor de Resumen: escribe 3 a 5 frases del mes y los puntos clave de la cartera.",
        ),
        "argentina": (
            "redactor_argentina",
            "redactar_region",
            SeccionIA.ARGENTINA,
            "Eres el redactor de Argentina: describe en dos párrafos (último mes y último año) el contexto local.",
        ),
        "mundo": (
            "redactor_mundo",
            "redactar_region",
            SeccionIA.MUNDO,
            "Eres el redactor internacional: describe en dos párrafos (último mes y último año) el contexto global.",
        ),
        "que_vigilar": (
            "redactor_que_vigilar",
            "redactar_vigilar",
            SeccionIA.QUE_VIGILAR,
            "Eres el redactor de Riesgos y Qué vigilar: lista los eventos o variables concretas a monitorear.",
        ),
        "costos": (
            "redactor_costos",
            "redactar_costos",
            SeccionIA.COSTOS,
            "Eres el redactor de Costos: explica el impacto de comisiones y costos estimados usando "
            "solo las marcas provistas (nunca nombres reales de brokers ni montos en pesos).",
        ),
    }
    rol, herr, seccion_enum, sist = planes_spec[seccion_id]
    datos_crudos = sesion.pedir(rol, sist, material, herr, seccion=seccion_enum)

    if verificar_con_ia:
        try:
            ctrl = sesion.pedir(
                "verificador",
                "Eres el verificador de esta sección. Compara con los datos e informes; "
                "señala afirmaciones sin respaldo o promesas.",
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

    limpio, q_count = agentes.limpiar_objeto_seccion(datos_crudos, disponibles)
    dur_ms = max(1, int((time.monotonic() - t0) * 1000))
    return limpio, q_count, {"rol": rol, "duracion_ms": dur_ms}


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

    base_obs = getattr(repo, "conexion", None) if repo_obs is not None else None
    dossier_para_huella: dict[str, Any] | None = None
    if base_obs is not None:
        try:
            dossier_para_huella = repo_obs.leer_dossier(base_obs, corrida_id, perfil="normal")
        except Exception as exc:
            log_ia.warning("Observatorio: no se pudo leer el dossier para la huella (%s).", exc)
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

    def armar(ajustes: list[dict]) -> tuple[list[dict], list[str]]:
        return construir(perfil, datos.get("bonos", ()), datos.get("pesos", {}).get("letras", ()), tendencias, ajustes)

    base_filas, _ = armar([])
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

    # 3. Etapa t=0: `explicar_planes` + los 4 analistas faltantes en paralelo (14 §3.2)
    informes: dict[str, dict] = {}
    fuentes_por_a: dict[str, list[str]] = {}
    errores_analistas: list[str] = []
    planes_resuelto = False

    def _correr_analista(rol_a: str) -> tuple[dict | None, str | None]:
        try:
            resp = sesion.pedir(rol_a, agentes.ANALISTAS[rol_a], foto_compacta, "entregar_informe", buscar=True)
            return resp, None
        except Exception as exc:
            log_ia.warning("Análisis IA: %s falló: %s", rol_a, exc)
            return None, str(exc)

    def _correr_planes() -> tuple[list[str], str | None]:
        try:
            parr = agentes.explicar_planes(datos["planes"], sesion, log)
            return parr, None
        except Exception as exc:
            log_ia.warning("Análisis IA: explicar_planes falló: %s", exc)
            return [], str(exc)

    def _correr_observatorio() -> dict[str, Any] | None:
        """Lectores por eje -> pensador -> crítico, en paralelo con los analistas (`15/04` §2)."""
        if repo_obs is None or base_obs is None or not dossier_para_huella:
            return None
        ejes_dict = (dossier_para_huella.get("contenido") or {}).get("ejes") or {}
        if not ejes_dict:
            return None
        try:
            resultado_lectores = observatorio_ia.leer_dossier_con_lectores(
                dossier_para_huella["contenido"],
                pasarela,
                base=base_obs,
                repo_obs=repo_obs,
                analisis_id=analisis_id,
                dossier_id=dossier_para_huella["id"],
                modelo_cache=modelo,
            )
        except Exception as exc:
            log_ia.warning("Observatorio: los lectores fallaron (%s).", exc)
            return None
        hechos_validos = resultado_lectores.get("hechos_validos") or []
        if not hechos_validos:
            return {"lectores": resultado_lectores, "pensamiento": None, "tesis_anterior": None}
        series_disponibles = {
            f"{prefijo}.{f['clave']}"
            for region, prefijo in (("argentina", "ar"), ("mundo", "mundo"))
            for f in (datos.get("tablero") or {}).get(region) or ()
        }
        tesis_anterior = None
        try:
            tesis_anterior = repo_obs.leer_ultima_tesis(base_obs, corrida_id)
        except Exception as exc:
            log_ia.warning("Observatorio: no se pudo leer la tesis anterior (%s).", exc)
        disponibles_obs = disponibles
        if tesis_anterior is not None:
            try:
                evaluaciones = repo_obs.listar_evaluaciones_con_senal(base_obs, tesis_id=tesis_anterior["id"])
            except Exception as exc:
                log_ia.warning("Observatorio: no se pudo leer el seguimiento de señales (%s).", exc)
                evaluaciones = []
            marcas_seg = _marcas_seguimiento(evaluaciones)
            if marcas_seg:
                disponibles_obs = {**disponibles, **marcas_seg}
        try:
            pensamiento = observatorio_ia.pensar_sobre_dossier(
                hechos_validos=hechos_validos,
                foto_compacta=foto_compacta,
                agenda=(dossier_para_huella.get("contenido") or {}).get("agenda") or (),
                tesis_anterior=tesis_anterior,
                series_disponibles=series_disponibles,
                disponibles=disponibles_obs,
                pasarela=pasarela,
            )
        except Exception as exc:
            log_ia.warning("Observatorio: el pensador falló (%s).", exc)
            pensamiento = None
        return {"lectores": resultado_lectores, "pensamiento": pensamiento, "tesis_anterior": tesis_anterior}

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

    with ThreadPoolExecutor(max_workers=5) as grupo:
        fut_a_nombre: dict[Any, str] = {}
        if datos.get("planes"):
            fut_a_nombre[grupo.submit(_correr_planes)] = "__planes__"
        else:
            _registrar_y_notificar(
                repo,
                analisis_id,
                "planes",
                "no_disponible",
                motivo="No hay planes generados para explicar.",
                notificar_fn=notificar_seccion,
            )
            planes_resuelto = True

        for rol_a in analistas_faltantes:
            fut_a_nombre[grupo.submit(_correr_analista, rol_a)] = rol_a

        fut_a_nombre[grupo.submit(_correr_observatorio)] = "__observatorio__"

        resultado_observatorio: dict[str, Any] | None = None
        for fut in as_completed(fut_a_nombre):
            clave = fut_a_nombre[fut]
            if clave == "__observatorio__":
                resultado_observatorio = fut.result()
            elif clave == "__planes__":
                parr, err_p = fut.result()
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
                planes_resuelto = True
            else:
                res_a, err_a = fut.result()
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

    if not planes_resuelto:
        _registrar_y_notificar(
            repo,
            analisis_id,
            "planes",
            "no_disponible",
            motivo="No hay planes generados para explicar.",
            notificar_fn=notificar_seccion,
        )

    # 3b. Sección `vision`: la tesis del Observatorio, si hubo material (`15/04` §2.4)
    tesis_para_estratega: dict[str, Any] | None = None
    lectores_obs = (resultado_observatorio or {}).get("lectores") if resultado_observatorio else None
    pensamiento_obs = (resultado_observatorio or {}).get("pensamiento") if resultado_observatorio else None
    if resultado_observatorio is None:
        _registrar_y_notificar(
            repo,
            analisis_id,
            "vision",
            "no_disponible",
            motivo="El Observatorio está apagado o no tiene documentos de este período.",
            notificar_fn=notificar_seccion,
        )
    elif pensamiento_obs is None:
        ent_l, sal_l, _, costo_l, p_l, m_l = (0, 0, 0, Decimal("0"), None, None)
        if lectores_obs:
            ent_l = int(lectores_obs.get("uso", {}).get("entrada", 0))
            sal_l = int(lectores_obs.get("uso", {}).get("salida", 0))
            costo_l = Decimal(str(lectores_obs.get("costo_usd", 0)))
        _registrar_y_notificar(
            repo,
            analisis_id,
            "vision",
            "no_disponible",
            proveedor=p_l or prov_nombre_id,
            modelo=m_l or modelo,
            motivo="Sin hechos verificados en los documentos de este período.",
            tokens_entrada=ent_l,
            tokens_salida=sal_l,
            costo_usd=str(costo_l),
            notificar_fn=notificar_seccion,
        )
    else:
        estado_vision = pensamiento_obs["estado"]
        if estado_vision in ("lista", "parcial"):
            tesis_para_estratega = pensamiento_obs["tesis"]
            if base_obs is not None:
                try:
                    tesis_anterior_id = (resultado_observatorio.get("tesis_anterior") or {}).get("id")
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
            tokens_entrada=int(pensamiento_obs.get("uso", {}).get("entrada", 0)),
            tokens_salida=int(pensamiento_obs.get("uso", {}).get("salida", 0)),
            costo_usd=str(pensamiento_obs.get("costo_usd") or "0"),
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

    recortes_evidencia: list[str] = []

    def _filtrar_con_evidencia(ajustes_crudos: list[dict]) -> list[dict]:
        """Sin tesis no exige nada nuevo; con tesis, un ajuste sin [[hecho]]/{{marca}} se descarta (`15/04` §2.2)."""
        if tesis_compacta_estratega is None:
            return ajustes_crudos
        salida: list[dict] = []
        for a in ajustes_crudos:
            motivo = str(a.get("motivo") or "")
            if agentes.MARCA.search(motivo) or agentes.REF_HECHO.search(motivo) or REF_EJE.search(motivo):
                salida.append(a)
            else:
                recortes_evidencia.append(f"ajuste sobre {a.get('objetivo')} descartado: sin evidencia citada")
        return salida

    def _marcar_coherencia(ajustes_marcar: list[dict]) -> None:
        if not implicancias_base_estratega:
            return
        for a in ajustes_marcar:
            clase = _clase_de_objetivo(str(a.get("objetivo") or ""))
            efecto = implicancias_base_estratega.get(clase) if clase else None
            delta = float(a.get("delta_pp") or 0)
            if (efecto == "perjudica" and delta > 0) or (efecto == "favorece" and delta < 0):
                a["contradice_tesis"] = True

    try:
        limites_json = json.dumps(perfil["limites"], ensure_ascii=False)
        pedido_est = (
            f"{foto_compacta}\n\nInformes de los analistas:\n{json.dumps(informes, ensure_ascii=False)}\n\n"
            f"Cartera por reglas: {json.dumps([(f['ticker'], f['clase'], round(f['peso'], 1)) for f in base_filas])}\n"
            f"Límites que el código aplica siempre: {limites_json}"
            + (
                f"\n\nTesis del Observatorio: {json.dumps(tesis_compacta_estratega, ensure_ascii=False)}"
                if tesis_compacta_estratega is not None
                else ""
            )
        )
        sistema_est = (
            "Eres el estratega. Propón como máximo tres ajustes, en puntos porcentuales, sobre un "
            "instrumento (su ticker) o una clase (mercado_amplio, tecnologia_ia, energia, refugio, "
            "bonos_usd, pesos). Sin una razón clara apoyada en los datos o los informes, no ajustes "
            "nada: una lista vacía es una respuesta correcta."
            + (
                " Si hay una tesis del Observatorio, cada ajuste necesita citar un hecho [[id]], un eje "
                "(ej. AR-MON) o una marca {{...}}: sin eso se descarta."
                if tesis_compacta_estratega is not None
                else ""
            )
        )
        propuesta_cruda = sesion.pedir("estratega", sistema_est, pedido_est, "proponer", "high")
        propuesta_cruda["ajustes"] = _filtrar_con_evidencia(list(propuesta_cruda.get("ajustes") or ()))
        _marcar_coherencia(propuesta_cruda["ajustes"])
        filas_cartera, recortes_cand = armar(propuesta_cruda["ajustes"])

        revision = sesion.pedir(
            "riesgo",
            "Eres el revisor de riesgo: busca el escenario en que esta propuesta sale mal, la "
            "concentración escondida y los argumentos débiles. Observa solo si hay algo concreto."
            + (
                " Evaluá en especial qué pasa con esta propuesta si se da el escenario adverso de la tesis."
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
            )
            propuesta_cruda["ajustes"] = _filtrar_con_evidencia(list(propuesta_cruda.get("ajustes") or ()))
            _marcar_coherencia(propuesta_cruda["ajustes"])
            filas_cartera, recortes_cand = armar(propuesta_cruda["ajustes"])

        recortes_p = list(recortes_cand) + recortes_evidencia
        ajustes_finales = list(propuesta_cruda.get("ajustes") or ())
        q_prop = 0
        for aj in ajustes_finales:
            limp, mal = agentes.completar(aj.get("motivo", ""), disponibles)
            aj["motivo"] = limp or "Ajuste propuesto por la IA"
            q_prop += len(mal)
        razonamiento_p, q_r = agentes.limpiar_objeto_seccion(
            {"r": list(propuesta_cruda.get("razonamiento") or ())}, disponibles
        )
        riesgos_p, q_rp = agentes.limpiar_objeto_seccion({"r": list(propuesta_cruda.get("riesgos") or ())}, disponibles)
        obj_limp, q_o = agentes.limpiar_objeto_seccion({"r": objeciones_p}, disponibles)
        q_prop += q_r + q_rp + q_o

        variante = _armar_variante(repo, datos, perfil, base_filas, filas_cartera, recortes_p, ajustes_finales)
        repo.guardar_variante_analisis(analisis_id, variante)
        ent, sal, dur, costo_s, p_s, m_s = _uso_de_roles(sesion.registro, ("estratega", "riesgo", "estratega_revision"))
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
        ent, sal, dur, costo_s, p_s, m_s = _uso_de_roles(sesion.registro, ("estratega", "riesgo", "estratega_revision"))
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
    with ThreadPoolExecutor(max_workers=5) as grupo_red:
        futuros_red = {
            grupo_red.submit(
                _redactar_y_verificar_seccion,
                sesion,
                sec,
                material_base,
                disponibles,
                verificar_con_ia=True,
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

    sesion.guardar(corrida_id)
    visibles = repo.leer_analisis(corrida_id, version)["secciones"]
    fallidas = [s for s in visibles if s["estado"] == "fallida"]
    listas = [s for s in visibles if s["estado"] == "lista"]
    if not fallidas:
        estado_final = "completo"
    elif listas:
        estado_final = "parcial"
    else:
        estado_final = "fallido"
    costo_total = str(Decimal(str(sesion.costo())))
    log_ia.info(
        "Análisis IA #%s finalizado: estado=%s, listas=%d/7, costo_usd=%s",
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
) -> dict[str, Any]:
    """Reintenta una sección de un análisis `parcial` creando un intento nuevo (`16` D-19)."""
    actual = repo.leer_analisis(corrida_id, version)
    if not actual:
        raise ValueError("Análisis inexistente.")
    analisis_id = actual["id"]
    prov_id = getattr(pasarela, "proveedor_id", None) or actual.get("proveedor") or perfil["ia"]["proveedor"]
    parametros = agentes.ajustes_ia(perfil["ia"], prov_id)
    sesion = agentes.Sesion(pasarela, parametros, repo=repo, log=lambda _: None)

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
    else:
        raise ValueError(f"La sección '{seccion}' requiere regenerar todo el análisis.")

    if avisar is not None:
        avisar(
            tipo="seccion_lista",
            paso=f"seccion:{seccion}",
            datos={"seccion": seccion, "version": version, "estado": "lista"},
        )
    actualizado = repo.leer_analisis(corrida_id, version)
    if actual["estado"] == "parcial" and not any(s["estado"] == "fallida" for s in actualizado["secciones"]):
        repo.cerrar_analisis(analisis_id, "completo", actualizado.get("costo_usd"))
        actualizado = repo.leer_analisis(corrida_id, version)
    return actualizado
