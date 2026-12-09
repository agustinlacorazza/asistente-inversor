"""Pruebas de archivos estáticos, traversal y descarga sandbox de informes HTML (`09` T6, `16` S-15)."""

from __future__ import annotations

from pathlib import Path
from unittest import mock

from inversor.adaptadores.base import RepositorioSQLite
from inversor.api import dependencias as deps
from inversor.api import servidor
from inversor.nucleo import rutas

from tests import base_de_prueba
from tests.seguridad._helpers_api import canjear_sesion, pedir_http


def test_estaticos_rechaza_traversal_y_archivo_html_lleva_csp_sandbox(tmp_path: Path):
    datos = tmp_path / "datos"
    informes = tmp_path / "informes"
    base = base_de_prueba.crear(datos / "inversor.db")
    base.close()
    with mock.patch.object(rutas, "DATOS", datos), mock.patch.object(rutas, "INFORMES", informes):
        repo = RepositorioSQLite.abrir(datos / "inversor.db")
        try:
            corrida = deps.correr_mensual(repo, actualizar_datos=False, log=lambda _: None, guardar=True)
            cid = corrida["corrida"]
        finally:
            repo.cerrar()

        srv = servidor.servir(puerto=0, abrir_navegador=False)
        try:
            puerto = srv.server_address[1]
            cookie = canjear_sesion(puerto, srv.secreto_arranque)

            for malo in (
                "/..%2f..%2fcodigo%2fconfig%2fperfil.json",
                "/../../pyproject.toml",
                "/informes/../../perfil.json",
            ):
                st, _, _ = pedir_http(puerto, "GET", malo, cookie=cookie)
                assert st in (400, 404), f"Traversal '{malo}' devolvió {st}"

            # S-15: /api/v1/informes/{id}/archivo.html es descarga con CSP sandbox estricta
            st_html, hdrs, cuerpo = pedir_http(puerto, "GET", f"/api/v1/informes/{cid}/archivo.html", cookie=cookie)
            assert st_html == 200
            assert b"<html" in cuerpo.lower()
            assert "attachment" in hdrs.get("content-disposition", "").lower()
            csp = hdrs["content-security-policy"]
            assert "sandbox" in csp
            assert "default-src 'none'" in csp
            assert "script-src" not in csp
            assert "style-src 'unsafe-inline'" in csp
            assert "img-src data:" in csp
        finally:
            srv.apagar()
