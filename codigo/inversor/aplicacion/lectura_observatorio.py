"""Rehacer solo la lectura del Observatorio (lectores, pensador y crítico) con el motor elegido.

No toca analistas, estratega ni redactores: copia las demás secciones del último análisis de la corrida
a una versión nueva y reemplaza `vision` (el análisis anterior no se pisa: `AGENTS.md`). `15/03` §2.
"""

from __future__ import annotations

import logging
from decimal import Decimal
from typing import Any, Callable

from inversor.aplicacion import ia as agentes
from inversor.aplicacion import observatorio_ia
from inversor.aplicacion.analisis_ia import _etiquetas_dossier, _marcas_seguimiento

log = logging.getLogger("inversor.ia")


def _resultado(estado: str, motivo: str | None = None, **extra: Any) -> dict[str, Any]:
    return {"estado": estado, "motivo": motivo, "analisis_version": None, **extra}


def _copiar_secciones(repo: Any, previo: dict[str, Any], analisis_id: int, version: int) -> None:
    """Copia lo ya hecho del análisis anterior (menos `vision`), como la reutilización por huella."""
    if previo.get("variante") is not None:
        repo.guardar_variante_analisis(analisis_id, previo["variante"])
    if hasattr(repo, "listar_propuestas_ia") and hasattr(repo, "guardar_propuestas_ia"):
        props = repo.listar_propuestas_ia(previo["corrida_id"], int(previo["version"]))
        if props:
            repo.guardar_propuestas_ia(previo["corrida_id"], version, props)
    for sec in previo.get("secciones", ()):
        if sec["seccion"] == "vision":
            continue
        repo.registrar_seccion_ia(
            analisis_id,
            sec["seccion"],
            sec["estado"],
            contenido=sec.get("contenido"),
            fuentes=sec.get("fuentes"),
            proveedor=sec.get("proveedor"),
            modelo=sec.get("modelo"),
            respaldo_de=sec.get("respaldo_de"),
            motivo=sec.get("motivo"),
            duracion_ms=0,
            tokens_entrada=0,
            tokens_salida=0,
            costo_usd="0",
            quitadas=int(sec.get("quitadas") or 0),
        )


def _leer_dossier(
    repo: Any,
    repo_obs: Any,
    corrida_id: int,
    datos: dict,
    preparar_dossier_fn: Callable[[Any, int, dict], Any] | None,
    forzar: bool,
) -> tuple[dict[str, Any] | None, int]:
    base = repo.conexion
    dossier = repo_obs.leer_dossier(base, corrida_id, perfil="normal")
    docs_tot = int(repo_obs.estado_observatorio(base).get("documentos_totales") or 0)
    if preparar_dossier_fn is not None and docs_tot > 0:
        sin_docs = int((dossier or {}).get("documentos") or 0) == 0
        ultima = str(repo_obs.estado_observatorio(base).get("ultima_ingesta") or "")
        creado = str((dossier or {}).get("creado") or "")
        if dossier is None or sin_docs or forzar or bool(ultima and creado and ultima > creado):
            preparar_dossier_fn(repo, corrida_id, datos)
            dossier = repo_obs.leer_dossier(base, corrida_id, perfil="normal")
    return dossier, docs_tot


