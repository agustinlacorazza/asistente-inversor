"""Casos de uso del Observatorio económico: ingesta de noticias, estado y purga (`15/01`, `15/02`)."""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime, timedelta, timezone
from typing import Any, Literal

from inversor.dominio.observatorio import clasificacion, dossier, seguimiento
from inversor.nucleo.fechas import a_fecha, ahora_utc

log = logging.getLogger("inversor.observatorio")


def _campo(obj: Any, nombre: str, defecto: Any = None) -> Any:
    if isinstance(obj, Mapping):
        return obj.get(nombre, defecto)
    return getattr(obj, nombre, defecto)


def _norm_utc(dt: datetime | None) -> datetime:
    if dt is None:
        return ahora_utc()
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _parsear_iso_utc(raw: str | None) -> datetime | None:
    if not raw:
        return None
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return _norm_utc(dt)
    except ValueError:
        return None


def _lista_items(obj: Any, attr: str) -> list[Any]:
    if hasattr(obj, attr):
        return list(getattr(obj, attr))
    if isinstance(obj, Mapping) and attr in obj:
        return list(obj[attr])
    return list(obj)


def _seleccionar_fuentes(fuentes: Any, fuente_id: str | None) -> list[Any]:
    lista = _lista_items(fuentes, "fuentes")
    if fuente_id is not None:
        objetivo = [f for f in lista if str(_campo(f, "id")) == fuente_id]
        if not objetivo:
            raise ValueError(f"Fuente '{fuente_id}' no encontrada en el catálogo.")
        f0 = objetivo[0]
        if not bool(_campo(f0, "activa", False)) or not _campo(f0, "url"):
            raise ValueError(f"La fuente '{fuente_id}' está desactivada o sin URL verificada.")
        return objetivo
    return [f for f in lista if bool(_campo(f, "activa", False)) and _campo(f, "url")]


