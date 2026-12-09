"""Rutas `/api/v1/informes` (`16` §2.4, D-08, D-16, S-15)."""

from __future__ import annotations

import re
from pathlib import Path

from fastapi import APIRouter, Query, Response

from inversor.api import dependencias as deps
from inversor.api.errores import ErrorAPI
from inversor.api.esquemas.comunes import a_momento
from inversor.api.esquemas.informes import (
    InformeAPI,
    InformeResumenAPI,
    ListaInformesAPI,
    a_fecha_segura,
    analisis_a_resumen,
    corrida_a_informe_api,
)
from inversor.dominio.informe import textos as informe_textos
from inversor.nucleo.errores import CorridaYaAprobada

router = APIRouter(prefix="/api/v1/informes", tags=["informes"])


def _cargar_informe(repo, corrida: dict) -> InformeAPI:
    cid = int(corrida["corrida"])
    analisis_reg = repo.leer_analisis(cid)
    variante, _ = repo.variante_vigente(cid)
    return corrida_a_informe_api(
        corrida,
        variante_elegida=variante,  # type: ignore[arg-type]
        analisis_resumen=analisis_a_resumen(analisis_reg),
    )


@router.get("", response_model=ListaInformesAPI)
def listar_informes(
    antes_de: int | None = Query(default=None, ge=1),
    limite: int = Query(default=50, ge=1, le=200),
) -> ListaInformesAPI:
    repo = deps.abrir_repositorio()
    try:
        filas = repo.listar_corridas(antes_de=antes_de, limite=limite)
        items: list[InformeResumenAPI] = []
        for f in filas:
            cid = int(f["id"])
            variante, _ = repo.variante_vigente(cid)
            an = repo.leer_analisis(cid)
            items.append(
                InformeResumenAPI(
                    id=cid,
                    fecha=a_fecha_segura(f["fecha"]),
                    estado=f["estado"],
                    aprobada=a_momento(f.get("aprobada")),
                    variante_elegida=variante,  # type: ignore[arg-type]
                    analisis=analisis_a_resumen(an),
                )
            )
        siguiente = items[-1].id if len(items) == limite else None
        return ListaInformesAPI(items=items, siguiente_antes_de=siguiente)
    finally:
        repo.cerrar()


@router.get("/ultimo", response_model=InformeAPI)
def ultimo_informe() -> InformeAPI:
    repo = deps.abrir_repositorio()
    try:
        corrida = repo.ultima_corrida()
        if not corrida:
            raise ErrorAPI("no_encontrado", 404, "Sin informes", "Todavía no se generó ningún informe.")
        return _cargar_informe(repo, corrida)
    finally:
        repo.cerrar()


@router.get("/{corrida_id}", response_model=InformeAPI)
def obtener_informe(corrida_id: int) -> InformeAPI:
    repo = deps.abrir_repositorio()
    try:
        corrida = repo.leer_corrida(corrida_id)
        if not corrida:
            raise ErrorAPI("no_encontrado", 404, "Informe inexistente", f"No existe el informe #{corrida_id}.")
        return _cargar_informe(repo, corrida)
    finally:
        repo.cerrar()


@router.post("/{corrida_id}/aprobacion")
def aprobar_informe(corrida_id: int) -> dict[str, object]:
    repo = deps.abrir_repositorio()
    try:
        try:
            ok = repo.aprobar(corrida_id)
        except CorridaYaAprobada as exc:
            raise ErrorAPI("ya_aprobada", 409, "Informe ya aprobado", str(exc)) from exc
        if not ok:
            raise ErrorAPI("no_encontrado", 404, "Informe inexistente", f"No existe el informe #{corrida_id}.")
        repo.registrar_auditoria("aprobar_corrida", f"corrida:{corrida_id}", {})
        return {"aprobada": True, "corrida": corrida_id}
    finally:
        repo.cerrar()


def _resolver_texto_archivo(corrida: dict, extension: str) -> tuple[str, str]:
    fecha = str(corrida["fecha"])
    nombre_base = f"informe_{fecha}"
    nombre_arch = corrida.get("archivos")
    if isinstance(nombre_arch, str) and re.fullmatch(r"[A-Za-z0-9_.\-]+", nombre_arch):
        carpeta = deps.carpeta_informes().resolve()
        candidato = (carpeta / f"{nombre_arch}.{extension}").resolve()
        if candidato.is_relative_to(carpeta) and candidato.is_file():
            return candidato.read_text(encoding="utf-8"), candidato.name
    md = informe_textos.markdown(corrida)
    if extension == "md":
        return md, f"{nombre_base}.md"
    html = informe_textos.a_html(md, f"Informe {fecha}")
    return html, f"{nombre_base}.html"


@router.get("/{corrida_id}/archivo.html")
def descargar_html(corrida_id: int) -> Response:
    repo = deps.abrir_repositorio()
    try:
        corrida = repo.leer_corrida(corrida_id)
        if not corrida:
            raise ErrorAPI("no_encontrado", 404, "Informe inexistente", f"No existe el informe #{corrida_id}.")
        contenido, nombre = _resolver_texto_archivo(corrida, "html")
    finally:
        repo.cerrar()
    return Response(
        content=contenido,
        media_type="text/html; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{Path(nombre).name}"',
            "Content-Security-Policy": "sandbox; default-src 'none'; style-src 'unsafe-inline'; img-src data:",
        },
    )


@router.get("/{corrida_id}/archivo.md")
def descargar_md(corrida_id: int) -> Response:
    repo = deps.abrir_repositorio()
    try:
        corrida = repo.leer_corrida(corrida_id)
        if not corrida:
            raise ErrorAPI("no_encontrado", 404, "Informe inexistente", f"No existe el informe #{corrida_id}.")
        contenido, nombre = _resolver_texto_archivo(corrida, "md")
    finally:
        repo.cerrar()
    return Response(
        content=contenido,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{Path(nombre).name}"'},
    )
