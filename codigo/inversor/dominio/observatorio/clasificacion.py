"""Clasificación determinista de noticias y comunicados por ejes económicos (`15/02` §2)."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping, Sequence
from typing import Any

from inversor.dominio.observatorio.documento import DocumentoNormalizado
from inversor.dominio.observatorio.texto import normalizar

VERSION_CODIGO_CLASIFICADOR = "1"
_SEPARADOR_ORACION = re.compile(r"[.!?\n]+")


def _campo(obj: Any, nombre: str, defecto: Any = None) -> Any:
    if isinstance(obj, Mapping):
        return obj.get(nombre, defecto)
    return getattr(obj, nombre, defecto)


def _eje_a_dict(eje: Any) -> dict[str, Any]:
    if hasattr(eje, "model_dump"):
        return dict(eje.model_dump(mode="json"))
    if isinstance(eje, Mapping):
        return dict(eje)
    return {
        "id": _campo(eje, "id"),
        "nombre": _campo(eje, "nombre"),
        "ambito": _campo(eje, "ambito"),
        "palabras": dict(_campo(eje, "palabras", {}) or {}),
        "entidades": dict(_campo(eje, "entidades", {}) or {}),
        "excluir": list(_campo(eje, "excluir", ()) or ()),
        "series": list(_campo(eje, "series", ()) or ()),
        "clases": list(_campo(eje, "clases", ()) or ()),
    }


def version_clasificador(ejes: Sequence[Any], version_codigo: str = VERSION_CODIGO_CLASIFICADOR) -> str:
    """Huella determinista de la configuración de ejes + versión del código (`15/02` §2)."""
    bruto = [_eje_a_dict(e) for e in ejes]
    serializado = json.dumps({"v": version_codigo, "ejes": bruto}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(serializado.encode("utf-8")).hexdigest()[:16]


def _oraciones_normalizadas(texto: str) -> list[str]:
    if not texto:
        return []
    salida: list[str] = []
    for frag in _SEPARADOR_ORACION.split(texto):
        norm = normalizar(frag)
        if norm:
            salida.append(norm)
    return salida


def _contar_termino(orac_norm: str, termino_norm: str) -> int:
    if not termino_norm or not orac_norm:
        return 0
    patron = rf"(?<!\w){re.escape(termino_norm)}(?!\w)"
    return len(re.findall(patron, orac_norm))


def _extraer_tickers_universo(
    universo: Mapping[str, Any] | None,
    bonos: Mapping[str, Any] | None,
) -> dict[str, list[str]]:
    """Mapa `ticker -> [alias opcionales]` leyendo `universo.json`, `bonos.json` o estructura de prueba."""
    mapa: dict[str, list[str]] = {}
    if isinstance(universo, Mapping):
        vehiculos = universo.get("vehiculos")
        if isinstance(vehiculos, Mapping):
            for grupo in vehiculos.values():
                if not isinstance(grupo, Mapping):
                    continue
                for ticker, meta in grupo.items():
                    tk = str(ticker).strip()
                    if not tk:
                        continue
                    alias: list[str] = []
                    if isinstance(meta, Mapping) and isinstance(meta.get("alias"), list):
                        alias = [str(a).strip() for a in meta["alias"] if str(a).strip()]
                    mapa[tk] = alias
        for seccion in ("renta_variable", "acciones_ar", "adr_usd"):
            bloque = universo.get(seccion)
            if not isinstance(bloque, Mapping):
                continue
            for ticker, meta in bloque.items():
                tk = str(ticker).strip()
                if not tk:
                    continue
                alias = list(mapa.get(tk, []))
                if isinstance(meta, list) and meta:
                    nom = str(meta[0]).strip()
                    if nom and nom.lower() != tk.lower() and nom not in alias:
                        alias.append(nom)
                elif isinstance(meta, str) and meta.strip() and meta.strip().lower() != tk.lower():
                    alias.append(meta.strip())
                mapa[tk] = alias

    if isinstance(bonos, Mapping):
        sub_bonos = bonos.get("bonos")
        bloque_bonos: Mapping[str, Any] = sub_bonos if isinstance(sub_bonos, Mapping) else bonos
        for ticker in bloque_bonos:
            tk = str(ticker).strip()
            if not tk or tk.startswith("_") or tk == "cronogramas":
                continue
            if tk not in mapa:
                mapa[tk] = []
    return mapa


def _detectar_instrumentos(texto_original: str, mapa_tickers: dict[str, list[str]]) -> list[str]:
    encontrados: list[str] = []
    for ticker in sorted(mapa_tickers):
        if re.search(rf"\b{re.escape(ticker)}\b", texto_original):
            encontrados.append(ticker)
            continue
        for alias in mapa_tickers[ticker]:
            if re.search(rf"\b{re.escape(alias)}\b", texto_original, flags=re.IGNORECASE):
                encontrados.append(ticker)
                break
    return encontrados


def clasificar(
    documento: DocumentoNormalizado,
    ejes: Sequence[Any],
    *,
    ejes_sugeridos: Sequence[str] = (),
    universo: Mapping[str, Any] | None = None,
    bonos: Mapping[str, Any] | None = None,
    umbral_eje: int = 4,
    max_ejes_por_documento: int = 3,
    bonus_eje_sugerido: int = 2,
) -> dict[str, Any]:
    """Clasifica determinísticamente un documento en ejes, instrumentos y entidades."""
    oraciones_titulo = _oraciones_normalizadas(documento.titulo)
    oraciones_cuerpo = _oraciones_normalizadas(f"{documento.resumen or ''}\n{documento.texto or ''}")
    sugeridos_set = {str(s) for s in ejes_sugeridos}

    puntajes: list[tuple[str, int, dict[str, list[str]]]] = []
    for eje in ejes:
        eid = str(_campo(eje, "id"))
        palabras = _campo(eje, "palabras", {}) or {}
        excluir = [normalizar(str(x)) for x in (_campo(eje, "excluir", ()) or ()) if normalizar(str(x))]
        entidades_map = _campo(eje, "entidades", {}) or {}

        puntos = 0
        for orac in oraciones_titulo:
            if any(_contar_termino(orac, ex) > 0 for ex in excluir):
                continue
            for pal, peso in palabras.items():
                cant = _contar_termino(orac, normalizar(str(pal)))
                if cant > 0:
                    puntos += int(peso) * cant * 3

        for orac in oraciones_cuerpo:
            if any(_contar_termino(orac, ex) > 0 for ex in excluir):
                continue
            for pal, peso in palabras.items():
                cant = _contar_termino(orac, normalizar(str(pal)))
                if cant > 0:
                    puntos += int(peso) * cant

        if eid in sugeridos_set and int(bonus_eje_sugerido) > 0:
            puntos += int(bonus_eje_sugerido)

        if puntos >= int(umbral_eje):
            puntajes.append((eid, puntos, dict(entidades_map)))

    puntajes.sort(key=lambda item: (-item[1], item[0]))
    elegidos = puntajes[: max(1, int(max_ejes_por_documento))]

    texto_norm_total = normalizar(f"{documento.titulo}\n{documento.resumen or ''}\n{documento.texto or ''}")
    entidades: list[str] = []
    vistas_ent: set[str] = set()
    for _eid, _pts, ent_map in elegidos:
        for canon, aliases in ent_map.items():
            if canon in vistas_ent:
                continue
            candidatos = [str(canon), *[str(a) for a in (aliases or ())]]
            if any(_contar_termino(texto_norm_total, normalizar(c)) > 0 for c in candidatos if normalizar(c)):
                vistas_ent.add(str(canon))
                entidades.append(str(canon))

    texto_orig = f"{documento.titulo}\n{documento.resumen or ''}\n{documento.texto or ''}"
    mapa_tickers = _extraer_tickers_universo(universo, bonos)
    instrumentos = _detectar_instrumentos(texto_orig, mapa_tickers)

    return {
        "ejes": [{"eje": eid, "puntaje": pts} for eid, pts, _ in elegidos],
        "instrumentos": instrumentos,
        "entidades": sorted(entidades),
        "sin_eje": (not documento.oficial) and (len(elegidos) == 0),
    }
