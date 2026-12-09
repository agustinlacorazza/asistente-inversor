"""Servido seguro de archivos estáticos (`software/web/`) e informes (`03` §9.4, `09` T6)."""

from __future__ import annotations

import mimetypes
import re

from fastapi import APIRouter, Response

from inversor.api import dependencias as deps
from inversor.api.errores import ErrorAPI

router = APIRouter(include_in_schema=False)

TIPOS = {
    ".html": "text/html",
    ".css": "text/css",
    ".js": "text/javascript",
    ".svg": "image/svg+xml",
    ".json": "application/json",
    ".md": "text/markdown",
    ".png": "image/png",
    ".ico": "image/x-icon",
    ".webmanifest": "application/manifest+json",
}
_PATRON_CON_HUELLA = re.compile(r"^assets/.*-[A-Za-z0-9_-]{6,}\.[a-z0-9]+$")


def _servir_archivo(carpeta, nombre: str, *, cache_largo: bool = False) -> Response:
    base = carpeta.resolve()
    destino = (base / nombre).resolve()
    if not destino.is_relative_to(base) or not destino.is_file():
        raise ErrorAPI("no_encontrado", 404, "No existe", "Archivo no encontrado.")
    tipo = TIPOS.get(destino.suffix) or mimetypes.guess_type(destino.name)[0] or "application/octet-stream"
    cabeceras: dict[str, str] = {}
    if destino.name == "index.html":
        cabeceras["Cache-Control"] = "no-cache"
    elif cache_largo and _PATRON_CON_HUELLA.match(nombre):
        cabeceras["Cache-Control"] = "public, max-age=31536000, immutable"
    else:
        cabeceras["Cache-Control"] = "no-cache"
    return Response(
        content=destino.read_bytes(),
        media_type=f"{tipo}; charset=utf-8"
        if tipo.startswith("text/") or "json" in tipo or "javascript" in tipo or "xml" in tipo
        else tipo,
        headers=cabeceras,
    )


@router.get("/informes/{archivo:path}")
def archivo_informe_legado(archivo: str) -> Response:
    return _servir_archivo(deps.carpeta_informes(), archivo)


@router.get("/")
def raiz_web() -> Response:
    return _servir_archivo(deps.carpeta_web(), "index.html")


@router.get("/{ruta:path}")
def archivo_web_o_spa(ruta: str) -> Response:
    if ruta.startswith("api/") or ruta == "api":
        raise ErrorAPI("no_encontrado", 404, "Ruta no encontrada", "El recurso pedido no existe.")
    if ".." in ruta.split("/"):
        raise ErrorAPI("no_encontrado", 404, "No existe", "Archivo no encontrado.")
    web = deps.carpeta_web().resolve()
    destino = (web / (ruta or "index.html")).resolve()
    if not destino.is_relative_to(web):
        raise ErrorAPI("no_encontrado", 404, "No existe", "Archivo no encontrado.")
    if destino.is_file():
        return _servir_archivo(web, ruta, cache_largo=True)
    # Solo hacer SPA fallback si no tiene extensión de archivo desconocida ni intentos de traversal
    if "." not in ruta.rsplit("/", 1)[-1]:
        return _servir_archivo(web, "index.html")
    raise ErrorAPI("no_encontrado", 404, "No existe", "Archivo no encontrado.")
