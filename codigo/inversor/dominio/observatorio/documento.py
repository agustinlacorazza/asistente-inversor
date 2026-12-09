"""Modelos puros e inmutables para documentos del Observatorio económico (`15/01` §5, `15/06` §3)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from inversor.dominio.observatorio.texto import huella_texto

OrigenDocumento = Literal["feed", "pagina_oficial", "busqueda_ia"]
AmbitoDocumento = Literal["nacional", "internacional"]
IdiomaDocumento = Literal["es", "en", "pt"]


@dataclass(frozen=True, slots=True)
class DocumentoNormalizado:
    """Documento de noticia o comunicado ya saneado y listo para clasificar/guardar."""

    fuente: str
    origen: OrigenDocumento
    url: str
    url_segura: bool
    huella_url: str
    titulo: str
    resumen: str | None
    texto: str | None
    idioma: IdiomaDocumento
    ambito: AmbitoDocumento
    oficial: bool
    publicado: datetime | None
    marcas: tuple[str, ...]
    huella_contenido: str


def construir_huella_contenido(titulo: str, resumen: str | None, texto: str | None) -> str:
    """Calcula la huella de contenido sobre título, resumen y texto normalizados (`15/01` §5.1)."""
    return huella_texto(titulo, resumen or "", texto or "")