def ingestar(
    base: Any,
    *,
    repo_obs: Any,
    descargador: Any,
    ejes: Any,
    fuentes: Any,
    observatorio_cfg: Any = None,
    universo: Mapping[str, Any] | None = None,
    bonos: Mapping[str, Any] | None = None,
    evaluar_calidad_fn: Callable[..., Sequence[Any]] | None = None,
    fuente_id: str | None = None,
    completo: bool = False,
    ahora_dt: datetime | None = None,
    cancelar_cb: Callable[[], bool] | None = None,
    progreso_cb: Callable[[str, str, float | None, dict[str, Any] | None], None] | None = None,
) -> dict[str, Any]:
    """Ejecuta la ingesta incremental de fuentes activas, clasifica, deduplica, audita y purga textos viejos."""
    ahora_ref = _norm_utc(ahora_dt)
    ahora_iso = ahora_ref.isoformat(timespec="seconds")
    lista_ejes = _lista_items(ejes, "ejes")
    seleccionadas = _seleccionar_fuentes(fuentes, fuente_id)

    enfriamiento_min = int(_campo(observatorio_cfg, "ingesta_min_intervalo_min", 30) if observatorio_cfg else 30)
    retencion_meses = int(_campo(observatorio_cfg, "retencion_texto_meses", 36) if observatorio_cfg else 36)
    clasif_cfg = _campo(observatorio_cfg, "clasificacion", None) if observatorio_cfg else None
    umbral_eje = int(_campo(clasif_cfg, "umbral_eje", 4) if clasif_cfg else 4)
    max_ejes = int(_campo(clasif_cfg, "max_ejes_por_documento", 3) if clasif_cfg else 3)
    bonus_sugerido = int(_campo(clasif_cfg, "bonus_eje_sugerido", 2) if clasif_cfg else 2)

    if not completo and enfriamiento_min > 0:
        if fuente_id is None:
            ultima_dt = _parsear_iso_utc(repo_obs.ultima_ingesta_momento(base))
        else:
            salud_map = repo_obs.salud_reciente_noticias(base)
            reg = salud_map.get(fuente_id) or {}
            ultima_dt = _parsear_iso_utc(reg.get("momento"))
        if ultima_dt is not None and (ahora_ref - ultima_dt) < timedelta(minutes=enfriamiento_min):
            return {
                "ok": True,
                "omitida_por_enfriamiento": True,
                "cancelada": False,
                "fuentes_procesadas": 0,
                "fuentes_ok": 0,
                "fuentes_fallidas": 0,
                "nuevos": 0,
                "duplicados": 0,
                "correcciones": 0,
                "purgados": 0,
                "avisos": [
                    f"Actualización omitida por enfriamiento ({enfriamiento_min} min); usá --completo para forzar."
                ],
                "hallazgos": [],
                "version_clasificador": clasificacion.version_clasificador(lista_ejes),
            }

    ver_clasif = clasificacion.version_clasificador(lista_ejes)
    total = len(seleccionadas)
    fuentes_ok = 0
    fuentes_fallidas = 0
    nuevos = 0
    duplicados = 0
    correcciones = 0
    sin_eje_total = 0
    avisos: list[str] = []
    cancelada = False
    procesadas = 0

    for idx, fuente in enumerate(seleccionadas, start=1):
        if cancelar_cb is not None and cancelar_cb():
            cancelada = True
            avisos.append("Ingesta cancelada por la persona.")
            break

        fid = str(_campo(fuente, "id"))
        if progreso_cb is not None:
            progreso_cb(
                "noticias",
                f"Noticias: {idx} de {total} ({fid})",
                idx / total if total else 1.0,
                {"fuente": fid, "indice": idx, "total": total},
            )

        ejes_sug = list(_campo(fuente, "ejes_sugeridos", ()) or ())
        procesadas += 1
        try:
            res_desc = descargador.descargar_fuente(fuente, ahora_dt=ahora_ref)
            docs = list(res_desc.get("documentos") or ())
            avisos.extend(res_desc.get("avisos") or ())
            pares = []
            sin_eje_fuente = 0
            for doc in docs:
                clasif = clasificacion.clasificar(
                    doc,
                    lista_ejes,
                    ejes_sugeridos=ejes_sug,
                    universo=universo,
                    bonos=bonos,
                    umbral_eje=umbral_eje,
                    max_ejes_por_documento=max_ejes,
                    bonus_eje_sugerido=bonus_sugerido,
                )
                if not doc.oficial and clasif.get("sin_eje"):
                    sin_eje_fuente += 1
                    continue
                pares.append((doc, clasif))

            res_lote = repo_obs.guardar_lote_fuente(
                base,
                pares,
                version_clasificador=ver_clasif,
                obtenido_iso=ahora_iso,
            )
            nuevos += int(res_lote["nuevos"])
            duplicados += int(res_lote["duplicados"])
            correcciones += int(res_lote["correcciones"])
            sin_eje_total += sin_eje_fuente
            fuentes_ok += 1
            if not docs:
                detalle_salud = "sin ítems"
            else:
                detalle_salud = (
                    f"{len(docs)} ítems ({res_lote['nuevos']} nuevos, "
                    f"{res_lote['correcciones']} correcciones, {sin_eje_fuente} sin eje)"
                )
            log.info(
                "Observatorio: %s -> %d ítems (%d nuevos, %d duplicados, %d correcciones, %d sin eje)",
                fid,
                len(docs),
                res_lote["nuevos"],
                res_lote["duplicados"],
                res_lote["correcciones"],
                sin_eje_fuente,
            )
            repo_obs.registrar_salud_noticia(
                base,
                fuente_id=fid,
                ok=True,
                duracion_ms=int(res_desc.get("duracion_ms") or 0),
                detalle=detalle_salud,
                momento=ahora_iso,
            )
        except Exception as exc:
            fuentes_fallidas += 1
            msg_err = f"{fid}: {exc}"
            avisos.append(msg_err)
            log.warning("Observatorio: falló descarga de %s (%s)", fid, exc)
            repo_obs.registrar_salud_noticia(
                base,
                fuente_id=fid,
                ok=False,
                duracion_ms=0,
                detalle=str(exc)[:240],
                momento=ahora_iso,
            )

    purgados = repo_obs.purgar_textos_antiguos(base, retencion_meses=retencion_meses, ahora_dt=ahora_ref)
    log.info(
        "Observatorio ingesta finalizada: %d/%d fuentes ok, %d nuevos, %d duplicados, %d correcciones, %d sin eje",
        fuentes_ok,
        procesadas,
        nuevos,
        duplicados,
        correcciones,
        sin_eje_total,
    )
    hallazgos = (
        list(evaluar_calidad_fn(base, seleccionadas, ahora_dt=ahora_ref)) if evaluar_calidad_fn is not None else []
    )
    return {
        "ok": True,
        "omitida_por_enfriamiento": False,
        "cancelada": cancelada,
        "fuentes_procesadas": procesadas,
        "fuentes_ok": fuentes_ok,
        "fuentes_fallidas": fuentes_fallidas,
        "nuevos": nuevos,
        "duplicados": duplicados,
        "correcciones": correcciones,
        "sin_eje": sin_eje_total,
        "purgados": purgados,
        "avisos": avisos,
        "hallazgos": hallazgos,
        "version_clasificador": ver_clasif,
    }


