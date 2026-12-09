"""Pruebas de cabeceras de seguridad HTTP (`09` T5 y §5)."""

from __future__ import annotations

from pathlib import Path
from unittest import mock

from inversor.api import servidor
from inversor.nucleo import rutas

from tests import base_de_prueba
from tests.seguridad._helpers_api import canjear_sesion, pedir_http


def test_cabeceras_seguridad_en_api_y_html(tmp_path: Path):
    datos = tmp_path / "datos"
    informes = tmp_path / "informes"
    base_de_prueba.crear(datos / "inversor.db").close()
    with mock.patch.object(rutas, "DATOS", datos), mock.patch.object(rutas, "INFORMES", informes):
        srv = servidor.servir(puerto=0, abrir_navegador=False)
        try:
            puerto = srv.server_address[1]
            cookie = canjear_sesion(puerto, srv.secreto_arranque)
            for ruta in ("/", "/api/v1/salud", "/api/v1/informes"):
                st, hdrs, _ = pedir_http(puerto, "GET", ruta, cookie=cookie)
                assert st == 200
                csp = hdrs["content-security-policy"]
                assert "default-src 'none'" in csp
                assert "script-src 'self'" in csp
                assert "script-src 'self' 'unsafe-inline'" not in csp
                assert "unsafe-eval" not in csp
                assert "frame-ancestors 'none'" in csp
                assert "object-src 'none'" in csp
                assert "require-trusted-types-for 'script'" in csp
                assert "trusted-types default" in csp
                assert hdrs["x-content-type-options"] == "nosniff"
                assert hdrs["referrer-policy"] == "no-referrer"
                assert hdrs["cross-origin-opener-policy"] == "same-origin"
                assert hdrs["cross-origin-resource-policy"] == "same-origin"
                assert "camera=()" in hdrs["permissions-policy"]
                assert "access-control-allow-origin" not in hdrs
                if ruta.startswith("/api"):
                    assert "no-store" in hdrs["cache-control"]
        finally:
            srv.apagar()