def rehacer_lectura(
    repo: Any,
    corrida_id: int,
    datos: dict,
    perfil: dict,
    pasarela: Any,
    *,
    repo_obs: Any,
    preparar_dossier_fn: Callable[[Any, int, dict], Any] | None = None,
    proveedor: str | None = None,
    trabajo_id: str | None = None,
    forzar: bool = False,
    emitir: Callable[[str, str], None] | None = None,
    cancelado: Callable[[], bool] | None = None,
) -> dict[str, Any]:
    """Devuelve `{estado, motivo, analisis_version, proveedor, modelo, costo_usd, ...}`.

    `estado` es `lista`/`parcial` si guardó una versión nueva; `no_disponible`, `fallida` o `cancelado`
    si no creó nada (sin material no hay versión nueva).
    """

    def paso(texto: str) -> None:
        if emitir is not None:
            emitir("observatorio", texto)

    prov_id = proveedor or getattr(pasarela, "proveedor_id", None) or getattr(pasarela, "id", None)
    parametros = agentes.ajustes_ia(perfil["ia"], prov_id)
    prov_nombre = parametros["proveedor"]
    modelo = parametros["modelo"]
    cfg_pas = getattr(pasarela, "_config", None)
    if cfg_pas is not None and getattr(cfg_pas, "proveedores", None):
        cfg_p = cfg_pas.proveedores.get(prov_nombre)
        if cfg_p is not None and cfg_p.modelo_principal:
            modelo = cfg_p.modelo_principal
    es_local = prov_nombre == "local"
    base = repo.conexion

    paso("Preparando el dossier del Observatorio")
    dossier, docs_tot = _leer_dossier(repo, repo_obs, corrida_id, datos, preparar_dossier_fn, forzar)
    ejes = ((dossier or {}).get("contenido") or {}).get("ejes") or {}
    if docs_tot == 0:
        return _resultado(
            "no_disponible",
            "No hay noticias descargadas en el Observatorio. Actualizá noticias primero y volvé a intentar.",
        )
    if not dossier or not ejes:
        return _resultado(
            "no_disponible",
            "Hay documentos guardados en el Observatorio, pero ninguno clasificó en ejes para esta ventana.",
        )
    if cancelado and cancelado():
        return _resultado("cancelado", "Cancelado por la persona.")

    disponibles = agentes.marcas(datos)
    foto_compacta = agentes.construir_foto_compacta(datos, disponibles)
    contenido = dossier["contenido"]
    documentos_por_tag = repo_obs.leer_documentos_por_huellas_url(base, _etiquetas_dossier(contenido))
    cache_por_eje: dict[str, list[dict[str, Any]]] = {}
    ht_lector = observatorio_ia.huella_textos_lector()
    for eid in sorted(ejes):
        bloque = str(ejes[eid].get("bloque_texto") or "").strip()
        if not bloque:
            continue
        previos = repo_obs.buscar_hechos_reutilizables(
            base,
            huella_bloque=observatorio_ia.huella_bloque_eje(eid, bloque),
            huella_textos=ht_lector,
            modelo=modelo,
        )
        if previos:
            cache_por_eje[eid] = previos
    tesis_anterior = repo_obs.leer_ultima_tesis(base, corrida_id)
    disponibles_obs = disponibles
    if tesis_anterior is not None:
        marcas_seg = _marcas_seguimiento(repo_obs.listar_evaluaciones_con_senal(base, tesis_id=tesis_anterior["id"]))
        if marcas_seg:
            disponibles_obs = {**disponibles, **marcas_seg}
    series = {
        f"{prefijo}.{f['clave']}"
        for region, prefijo in (("argentina", "ar"), ("mundo", "mundo"))
        for f in (datos.get("tablero") or {}).get(region) or ()
    }

    paso("Leyendo las noticias por eje")
    lectores = observatorio_ia.leer_dossier_con_lectores(
        contenido,
        pasarela,
        base=None,
        repo_obs=None,
        analisis_id=None,
        dossier_id=None,
        documentos_por_tag=documentos_por_tag,
        modelo_cache=modelo,
        reutilizar=not forzar,
        cache_por_eje=cache_por_eje,
        persistir=False,
        max_trabajadores=1 if es_local else 4,
        cancelado_cb=cancelado,
    )
    hechos = list(lectores.get("hechos_validos") or ())
    costo_lect = Decimal(str(lectores.get("costo_usd") or 0))
    if not hechos:
        avisos = [str(a) for a in lectores.get("avisos") or () if str(a).strip()]
        motivo = avisos[0][:250] if avisos else "Sin hechos verificados en los documentos de este período."
        return _resultado("fallida" if avisos else "no_disponible", motivo, costo_usd=str(costo_lect))
    if cancelado and cancelado():
        return _resultado("cancelado", "Cancelado por la persona.")

    paso("Pensando la lectura y revisándola")
    pensado = observatorio_ia.pensar_sobre_dossier(
        hechos_validos=hechos,
        foto_compacta=foto_compacta,
        agenda=contenido.get("agenda") or (),
        tesis_anterior=tesis_anterior,
        series_disponibles=series,
        disponibles=disponibles_obs,
        pasarela=pasarela,
    )
    costo = costo_lect + Decimal(str(pensado.get("costo_usd") or 0))
    if pensado["estado"] not in ("lista", "parcial"):
        return _resultado(
            "fallida" if pensado["estado"] == "fallida" else "no_disponible",
            pensado.get("motivo"),
            costo_usd=str(costo),
        )

    paso("Guardando la nueva versión")
    previo = repo.leer_analisis(corrida_id)
    nuevo = repo.crear_analisis(
        corrida_id,
        trabajo_id=trabajo_id,
        proveedor=pensado.get("proveedor") or prov_nombre,
        modelo=pensado.get("modelo") or modelo,
        reutilizado_de=previo["id"] if previo else None,
    )
    aid, version = nuevo["id"], nuevo["version"]
    if previo is not None:
        _copiar_secciones(repo, previo, aid, version)
    if lectores.get("registros_bd"):
        repo_obs.guardar_lote_hechos(
            base, analisis_id=aid, dossier_id=dossier["id"], registros=lectores["registros_bd"]
        )
    repo_obs.guardar_tesis(
        base,
        pensado["tesis"],
        analisis_id=aid,
        corrida_id=corrida_id,
        dossier_id=dossier["id"],
        tesis_anterior_id=(tesis_anterior or {}).get("id"),
        fecha=str(datos.get("fecha") or ""),
        estado=pensado["estado"],
        revision=pensado.get("revision"),
        quitadas=int(pensado.get("quitadas") or 0),
        proveedor=pensado.get("proveedor"),
        modelo=pensado.get("modelo"),
        huella=observatorio_ia.huella_textos_pensador(),
    )
    uso_l = lectores.get("uso") or {}
    uso_p = pensado.get("uso") or {}
    repo.registrar_seccion_ia(
        aid,
        "vision",
        pensado["estado"],
        contenido={"tesis": pensado["tesis"], "revision": pensado.get("revision")},
        proveedor=pensado.get("proveedor") or prov_nombre,
        modelo=pensado.get("modelo") or modelo,
        motivo=pensado.get("motivo"),
        tokens_entrada=int(uso_l.get("entrada") or 0) + int(uso_p.get("entrada") or 0),
        tokens_salida=int(uso_l.get("salida") or 0) + int(uso_p.get("salida") or 0),
        costo_usd=str(costo),
        quitadas=int(pensado.get("quitadas") or 0),
    )
    estado_previo = (previo or {}).get("estado")
    repo.cerrar_analisis(aid, estado_previo if estado_previo in ("completo", "parcial") else "parcial", str(costo))
    log.info("Lectura del Observatorio rehecha: corrida #%s, versión %s (%s)", corrida_id, version, prov_nombre)
    return {
        "estado": pensado["estado"],
        "motivo": pensado.get("motivo"),
        "analisis_version": version,
        "proveedor": pensado.get("proveedor") or prov_nombre,
        "modelo": pensado.get("modelo") or modelo,
        "costo_usd": str(costo),
    }