def preparar_dossier(
    base: Any,
    *,
    repo_obs: Any,
    ejes: Any,
    observatorio_cfg: Any = None,
    corrida_id: int | None = None,
    bonos_datos: Mapping[str, Any] | None = None,
    agenda_eventos: Sequence[Any] = (),
    series_tablero: Mapping[str, Any] | None = None,
    perfil: Literal["normal", "compacto"] = "normal",
    desde_dt: datetime | None = None,
    hasta_dt: datetime | None = None,
    ahora_dt: datetime | None = None,
    guardar: bool = True,
) -> dict[str, Any]:
    """Arma y guarda (opcionalmente) el dossier determinista para la ventana de la corrida."""
    lista_ejes = _lista_items(ejes, "ejes")
    hasta_u = _norm_utc(hasta_dt or ahora_dt)
    d_cfg = _campo(observatorio_cfg, "dossier") if observatorio_cfg else None
    dias_ventana = int(_campo(d_cfg, "dias_sin_corrida_previa", 30) if d_cfg else 30)
    desde_u = _norm_utc(desde_dt) if desde_dt is not None else (hasta_u - timedelta(days=max(1, dias_ventana)))

    hasta_iso = hasta_u.isoformat(timespec="seconds")
    docs = repo_obs.listar_documentos_vigentes(base, hasta_iso=hasta_iso, limite=2000)
    ver_clasif = clasificacion.version_clasificador(lista_ejes)
    res = dossier.armar_dossier(
        docs,
        ejes=lista_ejes,
        observatorio_cfg=observatorio_cfg,
        desde_dt=desde_u,
        hasta_dt=hasta_u,
        version_clasificador=ver_clasif,
        series_tablero=series_tablero,
        bonos_datos=bonos_datos,
        agenda_eventos=agenda_eventos,
        perfil=perfil,
    )
    if guardar:
        res["id"] = repo_obs.guardar_dossier(
            base,
            res,
            corrida_id=corrida_id,
            ahora_iso=hasta_iso,
        )
    return res


def _seguimiento_cfg_a_dict(cfg_seg: Any) -> dict[str, Any]:
    if cfg_seg is None:
        return {}
    if hasattr(cfg_seg, "model_dump"):
        return cfg_seg.model_dump(mode="json")
    if isinstance(cfg_seg, Mapping):
        return dict(cfg_seg)
    return {
        "meses_sigma": _campo(cfg_seg, "meses_sigma"),
        "ventanas_minimas": _campo(cfg_seg, "ventanas_minimas"),
        "k": _campo(cfg_seg, "k"),
        "observaciones_minimas": _campo(cfg_seg, "observaciones_minimas"),
    }


