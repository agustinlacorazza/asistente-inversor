"""Armado determinista del dossier del Observatorio por 17 ejes con presupuesto y huella (`15/02` §6)."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from datetime import datetime, timedelta, timezone
from typing import Any, Literal

from inversor.dominio.observatorio.agenda import construir_agenda
from inversor.dominio.observatorio.historias import agrupar_historias
from inversor.dominio.observatorio.intensidad import calcular_intensidad
from inversor.dominio.observatorio.texto import neutralizar_delimitadores, recortar_oracion

VERSION_DOSSIER = "1"
PerfilDossier = Literal["normal", "compacto"]


def _campo(obj: Any, nombre: str, defecto: Any = None) -> Any:
    if isinstance(obj, Mapping):
        return obj.get(nombre, defecto)
    return getattr(obj, nombre, defecto)


def _norm_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _parsear_iso(raw: Any) -> datetime | None:
    if not raw:
        return None
    if isinstance(raw, datetime):
        return _norm_utc(raw)
    try:
        return _norm_utc(datetime.fromisoformat(str(raw).replace("Z", "+00:00")))
    except ValueError:
        return None


def _filtrar_sin_futuro(documentos: Sequence[Mapping[str, Any]], hasta_u: datetime) -> list[dict[str, Any]]:
    validos: list[dict[str, Any]] = []
    for doc in documentos:
        obt = _parsear_iso(doc.get("obtenido"))
        if obt is not None and obt > hasta_u:
            continue
        pub = _parsear_iso(doc.get("publicado"))
        if pub is not None and pub > hasta_u:
            continue
        if pub is None and obt is None:
            continue
        validos.append(dict(doc))
    return validos


def _solo_en_ventana(
    docs_validos: Sequence[dict[str, Any]], desde_u: datetime, hasta_u: datetime
) -> list[dict[str, Any]]:
    salida: list[dict[str, Any]] = []
    for doc in docs_validos:
        ref = _parsear_iso(doc.get("publicado")) or _parsear_iso(doc.get("obtenido"))
        if ref is not None and desde_u <= ref <= hasta_u:
            salida.append(doc)
    return salida


def _doc_tag(doc: Mapping[str, Any]) -> str:
    h_url = str(doc.get("huella_url") or "").strip()
    if h_url:
        return f"D{h_url[:10]}"
    return f"D{doc.get('id') or '0'}"


def _formatear_doc_xml(
    doc: Mapping[str, Any],
    *,
    resumen_max: int,
    texto_max: int,
) -> str:
    doc_tag = _doc_tag(doc)
    fuente = neutralizar_delimitadores(str(doc.get("fuente") or "s/d")).replace('"', "'")
    oficial = "si" if doc.get("oficial") else "no"
    fecha = str(doc.get("publicado") or doc.get("obtenido") or "s/d")[:10]
    titulo = neutralizar_delimitadores(str(doc.get("titulo") or "")).replace('"', "'")

    partes: list[str] = []
    resumen_bruto = str(doc.get("resumen") or "").strip()
    if resumen_bruto:
        res_rec, _ = recortar_oracion(neutralizar_delimitadores(resumen_bruto), resumen_max)
        if res_rec:
            partes.append(f"Resumen: {res_rec}")
    if doc.get("oficial") and texto_max > 0:
        texto_bruto = str(doc.get("texto") or "").strip()
        if texto_bruto:
            txt_rec, _ = recortar_oracion(neutralizar_delimitadores(texto_bruto), texto_max)
            if txt_rec:
                partes.append(f"Texto: {txt_rec}")

    cuerpo = "\n".join(partes) if partes else "Sin detalle adicional."
    cab = f'<documento id="{doc_tag}" fuente="{fuente}" oficial="{oficial}" fecha="{fecha}" titulo="{titulo}">'
    return f"{cab}\n{cuerpo}\n</documento>"


def _renderizar_historias_en_presupuesto(
    historias: Sequence[Mapping[str, Any]],
    *,
    docs_por_historia: int,
    resumen_max: int,
    texto_max: int,
    presupuesto_tokens: int,
) -> tuple[list[dict[str, Any]], str]:
    max_chars = max(80, int(presupuesto_tokens) * 4)

    def _construir_candidato(
        plan_h: list[tuple[Mapping[str, Any], list[Mapping[str, Any]]]],
        res_lim: int,
        txt_lim: int,
    ) -> tuple[list[dict[str, Any]], str]:
        bloques: list[str] = []
        elegidas: list[dict[str, Any]] = []
        for h, docs_sel in plan_h:
            docs_xml: list[str] = []
            docs_meta: list[dict[str, Any]] = []
            for d in docs_sel:
                docs_xml.append(_formatear_doc_xml(d, resumen_max=res_lim, texto_max=txt_lim))
                docs_meta.append(
                    {
                        "doc": _doc_tag(d),
                        "huella_url": d.get("huella_url"),
                        "fuente": d.get("fuente"),
                        "oficial": bool(d.get("oficial")),
                        "fecha": str(d.get("publicado") or d.get("obtenido") or "")[:10] or None,
                        "titulo": neutralizar_delimitadores(str(d.get("titulo") or "")),
                        "url": d.get("url"),
                    }
                )
            bloques.append(
                f"## {neutralizar_delimitadores(str(h['titulo']))} "
                f"(relevancia={h['relevancia']}, fuentes={h['fuentes_unicas']})\n" + "\n".join(docs_xml)
            )
            elegidas.append(
                {
                    "titulo": neutralizar_delimitadores(str(h["titulo"])),
                    "oficial": bool(h["oficial"]),
                    "relevancia": float(h["relevancia"]),
                    "ultima_fecha": str(h["ultima_fecha"]),
                    "fuentes_unicas": int(h["fuentes_unicas"]),
                    "instrumentos": list(h.get("instrumentos") or ()),
                    "documentos": docs_meta,
                }
            )
        return elegidas, "\n\n".join(bloques)

    plan: list[tuple[Mapping[str, Any], list[Mapping[str, Any]]]] = [
        (h, list(h["documentos"])[: max(1, docs_por_historia)]) for h in historias
    ]
    if not plan:
        return [], ""

    # Paso 1: presupuesto con límites originales
    elegidas, texto = _construir_candidato(plan, resumen_max, texto_max)
    if len(texto) <= max_chars:
        return elegidas, texto

    # Paso 2: recortar resúmenes a 200 caracteres (15/02 §6.3) y acotar texto oficial si hace falta
    res_corto = min(200, resumen_max)
    elegidas, texto = _construir_candidato(plan, res_corto, texto_max)
    if len(texto) <= max_chars:
        return elegidas, texto

    # Paso 3: sacar documentos secundarios de cada historia manteniendo el principal
    while any(len(docs) > 1 for _, docs in plan):
        for idx in range(len(plan) - 1, -1, -1):
            h, docs = plan[idx]
            if len(docs) > 1:
                plan[idx] = (h, docs[:-1])
                break
        elegidas, texto = _construir_candidato(plan, res_corto, min(1000, texto_max))
        if len(texto) <= max_chars:
            return elegidas, texto

    # Paso 4: quitar historias de menor relevancia
    while len(plan) > 1:
        plan.pop()
        elegidas, texto = _construir_candidato(plan, res_corto, min(800, texto_max))
        if len(texto) <= max_chars:
            return elegidas, texto

    # Última salvaguarda con una sola historia/documento: acortar texto interno antes de cerrar etiqueta
    if plan and len(texto) > max_chars:
        for txt_tope in (400, 150, 0):
            elegidas, texto = _construir_candidato(plan, 120, txt_tope)
            if len(texto) <= max_chars:
                return elegidas, texto
        return [], ""
    return elegidas, texto


def armar_dossier(
    documentos: Sequence[Mapping[str, Any]],
    *,
    ejes: Sequence[Any],
    observatorio_cfg: Any = None,
    desde_dt: datetime,
    hasta_dt: datetime,
    version_clasificador: str,
    series_tablero: Mapping[str, Any] | None = None,
    bonos_datos: Mapping[str, Any] | None = None,
    agenda_eventos: Sequence[Any] = (),
    perfil: PerfilDossier = "normal",
) -> dict[str, Any]:
    """Construye el dossier determinista de los 17 ejes y calcula su huella SHA-256."""
    desde_u = _norm_utc(desde_dt)
    hasta_u = _norm_utc(hasta_dt)

    d_cfg = _campo(observatorio_cfg, "dossier") if observatorio_cfg else None
    hist_por_eje = max(1, int(_campo(d_cfg, "historias_por_eje", 4) if d_cfg else 4))
    docs_por_hist = max(1, int(_campo(d_cfg, "documentos_por_historia", 3) if d_cfg else 3))
    resumen_max = max(100, int(_campo(d_cfg, "resumen_medio_max", 400) if d_cfg else 400))
    texto_max = max(200, int(_campo(d_cfg, "texto_oficial_max", 2500) if d_cfg else 2500))
    agenda_dias = max(1, int(_campo(d_cfg, "agenda_dias", 45) if d_cfg else 45))
    presupuesto = int(
        (_campo(d_cfg, "presupuesto_eje_compacto", 1000) if d_cfg else 1000)
        if perfil == "compacto"
        else (_campo(d_cfg, "presupuesto_eje_tokens", 1800) if d_cfg else 1800)
    )

    docs_sin_futuro = _filtrar_sin_futuro(documentos, hasta_u)
    docs_ventana = _solo_en_ventana(docs_sin_futuro, desde_u, hasta_u)

    intensidades = calcular_intensidad(
        docs_sin_futuro,
        ejes=ejes,
        desde_dt=desde_u,
        hasta_dt=hasta_u,
        observatorio_cfg=observatorio_cfg,
    )
    agenda = construir_agenda(
        hasta_u.date(),
        (hasta_u + timedelta(days=agenda_dias)).date(),
        eventos_config=agenda_eventos,
        bonos_datos=bonos_datos,
    )

    ids_docs_usados: set[Any] = set()
    fuentes_usadas: set[str] = set()
    ejes_ordenados = sorted(ejes, key=lambda e: str(_campo(e, "id")))
    ejes_out: dict[str, dict[str, Any]] = {}

    for eje_obj in ejes_ordenados:
        eid = str(_campo(eje_obj, "id"))
        historias_eje = agrupar_historias(
            docs_ventana,
            eje=eid,
            observatorio_cfg=observatorio_cfg,
            hasta_dt=hasta_u,
        )[:hist_por_eje]
        elegidas, bloque = _renderizar_historias_en_presupuesto(
            historias_eje,
            docs_por_historia=docs_por_hist,
            resumen_max=resumen_max,
            texto_max=texto_max,
            presupuesto_tokens=presupuesto,
        )
        for h in elegidas:
            for d in h["documentos"]:
                ids_docs_usados.add(d.get("doc") or d.get("url"))
                if d.get("fuente"):
                    fuentes_usadas.add(str(d["fuente"]))

        series_eje = {
            str(s): series_tablero.get(str(s)) if series_tablero is not None else None
            for s in (_campo(eje_obj, "series", ()) or ())
        }
        ejes_out[eid] = {
            "nombre": str(_campo(eje_obj, "nombre", eid)),
            "ambito": str(_campo(eje_obj, "ambito", "nacional")),
            "intensidad": intensidades.get(eid, {"nivel": "sin_referencia", "actual": 0, "promedio_semanal": None}),
            "series": series_eje,
            "clases": list(_campo(eje_obj, "clases", ()) or ()),
            "historias": elegidas,
            "bloque_texto": bloque,
            "tokens_estimados": len(bloque) // 4,
        }

    contenido_base = {
        "version_dossier": VERSION_DOSSIER,
        "version_clasificador": version_clasificador,
        "perfil": perfil,
        "desde": desde_u.isoformat(timespec="seconds"),
        "hasta": hasta_u.isoformat(timespec="seconds"),
        "documentos": len(ids_docs_usados),
        "fuentes": len(fuentes_usadas),
        "agenda": agenda,
        "ejes": ejes_out,
    }
    serializado = json.dumps(contenido_base, sort_keys=True, ensure_ascii=False)
    huella = hashlib.sha256(f"{serializado}|{version_clasificador}|{VERSION_DOSSIER}".encode()).hexdigest()
    return {**contenido_base, "huella": huella}
