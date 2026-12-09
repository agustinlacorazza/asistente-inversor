"""Pruebas de seguridad de comisiones propias (`09` T25, `13` §9)."""

from __future__ import annotations

import json
from pathlib import Path
from unittest import mock

from inversor.adaptadores.base import RepositorioSQLite, auditoria
from inversor.api import servidor
from inversor.nucleo import rutas

from tests import base_de_prueba
from tests.seguridad._helpers_api import canjear_sesion, pedir_http


def test_t25_comisiones_propias_exigen_sesion_validan_rango_agregan_sin_pisar_y_auditan(tmp_path: Path):
    datos = tmp_path / "datos"
    informes = tmp_path / "informes"
    base_de_prueba.crear(datos / "inversor.db").close()

    with mock.patch.object(rutas, "DATOS", datos), mock.patch.object(rutas, "INFORMES", informes):
        srv = servidor.servir(puerto=0, abrir_navegador=False)
        try:
            puerto = srv.server_address[1]
            # Sin sesión -> 401
            st_sin, _, _ = pedir_http(
                puerto,
                "PUT",
                "/api/v1/comisiones/cocos/cedear",
                cuerpo={"plan": "estandar", "campo": "comision_pct", "valor": "0.5", "desde": "2026-12-08"},
            )
            assert st_sin == 401

            cookie = canjear_sesion(puerto, srv.secreto_arranque)

            # Fuera de rango (> 10%) o mínimo negativo -> 422 validacion
            st_mal1, _, body_mal1 = pedir_http(
                puerto,
                "PUT",
                "/api/v1/comisiones/cocos/cedear",
                cuerpo={"plan": "estandar", "campo": "comision_pct", "valor": "15.0", "desde": "2026-12-08"},
                cookie=cookie,
            )
            assert st_mal1 == 422
            assert json.loads(body_mal1)["codigo"] == "validacion"

            st_mal2, _, _ = pedir_http(
                puerto,
                "PUT",
                "/api/v1/comisiones/cocos/cedear",
                cuerpo={"plan": "estandar", "campo": "minimo_ars", "valor": "-10", "desde": "2026-12-08"},
                cookie=cookie,
            )
            assert st_mal2 == 422

            # Agregar dos filas para el mismo campo: nunca pisa la anterior
            for val in ("0.5", "0.4"):
                st_ok, _, _ = pedir_http(
                    puerto,
                    "PUT",
                    "/api/v1/comisiones/cocos/cedear",
                    cuerpo={"plan": "estandar", "campo": "comision_pct", "valor": val, "desde": "2026-12-08"},
                    cookie=cookie,
                )
                assert st_ok == 200

            st_ver, _, _ = pedir_http(
                puerto,
                "POST",
                "/api/v1/comisiones/cocos/verificacion",
                cuerpo={},
                cookie=cookie,
            )
            assert st_ver == 200

            repo = RepositorioSQLite.abrir(datos / "inversor.db")
            try:
                propias = repo.listar_comisiones_persona()
                assert [p["valor"] for p in propias] == ["0.5", "0.4"]
                reg_aud = repo.listar_auditoria(limite=10)
                acciones = [r["accion"] for r in reg_aud]
                assert "comision_propia" in acciones
                assert "verificacion_comisiones" in acciones
                assert auditoria.verificar_cadena(repo.conexion) is True
            finally:
                repo.cerrar()
        finally:
            srv.apagar()
