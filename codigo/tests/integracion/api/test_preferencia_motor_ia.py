"""G17: el motor de IA se recuerda por superficie y solo acepta superficies y proveedores conocidos."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from inversor.adaptadores.base import RepositorioSQLite
from inversor.api.app import crear_app
from inversor.nucleo import rutas


@pytest.fixture()
def entorno(tmp_path: Path):
    datos_dir = tmp_path / "datos"
    datos_dir.mkdir(parents=True, exist_ok=True)
    bd = datos_dir / "inversor.db"
    RepositorioSQLite.abrir(bd).cerrar()
    ant = rutas.DATOS
    rutas.DATOS = datos_dir
    try:
        app = crear_app(puerto=8776, abrir_repo=lambda: RepositorioSQLite.abrir(bd))
        cli = TestClient(app, base_url="http://127.0.0.1:8776")
        cab = {
            "Host": "127.0.0.1:8776",
            "Origin": "http://127.0.0.1:8776",
            "Sec-Fetch-Site": "same-origin",
            "X-Inversor": "1",
        }
        assert (
            cli.post("/api/v1/sesion", json={"k": app.state.inversor.sesion.secreto_inicial}, headers=cab).status_code
            == 204
        )
        yield cli, cab
    finally:
        rutas.DATOS = ant


def test_guarda_y_devuelve_el_motor_por_superficie(entorno):
    cli, cab = entorno
    valor = {"vision": "local", "consulta": "gemini"}
    r = cli.put("/api/v1/preferencias/ia_motor_por_superficie", json={"valor": valor}, headers=cab)
    assert r.status_code == 200, r.text
    assert cli.get("/api/v1/preferencias", headers=cab).json()["preferencias"]["ia_motor_por_superficie"] == valor


@pytest.mark.parametrize(
    "valor",
    [{"vision": "skynet"}, {"pantalla_rara": "local"}, "local", ["local"], {"vision": 3}],
)
def test_rechaza_valores_invalidos(entorno, valor):
    cli, cab = entorno
    r = cli.put("/api/v1/preferencias/ia_motor_por_superficie", json={"valor": valor}, headers=cab)
    assert r.status_code == 422


@pytest.mark.parametrize("valor", ["todos", [], ["iol", "ppi"], ["BRK_A"]])
def test_g24_decidir_brokers_guarda_todos_o_una_lista_de_ids(entorno, valor):
    cli, cab = entorno
    r = cli.put("/api/v1/preferencias/decidir_brokers", json={"valor": valor}, headers=cab)
    assert r.status_code == 200, r.text
    assert cli.get("/api/v1/preferencias", headers=cab).json()["preferencias"]["decidir_brokers"] == valor


@pytest.mark.parametrize(
    "valor", ["iol", ["iol", 3], [{"id": "iol"}], ["con espacio"], ["x" * 41], 5, None, ["a"] * 51]
)
def test_g24_decidir_brokers_rechaza_valores_invalidos(entorno, valor):
    cli, cab = entorno
    r = cli.put("/api/v1/preferencias/decidir_brokers", json={"valor": valor}, headers=cab)
    assert r.status_code == 422
