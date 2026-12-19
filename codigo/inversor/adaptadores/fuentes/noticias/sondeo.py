"""Sondeo de una dirección de feed: ¿es RSS o Atom?, ¿cuántos ítems trae?, ¿qué feeds ofrece si es una página?

Reutiliza el cliente HTTP con límites (https, puerto 443, sin cookies, tope de bytes), `xml_seguro` (sin DOCTYPE ni
entidades) y `robots.txt`. No guarda nada: solo lee y responde. Nunca lanza por un problema de la fuente: lo devuelve
en `ResultadoSondeo.motivo` (`inversor7` A2).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from html.parser import HTMLParser
from urllib.parse import urldefrag, urljoin, urlsplit

from inversor.adaptadores.fuentes.http import ClienteHttp
from inversor.adaptadores.fuentes.noticias import robots, urls, xml_seguro
from inversor.adaptadores.fuentes.noticias.adaptador import DescargadorNoticias
from inversor.nucleo.errores import ErrorFuente, ErrorNoticias, XmlRechazado

MAX_CANDIDATOS = 10
_MAX_BYTES_SONDEO = 2 * 1024 * 1024
_TIPOS_ACEPTADOS = (
    "application/rss+xml",
    "application/atom+xml",
    "application/rdf+xml",
    "application/xml",
    "text/xml",
    "text/plain",
    "text/html",
    "application/xhtml+xml",
)
_TIPOS_FEED_LINK = ("application/rss+xml", "application/atom+xml")
_SUFIJOS_FEED = (".xml", ".rss", ".atom")
_SEGMENTOS_FEED = frozenset({"feed", "feeds", "rss", "atom"})
_ESPACIOS_RE = re.compile(r"\s+")


@dataclass(frozen=True, slots=True)
class CandidatoFeed:
    """Una dirección que parece un feed dentro de una página HTML."""

    url: str
    titulo: str


@dataclass(frozen=True, slots=True)
class ResultadoSondeo:
    """Resultado del sondeo. `es_feed=False` trae un `motivo`; `es_pagina` distingue una página HTML de un fallo."""

    es_feed: bool
    es_pagina: bool = False
    items: int = 0
    titulo: str | None = None
    candidatos: tuple[CandidatoFeed, ...] = ()
    motivo: str | None = None
    url_final: str | None = None


def _fallo(motivo: str, *, url_final: str | None = None) -> ResultadoSondeo:
    return ResultadoSondeo(es_feed=False, motivo=_ESPACIOS_RE.sub(" ", motivo).strip()[:300], url_final=url_final)


def _limpiar_titulo(texto: str, defecto: str = "") -> str:
    limpio = _ESPACIOS_RE.sub(" ", texto or "").strip()[:80]
    return limpio or defecto


class _ExtractorEnlaces(HTMLParser):
    """Junta `<link rel=alternate type=rss|atom>` y `<a href>` de un HTML; sin interpretar scripts ni estilos."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.alternos: list[tuple[str, str]] = []
        self.anclas: list[tuple[str, str]] = []
        self._ancla_href: str | None = None
        self._ancla_texto: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "link":
            rel = a.get("rel", "").lower().split()
            tipo = a.get("type", "").lower().split(";", 1)[0].strip()
            if "alternate" in rel and tipo in _TIPOS_FEED_LINK and a.get("href"):
                self.alternos.append((a["href"], a.get("title", "")))
        elif tag == "a" and a.get("href"):
            self._cerrar_ancla()
            self._ancla_href = a["href"]
            self._ancla_texto = []

    def handle_data(self, data: str) -> None:
        if self._ancla_href is not None:
            self._ancla_texto.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a":
            self._cerrar_ancla()

    def _cerrar_ancla(self) -> None:
        if self._ancla_href is not None:
            self.anclas.append((self._ancla_href, "".join(self._ancla_texto)))
        self._ancla_href = None
        self._ancla_texto = []

    def close(self) -> None:
        super().close()
        self._cerrar_ancla()


def _parece_feed(url: str) -> bool:
    ruta = urlsplit(url).path.lower()
    if ruta.endswith(_SUFIJOS_FEED):
        return True
    segmentos = [s for s in ruta.split("/") if s]
    return bool(segmentos) and segmentos[-1] in _SEGMENTOS_FEED


def extraer_candidatos(html: bytes, *, url_base: str, host: str) -> tuple[CandidatoFeed, ...]:
    """Candidatos de feed de una página HTML: solo https, mismo host, sin repetidos, hasta `MAX_CANDIDATOS`."""
    extractor = _ExtractorEnlaces()
    try:
        extractor.feed(html.decode("utf-8", errors="replace"))
        extractor.close()
    except Exception:  # noqa: BLE001 - HTML roto: se usa lo que se alcanzó a leer
        pass
    propia = urldefrag(url_base)[0]
    vistos: set[str] = {propia}
    salida: list[CandidatoFeed] = []
    pares = [(h, t, True) for h, t in extractor.alternos] + [(h, t, False) for h, t in extractor.anclas]
    for href, texto, es_alterno in pares:
        if len(salida) >= MAX_CANDIDATOS:
            break
        try:
            absoluta = urldefrag(urljoin(url_base, href.strip()))[0]
            partes = urlsplit(absoluta)
            puerto = partes.port
        except ValueError:
            continue
        if partes.scheme != "https" or (partes.hostname or "").lower() != host or puerto not in (None, 443):
            continue
        if partes.username or partes.password or absoluta in vistos:
            continue
        if not es_alterno and not _parece_feed(absoluta):
            continue
        vistos.add(absoluta)
        salida.append(CandidatoFeed(url=absoluta, titulo=_limpiar_titulo(texto, defecto=partes.path)))
    return tuple(salida)


