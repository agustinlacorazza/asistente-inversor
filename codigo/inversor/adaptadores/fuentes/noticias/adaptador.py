"""Descargador de feeds RSS/Atom y páginas oficiales del Observatorio (`15/01` §3-§7)."""

from __future__ import annotations

import time
from collections.abc import Mapping
from dataclasses import replace
from datetime import datetime, timezone
from typing import Any

from inversor.adaptadores.fuentes.http import ClienteHttp
from inversor.adaptadores.fuentes.noticias import extractores, feeds, robots, urls
from inversor.dominio.observatorio.documento import DocumentoNormalizado, construir_huella_contenido
from inversor.dominio.observatorio.texto import LIMITE_RESUMEN, recortar_oracion
from inversor.nucleo.errores import ErrorNoticias, RobotsProhibe
from inversor.nucleo.fechas import ZONA, ahora_utc

_TIPOS_FEED = (
    "application/rss+xml",
    "application/atom+xml",
    "application/xml",
    "text/xml",
    "application/rdf+xml",
    "text/plain",
)
_TIPOS_HTML = ("text/html", "application/xhtml+xml")
_MAX_BYTES_NOTICIA = 2 * 1024 * 1024


def _campo(obj: Any, nombre: str, defecto: Any = None) -> Any:
    if isinstance(obj, Mapping):
        return obj.get(nombre, defecto)
    return getattr(obj, nombre, defecto)


def _validar_destino(url: str, hosts: list[str]) -> None:
    urls.validar_url_en_hosts(url, hosts)


def _ahora_utc_ref(ahora_dt: datetime | None, cliente: ClienteHttp) -> datetime:
    if ahora_dt is None:
        return ahora_utc(getattr(cliente, "_reloj", None))
    if ahora_dt.tzinfo is None:
        return ahora_dt.replace(tzinfo=timezone.utc)
    return ahora_dt.astimezone(timezone.utc)


