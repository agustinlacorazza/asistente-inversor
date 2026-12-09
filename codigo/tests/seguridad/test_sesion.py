"""Pruebas de sesión, cookies aisladas por puerto y cierre de rutas legadas (`16` D-36, D-37, S-01..S-03, S-16)."""

from __future__ import annotations

import json
from pathlib import Path
from unittest import mock

import pytest
from inversor.api import servidor
from inversor.nucleo import rutas

from tests import base_de_prueba
from tests.seguridad._helpers_api import canjear_sesion, pedir_http

RUTAS_VIEJAS_GET = (
    "/api/sesion",
    "/api/ia/preguntas",
    "/api/estado",
    "/api/plan/paquete",
    "/api/planes",
    "/api/planes/1",
    "/api/ia",
    "/api/progreso",
)
RUTAS_VIEJAS_POST = (
    "/api/latido",
    "/api/adios",
    "/api/abrir",
    "/api/cerrar",
    "/api/actualizar",
    "/api/aprobar",
    "/api/aporte",
    "/api/simular",
    "/api/planes/generar",
    "/api/planes/guardar",
    "/api/ia/desbloquear",
    "/api/ia/recuperar",
    "/api/ia/probar",
    "/api/ia/borrar",
)


@pytest.fixture()
def dos_servidores(tmp_path: Path):
    datos1 = tmp_path / "d1"
    inf1 = tmp_path / "i1"
    datos2 = tmp_path / "d2"
    inf2 = tmp_path / "i2"
    base_de_prueba.crear(datos1 / "inversor.db").close()
    base_de_prueba.crear(datos2 / "inversor.db").close()

    with mock.patch.object(rutas, "DATOS", datos1), mock.patch.object(rutas, "INFORMES", inf1):
        s1 = servidor.servir(puerto=0, abrir_navegador=False)
    try:
        with mock.patch.object(rutas, "DATOS", datos2), mock.patch.object(rutas, "INFORMES", inf2):
            s2 = servidor.servir(puerto=0, abrir_navegador=False)
        try:
            yield s1, s2
        finally:
            s2.apagar()
    finally:
        s1.apagar()


def test_s01_a_s03_todas_las_rutas_exigen_cookie_salvo_salud(dos_servidores):
    s1, _ = dos_servidores
    p1 = s1.server_address[1]

    # /api/salud y /api/v1/salud responden 200 sin cookie
    for libre in ("/api/salud", "/api/v1/salud"):
        st, _, body = pedir_http(p1, "GET", libre)
        assert st == 200
        assert "token" not in json.loads(body)

    # S-01, S-02, S-03: toda ruta vieja GET y POST sin cookie -> 401 sesion_requerida
    for ruta in RUTAS_VIEJAS_GET:
        st, _, body = pedir_http(p1, "GET", ruta)
        assert st == 401, f"{ruta} sin cookie devolvió {st}: {body!r}"
        data = json.loads(body)
        assert data["codigo"] == "sesion_requerida"
        assert "token" not in data
        assert "preguntas" not in data

    for ruta in RUTAS_VIEJAS_POST:
        st, _, body = pedir_http(p1, "POST", ruta, cuerpo={})
        assert st == 401, f"POST {ruta} sin cookie devolvió {st}: {body!r}"
        assert json.loads(body)["codigo"] == "sesion_requerida"

    # Secreto de un solo uso: segunda vez falla con 403
    cookie = canjear_sesion(p1, s1.secreto_arranque)
    st_dup, _, _ = pedir_http(p1, "POST", "/api/v1/sesion", cuerpo={"k": s1.secreto_arranque})
    assert st_dup == 403

    # /api/sesion ni siquiera entrega el token viejo aunque tenga cookie
    st_ses, _, body_ses = pedir_http(p1, "GET", "/api/sesion", cookie=cookie)
    assert "token" not in body_ses.decode("utf-8", "replace")


def test_t4_s16_cookie_httponly_samesite_y_aislada_por_puerto(dos_servidores):
    s1, s2 = dos_servidores
    p1, p2 = s1.server_address[1], s2.server_address[1]
    assert p1 != p2

    st, hdrs, _ = pedir_http(p1, "POST", "/api/v1/sesion", cuerpo={"k": s1.secreto_arranque})
    assert st == 204
    set_cookie = hdrs["set-cookie"]
    assert f"inversor_sesion_{p1}=" in set_cookie
    assert "httponly" in set_cookie.lower()
    assert "samesite=strict" in set_cookie.lower()

    cookie1 = set_cookie.split(";", 1)[0]
    cookie2 = canjear_sesion(p2, s2.secreto_arranque)

    # Enviar ambas cookies al servidor 1 y al servidor 2: no se pisan (D-36, S-16)
    mezcla = f"{cookie1}; {cookie2}"
    assert pedir_http(p1, "GET", "/api/v1/informes", cookie=mezcla)[0] == 200
    assert pedir_http(p2, "GET", "/api/v1/informes", cookie=mezcla)[0] == 200
    # Usar solo cookie del servidor 2 contra servidor 1 falla 401
    assert pedir_http(p1, "GET", "/api/v1/informes", cookie=cookie2)[0] == 401
