"""Extractores puros de texto para comunicados oficiales HTML (`15/01` §5.3)."""

from __future__ import annotations

from collections.abc import Callable
from html.parser import HTMLParser

from inversor.dominio.observatorio.texto import LIMITE_TEXTO, recortar_oracion, sanear_texto

_OMITIR_BLOQUE = frozenset({"script", "style", "noscript", "iframe", "svg", "form", "nav", "footer", "header"})
_BLOQUES_SALTO = frozenset({"p", "br", "li", "div", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "tr"})


class _ExtractorHtmlComun(HTMLParser):
    """Captura por separado `<article>`, `<main>` y todos los `<p>` limpios."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self._omitir = 0
        self._en_article = False
        self._article_completo = False
        self._prof_article = 0
        self._en_main = False
        self._main_completo = False
        self._prof_main = 0
        self._en_p = False
        self._article: list[str] = []
        self._main: list[str] = []
        self._parrafos: list[str] = []
        self._parrafo_actual: list[str] = []

    def _emitir_salto(self, buf: list[str]) -> None:
        if buf and not buf[-1].endswith("\n"):
            buf.append("\n")

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t in _OMITIR_BLOQUE:
            self._omitir += 1
            return
        if self._omitir > 0:
            return
        if t == "article" and not self._article_completo:
            self._en_article = True
            self._prof_article = 1
            return
        if self._en_article and t == "article":
            self._prof_article += 1
        if t == "main" and not self._main_completo:
            self._en_main = True
            self._prof_main = 1
            return
        if self._en_main and t == "main":
            self._prof_main += 1
        if t == "p":
            self._en_p = True
            self._parrafo_actual = []
        if t in _BLOQUES_SALTO:
            if self._en_article:
                self._emitir_salto(self._article)
            if self._en_main:
                self._emitir_salto(self._main)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in _OMITIR_BLOQUE:
            self._omitir = max(0, self._omitir - 1)
            return
        if self._omitir > 0:
            return
        if self._en_article:
            if t in _BLOQUES_SALTO:
                self._emitir_salto(self._article)
            if t == "article":
                self._prof_article -= 1
                if self._prof_article <= 0:
                    self._en_article = False
                    self._article_completo = True
        if self._en_main:
            if t in _BLOQUES_SALTO:
                self._emitir_salto(self._main)
            if t == "main":
                self._prof_main -= 1
                if self._prof_main <= 0:
                    self._en_main = False
                    self._main_completo = True
        if t == "p" and self._en_p:
            self._en_p = False
            txt = "".join(self._parrafo_actual).strip()
            if txt:
                self._parrafos.append(txt)
            self._parrafo_actual = []

    def handle_data(self, data: str) -> None:
        if self._omitir > 0:
            return
        if self._en_article:
            self._article.append(data)
        if self._en_main:
            self._main.append(data)
        if self._en_p:
            self._parrafo_actual.append(data)

    def handle_entityref(self, name: str) -> None:
        self.handle_data(f"&{name};")

    def handle_charref(self, name: str) -> None:
        self.handle_data(f"&#{name};")

    def mejor_texto(self) -> str:
        art = "".join(self._article).strip()
        if art:
            return art
        mn = "".join(self._main).strip()
        if mn:
            return mn
        return "\n".join(self._parrafos).strip()


EXTRACTORES_PAGINA_OFICIAL: dict[str, Callable[[bytes], str]] = {}


def extraer_texto_comunicado(html_raw: bytes, *, fuente_id: str | None = None) -> tuple[str, bool]:
    """Extrae texto limpio de un comunicado oficial (`<article>` > `<main>` > `<p>`) y recorta a 40k."""
    if fuente_id and fuente_id in EXTRACTORES_PAGINA_OFICIAL:
        bruto = EXTRACTORES_PAGINA_OFICIAL[fuente_id](html_raw)
        limpio = sanear_texto(bruto)
        if limpio:
            return recortar_oracion(limpio, LIMITE_TEXTO)

    texto_html = html_raw.decode("utf-8", errors="replace")
    parser = _ExtractorHtmlComun()
    parser.feed(texto_html)
    parser.close()
    limpio = sanear_texto(parser.mejor_texto())
    return recortar_oracion(limpio, LIMITE_TEXTO)
