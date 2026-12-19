"""Lectura de feeds RSS 2.0, RSS 1.0 (RDF) y Atom 1.0 sobre `xml_seguro` (`15/01` §4-§5)."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

from inversor.adaptadores.fuentes.noticias import urls, xml_seguro
from inversor.dominio.observatorio.documento import (
    AmbitoDocumento,
    DocumentoNormalizado,
    IdiomaDocumento,
    construir_huella_contenido,
)
from inversor.dominio.observatorio.texto import (
    LIMITE_RESUMEN,
    LIMITE_TEXTO,
    LIMITE_TITULO,
    recortar_oracion,
    sanear_texto,
)
from inversor.nucleo.errores import XmlRechazado
from inversor.nucleo.fechas import ZONA

TOLERANCIA_FECHA_FUTURA = timedelta(hours=1)


def parsear_fecha_feed(raw: str | None) -> datetime | None:
    """Convierte RFC 822 o ISO 8601 a `datetime` en zona de Buenos Aires, o `None` si falla."""
    texto = (raw or "").strip()
    if not texto:
        return None
    dt: datetime | None = None
    try:
        dt = parsedate_to_datetime(texto)
    except (TypeError, ValueError, IndexError):
        dt = None
    if dt is None:
        iso_txt = f"{texto[:-1]}+00:00" if texto.endswith(("Z", "z")) else texto
        try:
            dt = datetime.fromisoformat(iso_txt)
        except ValueError:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(ZONA)


def _texto_elemento(elem: ET.Element | None) -> str:
    if elem is None:
        return ""
    return "".join(elem.itertext()).strip()


def _hijos_locales(elem: ET.Element, nombre: str) -> list[ET.Element]:
    return [h for h in elem if xml_seguro.nombre_local(h.tag) == nombre]


def _primer_hijo_local(elem: ET.Element, *nombres: str) -> ET.Element | None:
    objetivos = set(nombres)
    for h in elem:
        if xml_seguro.nombre_local(h.tag) in objetivos:
            return h
    return None


def _texto_primero(elem: ET.Element, *nombres: str) -> str:
    for nombre in nombres:
        for h in elem:
            # Respetar orden de prioridad de `nombres`, ignorando `media:*`
            if "search.yahoo.com/mrss" in h.tag:
                continue
            if xml_seguro.nombre_local(h.tag) == nombre:
                val = _texto_elemento(h)
                if val:
                    return val
    return ""


def _extraer_enlace_atom(entry: ET.Element) -> str:
    enlaces = [h for h in entry if xml_seguro.nombre_local(h.tag) == "link"]
    for el in enlaces:
        rel = (el.attrib.get("rel") or "alternate").strip().lower()
        href = (el.attrib.get("href") or "").strip()
        if rel == "alternate" and href:
            return href
    for el in enlaces:
        href = (el.attrib.get("href") or "").strip()
        if href:
            return href
    return ""


def _extraer_campos(elem: ET.Element, es_atom: bool) -> tuple[str, str, str, str, str]:
    titulo = sanear_texto(_texto_primero(elem, "title"))
    if es_atom:
        link = _extraer_enlace_atom(elem)
        resumen_raw = _texto_primero(elem, "summary")
        contenido_raw = _texto_primero(elem, "content")
        fecha_raw = _texto_primero(elem, "published", "updated", "date")
    else:
        link = _texto_primero(elem, "link") or (
            elem.attrib.get("{http://www.w3.org/1999/02/22-rdf-syntax-ns#}about") or ""
        )
        resumen_raw = _texto_primero(elem, "description", "summary")
        contenido_raw = _texto_primero(elem, "encoded", "content")
        fecha_raw = _texto_primero(elem, "pubDate", "date", "published", "updated")
    resumen = sanear_texto(resumen_raw or contenido_raw)
    contenido = sanear_texto(contenido_raw) if contenido_raw else ""
    return titulo, link, resumen, contenido, fecha_raw


def parsear_feed(
    raw: bytes,
    *,
    fuente_id: str,
    oficial: bool,
    idioma: IdiomaDocumento,
    ambito: AmbitoDocumento,
    ahora: datetime,
    max_items: int = 200,
) -> tuple[list[DocumentoNormalizado], list[str]]:
    """Analiza bytes XML (RSS 2.0 / RSS 1.0 RDF / Atom 1.0) y devuelve `(documentos, avisos)`."""
    arbol = xml_seguro.parsear(raw)
    raiz = arbol.raiz
    tipo_raiz = xml_seguro.nombre_local(raiz.tag)
    if tipo_raiz not in ("rss", "RDF", "feed"):
        raise XmlRechazado("El documento XML no es RSS ni Atom reconocido.")

    avisos: list[str] = []
    if arbol.truncado:
        avisos.append(f"{fuente_id}: feed truncado a {xml_seguro.MAX_ELEMENTOS} elementos por seguridad.")

    es_atom = tipo_raiz == "feed"
    if es_atom:
        crudos = _hijos_locales(raiz, "entry")
    elif tipo_raiz == "RDF":
        crudos = _hijos_locales(raiz, "item")
        canal = _primer_hijo_local(raiz, "channel")
        if canal is not None and not crudos:
            crudos = _hijos_locales(canal, "item")
    else:
        canal = _primer_hijo_local(raiz, "channel")
        crudos = _hijos_locales(canal, "item") if canal is not None else []

    if arbol.truncado and arbol.abiertos:
        crudos = [el for el in crudos if id(el) not in arbol.abiertos]

    tope = max(1, min(int(max_items), 200))
    if len(crudos) > tope:
        avisos.append(f"{fuente_id}: el feed trajo {len(crudos)} ítems; se guardaron los primeros {tope}.")
        crudos = crudos[:tope]

    ahora_ba = (ahora if ahora.tzinfo else ahora.replace(tzinfo=timezone.utc)).astimezone(ZONA)
    limite_futuro = ahora_ba + TOLERANCIA_FECHA_FUTURA

    docs: list[DocumentoNormalizado] = []
    for elem in crudos:
        titulo_raw, enlace_raw, resumen_raw, texto_feed, fecha_raw = _extraer_campos(elem, es_atom)
        if not titulo_raw or not enlace_raw:
            continue
        enlace_info = urls.clasificar_enlace(enlace_raw, oficial=oficial)
        if enlace_info is None:
            continue
        url_canon, url_segura, marcas = enlace_info

        titulo_lim, rec_tit = recortar_oracion(titulo_raw, LIMITE_TITULO)
        resumen_lim: str | None = None
        rec_res = False
        if resumen_raw:
            resumen_lim, rec_res = recortar_oracion(resumen_raw, LIMITE_RESUMEN)

        texto_lim: str | None = None
        rec_txt = False
        if oficial and texto_feed:
            texto_lim, rec_txt = recortar_oracion(texto_feed, LIMITE_TEXTO)
        if rec_tit or rec_res or rec_txt:
            marcas.append("recortado")

        pub = parsear_fecha_feed(fecha_raw)
        if pub is None:
            marcas.append("sin_fecha")
        elif pub > limite_futuro:
            # Una nota fechada en el futuro no se puede fechar con confianza: se descarta entera (`inversor7` A3).
            avisos.append(f"{fuente_id}: ítem con fecha futura descartado: '{titulo_lim[:60]}'.")
            continue

        h_url = urls.huella_url(url_canon)
        h_cont = construir_huella_contenido(titulo_lim, resumen_lim, texto_lim)
        docs.append(
            DocumentoNormalizado(
                fuente=fuente_id,
                origen="feed",
                url=url_canon,
                url_segura=url_segura,
                huella_url=h_url,
                titulo=titulo_lim,
                resumen=resumen_lim,
                texto=texto_lim,
                idioma=idioma,
                ambito=ambito,
                oficial=oficial,
                publicado=pub,
                marcas=tuple(dict.fromkeys(marcas)),
                huella_contenido=h_cont,
            )
        )
    return docs, avisos
