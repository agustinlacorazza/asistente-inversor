"""Pruebas de validación estricta de cabecera Host (`09` T2, `16` §2.2)."""

from __future__ import annotations

import json
from pathlib import Path
from unittest import mock

from inversor.api import servidor
from inversor.nucleo import rutas

from tests import base_de_prueba
from tests.seguridad._helpers_api import pedir_http


def test_rechaza_host_ajeno_o_sin_ip_127(tmp_path: Path):
    datos = tmp_path / "datos"
    informes = tmp_path / "informes"
    base = base_de_prueba.crear(datos / "inversor.db")
    base.close()
    with mock.patch.object(rutas, "DATOS", datos), mock.patch.object(rutas, "INFORMES", informes):
        srv = servidor.servir(puerto=0, abrir_navegador=False)
        try:
            puerto = srv.server_address[1]
            for host_malo in ("rebind.example", f"localhost:{puerto}", "127.0.0.1:9999", "0.0.0.0:8765", ""):
                st, _, body = pedir_http(puerto, "GET", "/api/v1/salud", cabeceras={"Host": host_malo})
                assert st == 403, f"Host '{host_malo}' debió dar 403 y dio {st}"
                assert json.loads(body)["codigo"] == "host_invalido"

            st_ok, _, _ = pedir_http(puerto, "GET", "/api/v1/salud", cabeceras={"Host": f"127.0.0.1:{puerto}"})
            assert st_ok == 200
        finally:
            srv.apagar()