def _es_html(cuerpo: bytes, content_type: str) -> bool:
    inicio = cuerpo[:2048].lower()
    if b"<html" in inicio or b"<!doctype html" in inicio:
        return True
    return "html" in content_type and not inicio.lstrip().startswith(b"<?xml")


def contar_items(raw: bytes) -> tuple[int, str | None]:
    """`(cantidad de ítems, título del canal)` de un RSS 2.0, RSS 1.0 o Atom; `XmlRechazado` si no lo es."""
    arbol = xml_seguro.parsear(raw)
    raiz = arbol.raiz
    tipo = xml_seguro.nombre_local(raiz.tag)
    if tipo not in ("rss", "RDF", "feed"):
        raise XmlRechazado("El documento XML no es RSS ni Atom reconocido.")
    nombre_item = "entry" if tipo == "feed" else "item"
    items = sum(1 for e in raiz.iter() if xml_seguro.nombre_local(e.tag) == nombre_item)
    contenedor = raiz
    if tipo != "feed":
        for hijo in raiz:
            if xml_seguro.nombre_local(hijo.tag) == "channel":
                contenedor = hijo
                break
    titulo = None
    for hijo in contenedor:
        if xml_seguro.nombre_local(hijo.tag) == "title":
            titulo = _limpiar_titulo("".join(hijo.itertext())) or None
            break
    return items, titulo


def sondear_feed(url: str, *, cliente: ClienteHttp) -> ResultadoSondeo:
    """Lee `url` una vez (mismo host, https, robots.txt respetado) y dice si es un feed o qué feeds ofrece."""
    url = (url or "").strip()
    host = urls.host_de_url(url)
    try:
        urls.validar_url_en_hosts(url, [host])
    except ErrorNoticias as exc:
        return _fallo(str(exc))

    permitido, motivo_robots = robots.evaluar(cliente, url, host_permitidos=[host])
    if not permitido:
        return _fallo(motivo_robots)

    try:
        res = cliente.solicitar_bytes(
            url,
            fuente="sondeo",
            host_permitidos=[host],
            tipos_contenido=_TIPOS_ACEPTADOS,
            usar_copia=False,
            intentos=2,
            max_bytes=_MAX_BYTES_SONDEO,
            condicional=False,
            validador_destino=lambda u: urls.validar_url_en_hosts(u, [host]),
        )
    except (ErrorNoticias, ErrorFuente) as exc:
        return _fallo(f"No se pudo leer la dirección: {exc}")
    except Exception as exc:  # noqa: BLE001 - el sondeo nunca debe romper la API por un problema de la fuente
        return _fallo(f"No se pudo leer la dirección ({type(exc).__name__}).")

    cuerpo = res.datos
    url_final = res.url
    if not cuerpo.strip():
        return _fallo("La dirección respondió vacía.", url_final=url_final)

    if not _es_html(cuerpo, res.content_type):
        try:
            items, titulo = contar_items(cuerpo)
        except XmlRechazado as exc:
            return _fallo(f"La dirección no es un feed válido: {exc}", url_final=url_final)
        return ResultadoSondeo(es_feed=True, items=items, titulo=titulo, url_final=url_final)

    candidatos = extraer_candidatos(cuerpo, url_base=url_final, host=host)
    if candidatos:
        motivo = "Esa dirección es una página y no un feed (RSS o Atom). Estas parecen ser los feeds del sitio."
    else:
        motivo = "Esa dirección es una página y no un feed (RSS o Atom), y no se encontraron feeds en ella."
    return ResultadoSondeo(es_feed=False, es_pagina=True, candidatos=candidatos, motivo=motivo, url_final=url_final)


def sondear_fuente(fuente: object, *, cliente: ClienteHttp) -> ResultadoSondeo:
    """Prueba una fuente (botón «Probar ahora»): un feed se sondea; una página oficial se descarga de verdad."""
    tipo = str(getattr(fuente, "tipo", "rss"))
    url = getattr(fuente, "url", None)
    if not url:
        return _fallo("La fuente no tiene una dirección verificada.")
    if tipo != "pagina_oficial":
        return sondear_feed(str(url), cliente=cliente)
    try:
        res = DescargadorNoticias(cliente, max_enriquecer=0).descargar_fuente(fuente)
    except (ErrorNoticias, ErrorFuente) as exc:
        return _fallo(f"No se pudo leer la dirección: {exc}")
    except Exception as exc:  # noqa: BLE001 - nunca romper la API por un problema de la fuente
        return _fallo(f"No se pudo leer la dirección ({type(exc).__name__}).")
    docs = list(res.get("documentos") or ())
    if not docs:
        return _fallo("La página respondió, pero no se encontró texto legible.")
    return ResultadoSondeo(es_feed=True, items=len(docs), url_final=str(url))
