"""Analizador XML endurecido sobre la biblioteca estándar sin dependencias nuevas (DO-06, S-34, T38)."""

from __future__ import annotations

import io
import pyexpat
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass

from inversor.nucleo.errores import ExpatVieja, XmlRechazado

MAX_BYTES = 2 * 1024 * 1024
MAX_ELEMENTOS = 20_000
MAX_PROFUNDIDAD = 128
VERSION_EXPAT_MINIMA: tuple[int, int, int] = (2, 6, 0)

_CODIFICACIONES_PERMITIDAS: dict[str, str] = {
    "utf-8": "utf-8",
    "utf8": "utf-8",
    "utf-8-sig": "utf-8-sig",
    "utf-16": "utf-16",
    "utf-16le": "utf-16-le",
    "utf-16-le": "utf-16-le",
    "utf-16be": "utf-16-be",
    "utf-16-be": "utf-16-be",
    "utf-32": "utf-32",
    "utf-32le": "utf-32-le",
    "utf-32-le": "utf-32-le",
    "utf-32be": "utf-32-be",
    "utf-32-be": "utf-32-be",
    "ascii": "ascii",
    "us-ascii": "ascii",
    "iso-8859-1": "iso-8859-1",
    "iso8859-1": "iso-8859-1",
    "latin-1": "latin-1",
    "latin1": "latin-1",
    "windows-1252": "cp1252",
    "cp1252": "cp1252",
}

# Construcciones que pueden contener texto con aspecto de DOCTYPE/ENTITY sin serlo (datos, no marcado).
_CONSTRUCCION_RE = re.compile(r"<!--|<!\[CDATA\[|<\?|<!doctype|<!entity", re.IGNORECASE)
_CIERRE_CONSTRUCCION = {"<!--": "-->", "<![CDATA[": "]]>", "<?": "?>"}

_PROLOGO_RE = re.compile(r"^\s*<\?xml\b([^?]*)\?>", re.IGNORECASE)
_ENCODING_ATTR_RE = re.compile(r"""encoding\s*=\s*["']([^"']+)["']""", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class ArbolXml:
    """Resultado acotado del análisis XML endurecido."""

    raiz: ET.Element
    elementos: int
    truncado: bool
    abiertos: set[int]


def _version_expat() -> tuple[int, ...]:
    ver = getattr(pyexpat, "version_info", None)
    if isinstance(ver, tuple) and len(ver) >= 3:
        return tuple(int(x) for x in ver[:3])
    return (0, 0, 0)


def nombre_local(tag: str) -> str:
    """Devuelve el nombre local de una etiqueta XML quitando el `{namespace}`."""
    if tag.startswith("{"):
        return tag.split("}", 1)[1]
    return tag


def _detectar_codificacion(raw: bytes) -> str:
    # 1. BOM explícitos primero (UTF-32 antes que UTF-16 porque FFFE0000 empieza con FFFE)
    if raw.startswith((b"\xff\xfe\x00\x00", b"\x00\x00\xfe\xff")):
        return "utf-32"
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return "utf-16"
    if raw.startswith(b"\xef\xbb\xbf"):
        cod_bom = "utf-8-sig"
    elif raw.startswith(b"\x00\x00\x00<"):
        return "utf-32-be"
    elif raw.startswith(b"<\x00\x00\x00"):
        return "utf-32-le"
    elif raw.startswith(b"\x00<"):
        return "utf-16-be"
    elif raw.startswith(b"<\x00"):
        return "utf-16-le"
    else:
        cod_bom = "utf-8"

    cabecera = raw[:512].decode("ascii", errors="ignore")
    m_prol = _PROLOGO_RE.match(cabecera)
    if m_prol:
        m_enc = _ENCODING_ATTR_RE.search(m_prol.group(1))
        if m_enc:
            decl = m_enc.group(1).strip().lower()
            if decl not in _CODIFICACIONES_PERMITIDAS:
                raise XmlRechazado("La codificación XML no está permitida.")
            return _CODIFICACIONES_PERMITIDAS[decl]
    return cod_bom


def _contiene_doctype_o_entity(texto: str) -> bool:
    """`True` si hay un DOCTYPE o ENTITY **como marcado**.

    Un `<!DOCTYPE html>` dentro de un CDATA (típico de `content:encoded` con HTML incrustado), de un comentario o de una
    instrucción de procesamiento es texto inofensivo y no se rechaza; fuera de eso sigue prohibido (DO-06, S-34). El
    recorrido es secuencial: lo que abre primero (comentario, CDATA, instrucción) manda hasta su cierre, igual que en
    expat. Una construcción sin cierre se deja al analizador, que la rechaza por mal formada.
    """
    pos = 0
    while True:
        m = _CONSTRUCCION_RE.search(texto, pos)
        if m is None:
            return False
        token = m.group(0)
        cierre = _CIERRE_CONSTRUCCION.get(token)
        if cierre is None:
            return True
        fin = texto.find(cierre, m.end())
        if fin < 0:
            return False
        pos = fin + len(cierre)


def parsear(raw: bytes) -> ArbolXml:
    """Analiza bytes XML con defensas obligatorias de S-34 y DO-06."""
    if _version_expat() < VERSION_EXPAT_MINIMA:
        raise ExpatVieja("La versión de expat instalada es anterior a 2.6.0.")
    if not isinstance(raw, (bytes, bytearray)) or len(raw) == 0:
        raise XmlRechazado("El documento XML está vacío.")
    if len(raw) > MAX_BYTES:
        raise XmlRechazado("El documento XML supera el tamaño máximo permitido (2 MB).")

    datos = bytes(raw)
    codificacion = _detectar_codificacion(datos)
    try:
        texto = datos.decode(codificacion, errors="strict")
    except (UnicodeDecodeError, LookupError) as exc:
        raise XmlRechazado("No se pudo decodificar el XML con la codificación declarada.") from exc

    texto = texto.lstrip("\ufeff")
    if _contiene_doctype_o_entity(texto):
        raise XmlRechazado("El documento XML contiene DOCTYPE o ENTITY no permitidos.")

    # Reescribir prólogo sin encoding previo al pasarlo como UTF-8 limpio a iterparse
    texto_limpio = _PROLOGO_RE.sub("", texto, count=1).lstrip()
    if not texto_limpio:
        raise XmlRechazado("El documento XML no tiene contenido.")

    pila: list[ET.Element] = []
    cerrados: set[int] = set()
    raiz: ET.Element | None = None
    elementos = 0
    truncado = False
    abiertos: set[int] = set()

    try:
        flujo = io.BytesIO(texto_limpio.encode("utf-8"))
        for evento, elem in ET.iterparse(flujo, events=("start", "end")):
            if evento == "start":
                if raiz is None:
                    raiz = elem
                pila.append(elem)
                if len(pila) > MAX_PROFUNDIDAD:
                    raise XmlRechazado("El documento XML supera la profundidad máxima permitida.")
                elementos += 1
                if elementos > MAX_ELEMENTOS:
                    truncado = True
                    abiertos = {id(e) for e in raiz.iter() if id(e) not in cerrados}
                    break
            elif evento == "end":
                cerrados.add(id(elem))
                if pila:
                    pila.pop()
    except XmlRechazado:
        raise
    except ET.ParseError as exc:
        raise XmlRechazado("El documento XML está mal formado o contiene entidades inválidas.") from exc
    except Exception as exc:
        raise XmlRechazado("Error al analizar el documento XML.") from exc

    if raiz is None:
        raise XmlRechazado("El documento XML no contiene elemento raíz.")

    return ArbolXml(raiz=raiz, elementos=elementos, truncado=truncado, abiertos=abiertos)
