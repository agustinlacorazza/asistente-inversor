"""Verificación determinista y textual de citas y cifras citadas (`15/03` §4-§5)."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any

from inversor.dominio.observatorio.texto import normalizar

_COMILLAS_TIPOGRAFICAS = str.maketrans({"“": '"', "”": '"', "„": '"', "«": '"', "»": '"', "‘": "'", "’": "'"})
_CIFRA_AFIRMACION = re.compile(r"(?:US)?\$\s?\d+(?:[.,]\d+)?|\d+[.,]\d+|\d+\s?%|\b\d{2,}\b")
_PREFIJO_DOSSIER = re.compile(r"^\s*(?:resumen|texto)\s*:\s*", re.IGNORECASE)


def normalizar_para_cita(texto: str) -> str:
    """Normaliza comillas tipográficas, mayúsculas, acentos y espacios manteniendo dígitos y símbolos."""
    return normalizar(str(texto or "").translate(_COMILLAS_TIPOGRAFICAS))


def extraer_cifras_afirmacion(afirmacion: str) -> list[str]:
    """Extrae cifras compuestas y enteros de 2+ dígitos de una afirmación (`15/03` §5)."""
    return [m.group(0).strip() for m in _CIFRA_AFIRMACION.finditer(str(afirmacion or ""))]


def _cifra_en_citas(cifra: str, citas_norm: Sequence[str]) -> bool:
    objetivo = normalizar_para_cita(cifra).replace(" %", "%").replace("$ ", "$")
    if not objetivo:
        return True
    es_entero_puro = objetivo.isdigit()
    for cita in citas_norm:
        cita_compacta = cita.replace(" %", "%").replace("$ ", "$")
        if es_entero_puro:
            if re.search(rf"(?<!\d){re.escape(objetivo)}(?!\d)", cita_compacta):
                return True
        elif objetivo in cita_compacta:
            return True
    return False


def _texto_completo_doc(meta: Mapping[str, Any], completo: Mapping[str, Any] | None) -> str:
    fuente_txt = completo if completo is not None else meta
    partes = [
        str(fuente_txt.get("titulo") or meta.get("titulo") or ""),
        str(fuente_txt.get("resumen") or ""),
        str(fuente_txt.get("texto") or ""),
    ]
    return normalizar_para_cita("\n".join(p for p in partes if p))


def _mapa_docs_del_eje(docs_del_eje: Sequence[Mapping[str, Any]]) -> dict[str, Mapping[str, Any]]:
    mapa: dict[str, Mapping[str, Any]] = {}
    for d in docs_del_eje:
        tag = str(d.get("doc") or d.get("id") or "")
        if tag:
            mapa[tag] = d
    return mapa


def verificar_hechos_eje(
    entrega_cruda: Mapping[str, Any],
    *,
    eje: str,
    docs_del_eje: Sequence[Mapping[str, Any]],
    documentos_por_tag: Mapping[str, Mapping[str, Any]] | None = None,
    max_hechos: int = 8,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Valida citas textuales y cifras citadas de un lector (`15/03` §4-§5). Devuelve `(validos, descartados)`."""
    docs_mapa = _mapa_docs_del_eje(docs_del_eje)
    textos_docs = {
        tag: _texto_completo_doc(meta, documentos_por_tag.get(tag) if documentos_por_tag else None)
        for tag, meta in docs_mapa.items()
    }

    validos: list[dict[str, Any]] = []
    descartados: list[dict[str, Any]] = []

    crudos = list(entrega_cruda.get("hechos") or ())[: max(1, int(max_hechos))]
    for item in crudos:
        citas_crudas = list(item.get("citas") or ())
        citas_validas: list[dict[str, Any]] = []
        motivos_cita: list[str] = []

        for c in citas_crudas:
            doc_tag = str(c.get("doc") or "")
            texto_cita = _PREFIJO_DOSSIER.sub("", str(c.get("texto") or ""))
            if doc_tag not in docs_mapa:
                motivos_cita.append("doc_fuera_del_eje")
                continue
            cita_norm = normalizar_para_cita(texto_cita)
            if len(cita_norm) < 4 or cita_norm not in textos_docs[doc_tag]:
                motivos_cita.append("cita_inexistente")
                continue
            meta = docs_mapa[doc_tag]
            citas_validas.append(
                {
                    "doc": doc_tag,
                    "fuente": str(meta.get("fuente") or "s/d"),
                    "oficial": bool(meta.get("oficial")),
                    "fecha": meta.get("fecha"),
                    "titulo": str(meta.get("titulo") or ""),
                    "url": meta.get("url"),
                    "texto": texto_cita.strip(),
                }
            )

        if not citas_validas:
            motivo_fin = (
                "doc_fuera_del_eje"
                if motivos_cita and all(m == "doc_fuera_del_eje" for m in motivos_cita)
                else "cita_inexistente"
            )
            descartados.append({**dict(item), "eje": eje, "motivo": motivo_fin})
            continue

        afirmacion = str(item.get("afirmacion") or "").strip()
        citas_norm_validas = [normalizar_para_cita(c["texto"]) for c in citas_validas]
        cifras = extraer_cifras_afirmacion(afirmacion)
        if any(not _cifra_en_citas(cf, citas_norm_validas) for cf in cifras):
            descartados.append({**dict(item), "eje": eje, "motivo": "cifra_sin_cita"})
            continue

        hay_oficial = any(c["oficial"] for c in citas_validas)
        fuentes_distintas = len({c["fuente"] for c in citas_validas})
        tipo = str(item.get("tipo") or "analisis_de_terceros")
        if tipo == "dato_oficial" and not hay_oficial:
            tipo = "analisis_de_terceros"

        confianza = str(item.get("confianza") or "media")
        if tipo == "rumor" or (not hay_oficial and fuentes_distintas <= 1):
            confianza = "baja"

        codigo = f"{eje}.{len(validos) + 1}"
        validos.append(
            {
                "codigo": codigo,
                "eje": eje,
                "afirmacion": afirmacion,
                "tipo": tipo,
                "actores": list(item.get("actores") or ()),
                "efecto": dict(item.get("efecto") or {}),
                "confianza": confianza,
                "fuentes_distintas": fuentes_distintas,
                "citas": citas_validas,
            }
        )

    return validos, descartados
