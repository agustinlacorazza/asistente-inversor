"""Catálogo citable, normalización y validación estricta de evidencia para propuestas de IA (v4 §2.4)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Literal

from inversor.nucleo.huella import huella_json

TipoItemEvidencia = Literal["eje", "hecho", "marca"]

_ORDEN_TIPO: dict[TipoItemEvidencia, int] = {"eje": 0, "hecho": 1, "marca": 2}
_LIMITE_HECHOS = 40
_LIMITE_MARCAS = 80
_CONFIANZA_ORDEN = {"alta": 0, "media": 1, "baja": 2}

_RE_MARCA = re.compile(r"\{\{\s*([^{}\s]+)\s*\}\}")
_RE_HECHO_CORCHETE = re.compile(r"\[\[([^\[\]\s]+)\]\]")
_RE_CODIGO_LIBRE = re.compile(r"\b([A-Za-z]{2}[_-][A-Za-z0-9]{2,}(?:[.-][A-Za-z0-9]+)*|[Hh]-[A-Za-z0-9-]+)\b")
_RE_MARCA_LIBRE = re.compile(r"\b([a-z]{2,}\.[a-z0-9_.-]+)\b")


@dataclass(frozen=True)
class ItemEvidencia:
    id: str
    tipo: TipoItemEvidencia
    titulo: str
    detalle: str


@dataclass(frozen=True)
class CatalogoEvidencia:
    items: tuple[ItemEvidencia, ...]
    por_id: dict[str, ItemEvidencia]
    mapa_normalizado: dict[str, str]
    huella: str
    ids_citables: tuple[str, ...]


@dataclass(frozen=True)
class ResultadoEvidencia:
    estado: Literal["ok", "sin_respaldo"]
    validos: list[str]
    invalidos: list[str]


def _es_privada(info: Any) -> bool:
    return isinstance(info, (list, tuple)) and len(info) >= 3 and bool(info[2])


def _clave_normalizada(raw: str) -> str:
    limpio = raw.strip()
    if limpio.startswith("{{") and limpio.endswith("}}"):
        limpio = limpio[2:-2].strip()
    elif limpio.startswith("[[") and limpio.endswith("]]"):
        limpio = limpio[2:-2].strip()
    limpio = limpio.strip("\"'`.,;:")
    return limpio


def _variantes_lookup(limpio: str) -> tuple[str, ...]:
    if not limpio:
        return ()
    candidatos = [
        limpio,
        limpio.lower(),
        limpio.upper(),
        limpio.upper().replace("_", "-"),
        limpio.upper().replace("_", "."),
        limpio.lower().replace("-", "_"),
    ]
    return tuple(dict.fromkeys(c for c in candidatos if c))


def _prioridad_marca(clave: str, tickers_cartera: set[str]) -> tuple[int, str]:
    if clave.startswith(("ar.", "mundo.")):
        return (0, clave)
    if clave.startswith("cartera."):
        return (1, clave)
    partes = clave.split(".")
    if len(partes) >= 2 and partes[1] in tickers_cartera:
        return (2, clave)
    return (3, clave)


def construir_catalogo(
    tesis: dict[str, Any] | None,
    hechos_validos: list[dict[str, Any]] | tuple[dict[str, Any], ...] | None,
    disponibles: dict[str, Any] | None,
    base_filas: list[dict[str, Any]] | tuple[dict[str, Any], ...] | None = None,
    ejes_meta: dict[str, str] | None = None,
) -> CatalogoEvidencia:
    """Construye catálogo determinista (eje/hecho/marca), excluyendo marcas privadas y con huella SHA-256."""
    items_eje: list[ItemEvidencia] = []
    if isinstance(tesis, dict):
        vistos_eje: set[str] = set()
        for e in tesis.get("ejes") or ():
            eid_raw = str(e.get("eje") or "").strip().upper().replace("_", "-")
            estado_e = str(e.get("estado") or "").strip()
            if not eid_raw or not estado_e or eid_raw in vistos_eje:
                continue
            vistos_eje.add(eid_raw)
            titulo_eje = (ejes_meta or {}).get(eid_raw) or eid_raw
            conv = str(e.get("conviccion") or "").strip()
            lect = str(e.get("lectura") or "").strip()
            detalle = f"estado {estado_e}" + (f", convicción {conv}" if conv else "")
            if lect:
                detalle = f"{detalle} · {lect[:80]}"
            items_eje.append(ItemEvidencia(id=eid_raw, tipo="eje", titulo=titulo_eje, detalle=detalle))

    items_hecho_cand: list[tuple[tuple[int, str, str], ItemEvidencia]] = []
    vistos_hecho: set[str] = set()
    for h in hechos_validos or ():
        hid = str(h.get("codigo") or h.get("id") or "").strip()
        if not hid or hid in vistos_hecho:
            continue
        vistos_hecho.add(hid)
        conf = _CONFIANZA_ORDEN.get(str(h.get("confianza") or "").lower(), 3)
        fecha_h = str(h.get("fecha_hecho") or "")
        afirm = str(h.get("afirmacion") or "").strip()
        eje_h = str(h.get("eje") or "").strip()
        titulo_h = afirm[:70] if afirm else (f"Hecho {hid}" if not eje_h else f"{eje_h} · {hid}")
        items_hecho_cand.append(
            (
                (conf, "" if not fecha_h else f"~{fecha_h}", hid),
                ItemEvidencia(id=hid, tipo="hecho", titulo=titulo_h, detalle=afirm[:120] or eje_h),
            )
        )
    # Orden por confianza asc, fecha desc, id asc para elegir top 40 deterministas
    items_hecho_cand.sort(
        key=lambda par: (
            par[0][0],
            -(
                int(par[0][1].replace("~", "").replace("-", "") or "0")
                if par[0][1].startswith("~") and par[0][1][1:].replace("-", "").isdigit()
                else 0
            ),
            par[1].id,
        )
    )
    items_hecho = [par[1] for par in items_hecho_cand[:_LIMITE_HECHOS]]

    tickers_cartera = {str(f.get("ticker") or "") for f in (base_filas or ()) if f.get("ticker")}
    marcas_cand: list[tuple[tuple[int, str], ItemEvidencia]] = []
    for k, info in (disponibles or {}).items():
        if _es_privada(info):
            continue
        clave = str(k).strip()
        if not clave:
            continue
        val_txt = str(info[0]) if isinstance(info, (list, tuple)) and len(info) >= 1 else ""
        desc_txt = str(info[1]) if isinstance(info, (list, tuple)) and len(info) >= 2 else clave
        marcas_cand.append(
            (
                _prioridad_marca(clave, tickers_cartera),
                ItemEvidencia(id=clave, tipo="marca", titulo=desc_txt[:80], detalle=val_txt),
            )
        )
    marcas_cand.sort(key=lambda par: par[0])
    items_marca = [par[1] for par in marcas_cand[:_LIMITE_MARCAS]]

    todos = items_eje + items_hecho + items_marca
    todos.sort(key=lambda it: (_ORDEN_TIPO[it.tipo], it.id))

    por_id: dict[str, ItemEvidencia] = {}
    mapa_norm: dict[str, str] = {}
    for it in todos:
        por_id[it.id] = it
        for var in _variantes_lookup(it.id):
            mapa_norm.setdefault(var, it.id)

    huella = huella_json([{"id": it.id, "tipo": it.tipo, "titulo": it.titulo, "detalle": it.detalle} for it in todos])
    return CatalogoEvidencia(
        items=tuple(todos),
        por_id=por_id,
        mapa_normalizado=mapa_norm,
        huella=huella,
        ids_citables=tuple(it.id for it in todos),
    )


def formatear_bloque_evidencia(catalogo: CatalogoEvidencia) -> str:
    if not catalogo.items:
        return "Evidencia que podés citar (sin ítems disponibles en esta corrida)."
    lineas = ['Evidencia que podés citar (usá el id exacto en "evidencia"):']
    for it in catalogo.items:
        lineas.append(f"- {it.id} · {it.titulo} · {it.detalle}")
    return "\n".join(lineas)


def normalizar_id_evidencia(raw: str, catalogo: CatalogoEvidencia) -> str | None:
    limpio = _clave_normalizada(raw)
    for var in _variantes_lookup(limpio):
        hallado = catalogo.mapa_normalizado.get(var)
        if hallado is not None:
            return hallado
    return None


def validar_ajuste(ajuste: dict[str, Any], catalogo: CatalogoEvidencia) -> ResultadoEvidencia:
    """Normaliza IDs de `evidencia` (o fallback en `motivo`) contra `catalogo` (§2.4.2c)."""
    ev_raw = ajuste.get("evidencia")
    candidatos: list[str] = []
    if isinstance(ev_raw, str):
        if ev_raw.strip():
            candidatos.append(ev_raw)
    elif isinstance(ev_raw, (list, tuple)):
        candidatos.extend(str(x) for x in ev_raw if str(x).strip())

    validos: list[str] = []
    invalidos: list[str] = []
    for c in candidatos:
        norm = normalizar_id_evidencia(c, catalogo)
        if norm is not None:
            if norm not in validos:
                validos.append(norm)
        else:
            limp = _clave_normalizada(c)
            if limp and limp not in invalidos:
                invalidos.append(limp)

    # Paso 3: compatibilidad con respuestas sin `evidencia` o sin válidos -> buscar IDs dentro de `motivo`
    if not validos:
        motivo = str(ajuste.get("motivo") or "")
        encontrados_motivo: list[str] = []
        for regex in (_RE_MARCA, _RE_HECHO_CORCHETE, _RE_CODIGO_LIBRE, _RE_MARCA_LIBRE):
            for m in regex.finditer(motivo):
                encontrados_motivo.append(m.group(1))
        for raw_m in encontrados_motivo:
            norm = normalizar_id_evidencia(raw_m, catalogo)
            if norm is not None and norm not in validos:
                validos.append(norm)

    estado: Literal["ok", "sin_respaldo"] = "ok" if validos else "sin_respaldo"
    return ResultadoEvidencia(estado=estado, validos=validos, invalidos=invalidos)