def evaluar_senales_vencidas(
    base: Any,
    *,
    repo_obs: Any,
    repo_mercado: Any,
    observatorio_cfg: Any,
    reglas_publicacion: Mapping[str, Any] | None = None,
    feriados: frozenset = frozenset(),
    fecha_corrida: str,
) -> dict[str, Any]:
    """Evalúa sin IA las señales ya vencidas y guarda el resultado (`15/04` §5, S-45)."""
    cfg_seg = _seguimiento_cfg_a_dict(_campo(observatorio_cfg, "seguimiento"))
    k = {str(n): float(v) for n, v in dict(cfg_seg.get("k") or {}).items()}
    vm = seguimiento.version_metodo(cfg_seg)
    pendientes = repo_obs.listar_senales_pendientes(base, fecha_corrida=fecha_corrida, version_metodo=vm)
    evaluadas = 0
    for pend in pendientes:
        resuelto = seguimiento.serie_real_de_clave_tesis(pend["serie"])
        if resuelto is None:
            log.warning("Aviso: señal %s con serie no evaluable %s", pend["codigo"], pend["serie"])
            continue
        serie_real, tipo = resuelto
        puntos = repo_mercado.leer_serie(serie_real)
        resultado = seguimiento.evaluar_senal(
            serie=serie_real,
            tipo=tipo,
            condicion=pend["condicion"],
            magnitud=pend["magnitud"],
            puntos=puntos,
            regla_publicacion=reglas_publicacion or {},
            feriados=feriados,
            fecha_tesis=a_fecha(pend["fecha_tesis"]),
            plazo_dias=int(pend["plazo_dias"]),
            meses_sigma=int(cfg_seg.get("meses_sigma", 36)),
            ventanas_minimas=int(cfg_seg.get("ventanas_minimas", 24)),
            k=k,
        )
        repo_obs.guardar_evaluacion_senal(
            base,
            senal_id=pend["id"],
            corrida_id=pend["corrida_id"],
            version_metodo=vm,
            procedencia={"serie_real": serie_real, "clave": pend["serie"], "tipo": tipo},
            **resultado,
        )
        evaluadas += 1
    return {"version_metodo": vm, "evaluadas": evaluadas, "pendientes": len(pendientes)}


def estado_noticias(base: Any, *, repo_obs: Any, fuentes: Any) -> dict[str, Any]:
    """Devuelve estado consolidado de fuentes, salud y volumen guardado."""
    estado_bd = dict(repo_obs.estado_observatorio(base))
    salud_bd = estado_bd.get("salud", {})
    ultimos = estado_bd.get("ultimos_por_fuente", {})
    fuentes_estado: list[dict[str, Any]] = []
    for f in _lista_items(fuentes, "fuentes"):
        fid = str(_campo(f, "id"))
        fuentes_estado.append(
            {
                "id": fid,
                "nombre": str(_campo(f, "nombre", fid)),
                "activa": bool(_campo(f, "activa", False)),
                "oficial": bool(_campo(f, "oficial", False)),
                "tipo": str(_campo(f, "tipo", "rss")),
                "url": _campo(f, "url"),
                "ultimo_documento": ultimos.get(fid),
                "salud": salud_bd.get(fid),
            }
        )
    estado_bd["fuentes"] = fuentes_estado
    return estado_bd


def purgar_textos_antiguos(
    base: Any,
    *,
    repo_obs: Any,
    observatorio_cfg: Any = None,
    ahora_dt: datetime | None = None,
) -> int:
    """Purga textos antiguos según la retención configurada (por defecto 36 meses)."""
    retencion = int(_campo(observatorio_cfg, "retencion_texto_meses", 36) if observatorio_cfg else 36)
    return int(repo_obs.purgar_textos_antiguos(base, retencion_meses=retencion, ahora_dt=_norm_utc(ahora_dt)))
