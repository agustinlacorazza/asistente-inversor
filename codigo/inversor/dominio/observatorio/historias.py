"""Agrupación determinista de documentos en historias y puntaje de relevancia (`15/02` §4-§5)."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from datetime import datetime, timedelta, timezone
from typing import Any

from inversor.dominio.observatorio.texto import normalizar
from inversor.nucleo.fechas import ahora_utc

_STOPWORDS = frozenset(
    {
        "de",
        "la",
        "el",
        "en",
        "y",
        "a",
        "los",
        "las",
        "un",
        "una",
        "unos",
        "unas",
        "por",
        "para",
        "con",
        "sin",
        "sobre",
        "del",
        "al",
        "se",
        "su",
        "sus",
        "que",
        "the",
        "and",
        "for",
        "with",
        "from",
        "that",
        "this",
        "on",
        "in",
        "of",
        "to",
        "by",
        "do",
        "da",
        "dos",
        "das",
        "no",
        "na",
        "em",
        "com",
        "por",
        "para",
    }
)


def _campo(obj: Any, nombre: str, defecto: Any = None) -> Any:
    if isinstance(obj, Mapping):
        return obj.get(nombre, defecto)
    return getattr(obj, nombre, defecto)


def _parsear_fecha_doc(doc: Mapping[str, Any]) -> datetime:
    for clave in ("publicado", "obtenido"):
        raw = doc.get(clave)
        if not raw:
            continue
        if isinstance(raw, datetime):
            return raw if raw.tzinfo else raw.replace(tzinfo=timezone.utc)
        try:
            dt = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return datetime(1970, 1, 1, tzinfo=timezone.utc)


def _tokens_firma(doc: Mapping[str, Any]) -> frozenset[str]:
    titulo = str(doc.get("titulo") or "")
    resumen = str(doc.get("resumen") or "")[:200]
    norm = normalizar(f"{titulo} {resumen}")
    tokens = [t for t in norm.split() if len(t) >= 3 and t not in _STOPWORDS]
    return frozenset(tokens)


def _jaccard(a: frozenset[str], b: frozenset[str]) -> float:
    if not a or not b:
        return 0.0
    union = len(a | b)
    return len(a & b) / union if union else 0.0


def _clave_canonica_doc(doc: Mapping[str, Any], eje: str) -> tuple:
    dt = _parsear_fecha_doc(doc)
    puntaje = 0
    for ej in doc.get("ejes") or ():
        if isinstance(ej, Mapping) and ej.get("eje") == eje:
            puntaje = int(ej.get("puntaje") or 0)
            break
    huella = str(doc.get("huella_url") or "")
    return (
        0 if doc.get("oficial") else 1,
        -puntaje,
        -dt.timestamp(),
        huella,
    )


def _orden_doc_historia(doc: Mapping[str, Any], eje: str) -> tuple:
    dt = _parsear_fecha_doc(doc)
    puntaje = 0
    for ej in doc.get("ejes") or ():
        if isinstance(ej, Mapping) and ej.get("eje") == eje:
            puntaje = int(ej.get("puntaje") or 0)
            break
    return (
        0 if doc.get("oficial") else 1,
        -dt.timestamp(),
        -puntaje,
        str(doc.get("huella_url") or ""),
    )


def calcular_relevancia(
    docs_historia: Sequence[Mapping[str, Any]],
    *,
    eje: str,
    observatorio_cfg: Any = None,
    hasta_dt: datetime | None = None,
) -> float:
    """Puntaje determinista de una historia según pesos oficiales de `observatorio.json` (§5)."""
    rel_cfg = _campo(observatorio_cfg, "relevancia") if observatorio_cfg else None
    w_oficial = float(_campo(rel_cfg, "oficial", 3) if rel_cfg else 3)
    w_fuentes_tope = int(_campo(rel_cfg, "fuentes_tope", 4) if rel_cfg else 4)
    w_instrumento = float(_campo(rel_cfg, "instrumento", 2) if rel_cfg else 2)
    w_eje_fuerte = float(_campo(rel_cfg, "eje_fuerte", 2) if rel_cfg else 2)
    w_recencia_max = float(_campo(rel_cfg, "recencia_max", 3) if rel_cfg else 3)
    vida_media = max(1.0, float(_campo(rel_cfg, "recencia_vida_media_dias", 7) if rel_cfg else 7))

    clasif_cfg = _campo(observatorio_cfg, "clasificacion") if observatorio_cfg else None
    umbral_eje = int(_campo(clasif_cfg, "umbral_eje", 4) if clasif_cfg else 4)

    es_oficial = any(bool(d.get("oficial")) for d in docs_historia)
    fuentes_unicas = len({str(d.get("fuente") or "") for d in docs_historia if d.get("fuente")})
    tiene_instrumento = any(bool(d.get("instrumentos")) for d in docs_historia)
    max_puntaje_eje = max(
        (
            int(ej.get("puntaje") or 0)
            for d in docs_historia
            for ej in (d.get("ejes") or ())
            if isinstance(ej, Mapping) and ej.get("eje") == eje
        ),
        default=0,
    )
    eje_fuerte = max_puntaje_eje >= (umbral_eje * 2)

    ref = hasta_dt or ahora_utc()
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)
    dt_mas_reciente = max(_parsear_fecha_doc(d) for d in docs_historia)
    dias_edad = max(0.0, (ref - dt_mas_reciente).total_seconds() / 86400.0)
    recencia = w_recencia_max * math.exp(-math.log(2.0) * dias_edad / vida_media)

    puntaje = 0.0
    if es_oficial:
        puntaje += w_oficial
    puntaje += float(min(max(0, fuentes_unicas - 1), w_fuentes_tope))
    if tiene_instrumento:
        puntaje += w_instrumento
    if eje_fuerte:
        puntaje += w_eje_fuerte
    puntaje += recencia
    return round(puntaje, 4)


def agrupar_historias(
    documentos: Sequence[Mapping[str, Any]],
    *,
    eje: str | None = None,
    observatorio_cfg: Any = None,
    hasta_dt: datetime | None = None,
) -> list[dict[str, Any]]:
    """Agrupa documentos en historias por `(eje, ventana 72h, Jaccard >= 0.5)` independiente del orden."""
    hist_cfg = _campo(observatorio_cfg, "historias") if observatorio_cfg else None
    ventana_horas = float(_campo(hist_cfg, "ventana_horas", 72) if hist_cfg else 72)
    jaccard_min = float(_campo(hist_cfg, "jaccard_minimo", 0.5) if hist_cfg else 0.5)
    ventana = timedelta(hours=ventana_horas)

    por_eje: dict[str, list[tuple[Mapping[str, Any], datetime, frozenset[str]]]] = {}
    for doc in documentos:
        dt = _parsear_fecha_doc(doc)
        toks = _tokens_firma(doc)
        vistas_eje: set[str] = set()
        for ej in doc.get("ejes") or ():
            eid = str(ej.get("eje") if isinstance(ej, Mapping) else ej)
            if not eid or eid in vistas_eje:
                continue
            if eje is not None and eid != eje:
                continue
            vistas_eje.add(eid)
            por_eje.setdefault(eid, []).append((doc, dt, toks))

    historias: list[dict[str, Any]] = []
    for eid in sorted(por_eje):
        items = sorted(por_eje[eid], key=lambda x: _clave_canonica_doc(x[0], eid))
        n = len(items)
        # Grafo no dirigido de similitud; sus componentes conexos son invariantes a permutaciones.
        ady: list[list[int]] = [[] for _ in range(n)]
        for i in range(n):
            _, dt_i, toks_i = items[i]
            for j in range(i + 1, n):
                _, dt_j, toks_j = items[j]
                if abs(dt_i - dt_j) <= ventana and _jaccard(toks_i, toks_j) >= jaccard_min:
                    ady[i].append(j)
                    ady[j].append(i)

        visitado = [False] * n
        for i in range(n):
            if visitado[i]:
                continue
            pila = [i]
            visitado[i] = True
            comp_idx: list[int] = []
            while pila:
                u = pila.pop()
                comp_idx.append(u)
                for v in ady[u]:
                    if not visitado[v]:
                        visitado[v] = True
                        pila.append(v)

            docs_grupo = sorted((items[k][0] for k in comp_idx), key=lambda d: _orden_doc_historia(d, eid))
            rep = min(docs_grupo, key=lambda d: _clave_canonica_doc(d, eid))
            rel = calcular_relevancia(docs_grupo, eje=eid, observatorio_cfg=observatorio_cfg, hasta_dt=hasta_dt)
            dt_ult = max(_parsear_fecha_doc(d) for d in docs_grupo)
            fuentes_unicas = sorted({str(d.get("fuente") or "") for d in docs_grupo if d.get("fuente")})
            instrumentos = sorted(
                {str(tk) for d in docs_grupo for tk in (d.get("instrumentos") or ()) if str(tk).strip()}
            )
            historias.append(
                {
                    "eje": eid,
                    "titulo": str(rep.get("titulo") or ""),
                    "oficial": any(bool(d.get("oficial")) for d in docs_grupo),
                    "relevancia": rel,
                    "ultima_fecha": dt_ult.isoformat(timespec="seconds"),
                    "fuentes_unicas": len(fuentes_unicas),
                    "fuentes": fuentes_unicas,
                    "instrumentos": instrumentos,
                    "huella_rep": str(rep.get("huella_url") or ""),
                    "documentos": docs_grupo,
                }
            )

    historias.sort(
        key=lambda h: (
            -float(h["relevancia"]),
            -_parsear_fecha_doc({"publicado": h["ultima_fecha"]}).timestamp(),
            h["eje"],
            h["huella_rep"],
        )
    )
    return historias
