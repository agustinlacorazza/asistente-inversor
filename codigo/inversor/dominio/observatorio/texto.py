"""Saneamiento y normalización de texto de terceros para el Observatorio (S-35, `15/01` §5.3, `15/06` §0).

Todo lo que viene de afuera (títulos, resúmenes, comunicados) pasa por `sanear_texto` antes de guardarse y por
`neutralizar_delimitadores` antes de llegar a una IA. Son funciones puras: mismas entradas, misma salida.
"""

from __future__ import annotations

import hashlib
import html
import re
import unicodedata
from html.parser import HTMLParser

LIMITE_TITULO = 300
LIMITE_RESUMEN = 2000
LIMITE_TEXTO = 40000

_OMITIR = frozenset({"script", "style", "noscript", "iframe", "svg", "form"})
_BLOQUE = frozenset(
    {
        "p", "br", "div", "li", "ul", "ol", "tr", "td", "th", "table", "thead", "tbody", "h1", "h2", "h3", "h4",
        "h5", "h6", "blockquote", "article", "section", "header", "footer", "main", "pre", "hr", "dl", "dt", "dd",
    }
)  # fmt: skip
_MAX_VUELTAS = 10
_INICIO_ETIQUETA = re.compile(r"<(?=[A-Za-z/!?])")
_ESPACIOS = re.compile(r"[^\S\n]+")
_SALTOS = re.compile(r"\n{3,}")
_DOCUMENTO = re.compile(r"<(?=\s*/?\s*(?:documento|sistema))", re.IGNORECASE)
_LLAVE_ABRE = re.compile(r"\{(?=\{)")
_LLAVE_CIERRA = re.compile(r"\}(?=\})")
_NO_PALABRA = re.compile(r"[\W_]+")
_FIN_ORACION = re.compile(r"[.!?](?=\s|$)")


class _ExtractorTexto(HTMLParser):
    """Quita etiquetas y descarta el contenido de `script`, `style`, `noscript`, `iframe`, `svg` y `form`."""

    def __init__(self) -> None:
        # Sin conversión automática: las entidades que sobreviven a `html.unescape` (doble codificación) se
        # devuelven tal cual y se resuelven en la vuelta siguiente, donde ya se pueden quitar como etiquetas.
        super().__init__(convert_charrefs=False)
        self._partes: list[str] = []
        self._profundidad_omitida = 0

    def _salto(self) -> None:
        if self._profundidad_omitida == 0 and self._partes and not self._partes[-1].endswith("\n"):
            self._partes.append("\n")

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _OMITIR:
            self._profundidad_omitida += 1
        elif tag in _BLOQUE:
            self._salto()

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _BLOQUE and tag not in _OMITIR:
            self._salto()

    def handle_endtag(self, tag: str) -> None:
        if tag in _OMITIR:
            self._profundidad_omitida = max(0, self._profundidad_omitida - 1)
        elif tag in _BLOQUE:
            self._salto()

    def handle_data(self, data: str) -> None:
        if self._profundidad_omitida == 0:
            self._partes.append(data)

    def handle_entityref(self, name: str) -> None:
        self.handle_data(f"&{name};")

    def handle_charref(self, name: str) -> None:
        self.handle_data(f"&#{name};")

    def texto(self) -> str:
        return "".join(self._partes)


def _quitar_etiquetas(texto: str) -> str:
    extractor = _ExtractorTexto()
    extractor.feed(texto)
    extractor.close()
    return extractor.texto()


def _limpiar_caracteres(texto: str) -> str:
    """Quita controles (salvo salto de línea), invisibles y marcas de dirección; unifica los espacios raros."""
    texto = texto.replace("\r\n", "\n").replace("\r", "\n")
    salida: list[str] = []
    for ch in texto:
        if ch == "\n":
            salida.append(ch)
        elif ch in "\t\x0b\x0c":
            salida.append(" ")
        else:
            categoria = unicodedata.category(ch)
            if categoria in ("Cc", "Cf"):
                continue
            salida.append(" " if categoria in ("Zl", "Zp") else ch)
    return "".join(salida)


def _compactar(texto: str) -> str:
    lineas = [_ESPACIOS.sub(" ", linea).strip() for linea in texto.split("\n")]
    return _SALTOS.sub("\n\n", "\n".join(lineas)).strip()


def _una_vuelta(texto: str) -> str:
    texto = unicodedata.normalize("NFC", _limpiar_caracteres(texto))
    texto = _quitar_etiquetas(html.unescape(texto))
    texto = _INICIO_ETIQUETA.sub("\u2039", texto)
    return _compactar(unicodedata.normalize("NFC", _limpiar_caracteres(texto)))


def sanear_texto(texto: str) -> str:
    """Devuelve texto plano: sin etiquetas, sin controles, sin invisibles ni marcas de dirección, en NFC.

    Se repite hasta que no cambia (así ni una doble codificación ni un invisible metido dentro de una etiqueta
    pueden armar una etiqueta nueva) y, por lo mismo, es idempotente. Un ``<`` suelto que podría abrir una
    etiqueta se reemplaza por ``‹``.
    """
    actual = texto
    for _ in range(_MAX_VUELTAS):
        siguiente = _una_vuelta(actual)
        if siguiente == actual:
            return siguiente
        actual = siguiente
    return _compactar("".join(ch for ch in actual if ch not in "<>&"))


def normalizar(texto: str) -> str:
    """Minúsculas, sin acentos y con los signos convertidos en espacios (para clasificar y para huellas)."""
    base = unicodedata.normalize("NFD", texto.casefold())
    sin_marcas = "".join(ch for ch in base if unicodedata.category(ch) != "Mn")
    return " ".join(_NO_PALABRA.sub(" ", sin_marcas).split())


def neutralizar_delimitadores(texto: str) -> str:
    """Desarma ``<documento``, ``{{`` y ``}}`` para que un texto de afuera no imite la estructura del pedido a la IA."""
    texto = _DOCUMENTO.sub("\u2039", texto)
    texto = _LLAVE_ABRE.sub("{ ", texto)
    return _LLAVE_CIERRA.sub("} ", texto)


def recortar_oracion(texto: str, limite: int) -> tuple[str, bool]:
    """Corta en el final de oración más cercano por debajo de `limite`; devuelve (texto, recortado)."""
    if len(texto) <= limite:
        return texto, False
    cabeza = texto[:limite]
    fines = [m.end() for m in _FIN_ORACION.finditer(cabeza)]
    if fines and fines[-1] >= limite // 2:
        return cabeza[: fines[-1]].rstrip(), True
    ultimo_espacio = cabeza.rfind(" ")
    if ultimo_espacio >= limite // 2:
        cabeza = cabeza[:ultimo_espacio]
    return cabeza.rstrip(), True


def huella_texto(*partes: str) -> str:
    """SHA-256 de las partes normalizadas (título, resumen, texto…), en ese orden."""
    base = "\x1f".join(normalizar(p) for p in partes)
    return hashlib.sha256(base.encode("utf-8")).hexdigest()