class DescargadorNoticias:
    """Descarga y normaliza feeds y comunicados oficiales con seguridad de red, XML y robots.txt."""

    def __init__(self, cliente: ClienteHttp) -> None:
        self._cliente = cliente

    def _enriquecer_texto_oficial(
        self,
        doc: DocumentoNormalizado,
        *,
        fuente_id: str,
        host_permitidos: list[str],
        ahora_ref: datetime,
    ) -> tuple[DocumentoNormalizado, str | None]:
        if not doc.oficial or doc.texto or not doc.url_segura or urls.es_enlace_pdf(doc.url):
            return doc, None
        host_doc = urls.host_de_url(doc.url)
        if host_doc not in {h.lower() for h in host_permitidos}:
            return doc, None
        if not robots.puede_descargar(
            self._cliente,
            doc.url,
            host_permitidos=host_permitidos,
            ahora=ahora_ref,
        ):
            return doc, f"{fuente_id}: robots.txt bloqueó texto completo en {doc.url}."
        try:
            res_html = self._cliente.solicitar_bytes(
                doc.url,
                fuente=f"noticias:{fuente_id}:nota",
                host_permitidos=host_permitidos,
                tipos_contenido=_TIPOS_HTML,
                usar_copia=True,
                intentos=2,
                max_bytes=_MAX_BYTES_NOTICIA,
                validador_destino=lambda u: _validar_destino(u, host_permitidos),
            )
            texto_extraido, recortado = extractores.extraer_texto_comunicado(res_html.datos, fuente_id=fuente_id)
            if not texto_extraido:
                return doc, None
            marcas = list(doc.marcas)
            if recortado and "recortado" not in marcas:
                marcas.append("recortado")
            nuevo = replace(
                doc,
                texto=texto_extraido,
                marcas=tuple(marcas),
                huella_contenido=construir_huella_contenido(doc.titulo, doc.resumen, texto_extraido),
            )
            return nuevo, None
        except Exception as exc:
            return doc, f"{fuente_id}: no se pudo extraer texto completo de {doc.url} ({exc})."

    def descargar_fuente(self, fuente: Any, *, ahora_dt: datetime | None = None) -> dict[str, Any]:
        """Descarga una fuente habilitada y devuelve sus documentos normalizados y metadatos de salud."""
        fuente_id = str(_campo(fuente, "id"))
        nombre = str(_campo(fuente, "nombre", fuente_id))
        tipo = str(_campo(fuente, "tipo", "rss"))
        url_raw = _campo(fuente, "url")
        if not url_raw:
            raise ErrorNoticias(f"{fuente_id}: fuente sin URL verificada.")
        url = str(url_raw).strip()
        host_permitidos = [str(h).lower() for h in (_campo(fuente, "host_permitidos") or ())]
        oficial = bool(_campo(fuente, "oficial"))
        texto_completo = bool(_campo(fuente, "texto_completo"))
        idioma = _campo(fuente, "idioma", "es")
        ambito = _campo(fuente, "ambito", "nacional")
        max_items = int(_campo(fuente, "max_items", 200))

        t0 = time.monotonic()
        ahora_ref = _ahora_utc_ref(ahora_dt, self._cliente)

        urls.validar_url_en_hosts(url, host_permitidos)
        if not robots.puede_descargar(self._cliente, url, host_permitidos=host_permitidos, ahora=ahora_ref):
            raise RobotsProhibe(f"{fuente_id}: robots.txt no autoriza descargar {url}.")

        avisos: list[str] = []
        if tipo == "rss":
            res = self._cliente.solicitar_bytes(
                url,
                fuente=f"noticias:{fuente_id}",
                host_permitidos=host_permitidos,
                tipos_contenido=_TIPOS_FEED,
                usar_copia=True,
                intentos=3,
                max_bytes=_MAX_BYTES_NOTICIA,
                validador_destino=lambda u: _validar_destino(u, host_permitidos),
            )
            docs, avisos_feed = feeds.parsear_feed(
                res.datos,
                fuente_id=fuente_id,
                oficial=oficial,
                idioma=idioma,
                ambito=ambito,
                ahora=ahora_ref,
                max_items=max_items,
            )
            avisos.extend(avisos_feed)
            if oficial and texto_completo:
                enriquecidos: list[DocumentoNormalizado] = []
                for doc in docs:
                    doc_enr, aviso_nota = self._enriquecer_texto_oficial(
                        doc,
                        fuente_id=fuente_id,
                        host_permitidos=host_permitidos,
                        ahora_ref=ahora_ref,
                    )
                    enriquecidos.append(doc_enr)
                    if aviso_nota:
                        avisos.append(aviso_nota)
                docs = enriquecidos
            duracion_ms = int((time.monotonic() - t0) * 1000)
            return {
                "ok": True,
                "documentos": docs,
                "avisos": avisos,
                "duracion_ms": duracion_ms,
                "desde_copia": bool(res.desde_copia),
            }

        if tipo == "pagina_oficial":
            enlace = urls.clasificar_enlace(url, oficial=True)
            if enlace is None:
                raise ErrorNoticias(f"{fuente_id}: URL de página oficial inválida ({url}).")
            url_canon, url_segura, marcas = enlace
            res_html = self._cliente.solicitar_bytes(
                url,
                fuente=f"noticias:{fuente_id}",
                host_permitidos=host_permitidos,
                tipos_contenido=_TIPOS_HTML,
                usar_copia=True,
                intentos=3,
                max_bytes=_MAX_BYTES_NOTICIA,
                validador_destino=lambda u: _validar_destino(u, host_permitidos),
            )
            texto_extraido, recortado = extractores.extraer_texto_comunicado(res_html.datos, fuente_id=fuente_id)
            if recortado and "recortado" not in marcas:
                marcas.append("recortado")
            docs = []
            if texto_extraido:
                resumen_corto, _ = recortar_oracion(texto_extraido, LIMITE_RESUMEN)
                doc = DocumentoNormalizado(
                    fuente=fuente_id,
                    origen="pagina_oficial",
                    url=url_canon,
                    url_segura=url_segura,
                    huella_url=urls.huella_url(url_canon),
                    titulo=nombre,
                    resumen=resumen_corto or None,
                    texto=texto_extraido,
                    idioma=idioma,
                    ambito=ambito,
                    oficial=oficial,
                    publicado=ahora_ref.astimezone(ZONA),
                    marcas=tuple(dict.fromkeys(marcas)),
                    huella_contenido=construir_huella_contenido(nombre, resumen_corto or None, texto_extraido),
                )
                docs.append(doc)
            else:
                avisos.append(f"{fuente_id}: la página oficial no devolvió texto legible.")
            duracion_ms = int((time.monotonic() - t0) * 1000)
            return {
                "ok": True,
                "documentos": docs,
                "avisos": avisos,
                "duracion_ms": duracion_ms,
                "desde_copia": bool(res_html.desde_copia),
            }

        raise ErrorNoticias(f"{fuente_id}: tipo de fuente desconocido ({tipo!r}).")
