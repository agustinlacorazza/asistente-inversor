"""Pruebas de protección CSRF (`09` T1, `16` §2.2)."""

from __future__ import annotations

import json
from pathlib import Path
from unittest import mock

import pytest
from inversor.api import servidor
from inversor.nucleo import rutas

from tests import base_de_prueba
from tests.seguridad._helpers_api import canjear_sesion, pedir_http


@pytest.fixture()
def srv_csrf(tmp_path: Path):
    datos = tmp_path / "datos"
    informes = tmp_path / "informes"
    base = base_de_prueba.crear(datos / "inversor.db")
    base.close()
    with mock.patch.object(rutas, "DATOS", datos), mock.patch.object(rutas, "INFORMES", informes):
        srv = servidor.servir(puerto=0, abrir_navegador=False)
        try:
            puerto = srv.server_address[1]
            cookie = canjear_sesion(puerto, srv.secreto_arranque)
            yield puerto, cookie, srv
        finally:
            srv.apagar()


def test_rechaza_post_sin_cabecera_x_inversor_origin_ajeno_o_sec_fetch_cruzado(srv_csrf):
    puerto, cookie, _ = srv_csrf

    # Sin X-Inversor en POST (incluso con cookie válida)
    st, hdrs, body = pedir_http(
        puerto,
        "POST",
        "/api/v1/preferencias/tema",
        cuerpo={"valor": "oscuro"},
        cabeceras={"X-Inversor": ""},
        cookie=cookie,
    )
    # Probar PUT también sin cabecera X-Inversor
    st_put, hdrs_put, body_put = pedir_http(
        puerto,
        "PUT",
        "/api/v1/preferencias/tema",
        cuerpo={"valor": "oscuro"},
        cabeceras={"X-Inversor": ""},
        cookie=cookie,
    )
    assert st in (403, 405)
    assert st_put == 403
    assert json.loads(body_put)["codigo"] == "origen_invalido"
    assert "access-control-allow-origin" not in hdrs_put

    # Origin ajeno
    st_org, _, body_org = pedir_http(
        puerto,
        "PUT",
        "/api/v1/preferencias/tema",
        cuerpo={"valor": "oscuro"},
        cabeceras={"Origin": "https://atacante.example"},
        cookie=cookie,
    )
    assert st_org == 403
    assert json.loads(body_org)["codigo"] == "origen_invalido"

    # Sec-Fetch-Site cruzado
    for malo in ("cross-site", "same-site"):
        st_sf, _, body_sf = pedir_http(
            puerto,
            "PUT",
            "/api/v1/preferencias/tema",
            cuerpo={"valor": "oscuro"},
            cabeceras={"Sec-Fetch-Site": malo},
            cookie=cookie,
        )
        assert st_sf == 403
        assert json.loads(body_sf)["codigo"] == "origen_invalido"

    # Con Sec-Fetch-Site same-origin + Origin propio + cookie + X-Inversor funciona
    st_ok, hdrs_ok, _ = pedir_http(
        puerto,
        "PUT",
        "/api/v1/preferencias/tema",
        cuerpo={"valor": "oscuro"},
        cabeceras={"Origin": f"http://127.0.0.1:{puerto}", "Sec-Fetch-Site": "same-origin", "X-Inversor": "1"},
        cookie=cookie,
    )
    assert st_ok == 200
    assert "access-control-allow-origin" not in hdrs_ok
