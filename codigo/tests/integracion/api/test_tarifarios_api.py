"""G25: endpoints de tarifarios (`GET /api/v1/costos/tarifarios`, `POST …/actualizar`, `POST …/{broker}/confirmacion`).

Respuestas grabadas sintéticas servidas por un transporte simulado: sin red."""

from __future__ import annotations

from pathlib import Path

import httpx2
import pytest
from fastapi.testclient import TestClient
from inversor.adaptadores.base import RepositorioSQLite
from inversor.adaptadores.fuentes.http import ClienteHttp
from inversor.api import dependencias as deps
from inversor.api.app import crear_app
from inversor.nucleo import rutas
from tests.contratos.tarifarios.test_extractores import BULL, IOL, PPI


@pytest.fixture()
def entorno(tmp_path: Path, monkeypatch):
    datos_dir = tmp_path / "datos"
    datos_dir.mkdir(parents=True, exist_ok=True)
    bd = datos_dir / "inversor.db"
    RepositorioSQLite.abrir(bd).cerrar()
    paginas = {"www.invertironline.com": IOL, "portfoliopersonal.com": PPI, "bullmarket.com.ar": BULL}
    descargas: list[str] = []

    def handler(req: httpx2.Request) -> httpx2.Response:
        if req.url.path == "/robots.txt":
            return httpx2.Response(404)
        descargas.append(req.url.host)
        html = paginas.get(req.url.host)
        if html is None:
            return httpx2.Response(503)
        return httpx2.Response(200, headers={"Content-Type": "text/html"}, content=html.encode())

    monkeypatch.setattr(
        deps, "ClienteHttp", lambda repo=None: ClienteHttp(transport=httpx2.MockTransport(handler), espera_base=0.0)
    )
    ant = rutas.DATOS
    rutas.DATOS = datos_dir
    try:
        app = crear_app(puerto=8791, abrir_repo=lambda: RepositorioSQLite.abrir(bd))
        cli = TestClient(app, base_url="http://127.0.0.1:8791")
        cab = {
            "Host": "127.0.0.1:8791",
            "Origin": "http://127.0.0.1:8791",
            "Sec-Fetch-Site": "same-origin",
            "X-Inversor": "1",
        }
        assert (
            cli.post("/api/v1/sesion", json={"k": app.state.inversor.sesion.secreto_inicial}, headers=cab).status_code
            == 204
        )
        yield {"cli": cli, "cab": cab, "paginas": paginas, "descargas": descargas}
    finally:
        rutas.DATOS = ant


def test_estado_inicial_lista_los_seis_brokers_en_orden_del_catalogo_sin_descargar(entorno):
    r = entorno["cli"].get("/api/v1/costos/tarifarios", headers=entorno["cab"])
    assert r.status_code == 200
    brokers = r.json()["brokers"]
    assert [b["broker"] for b in brokers] == ["balanz", "cocos", "iol", "bull", "ppi", "ieb"]
    por = {b["broker"]: b for b in brokers}
    assert por["iol"]["estado"] == "sin_lectura" and por["iol"]["legible"] is True
    for b in ("balanz", "cocos", "ieb"):
        assert por[b]["estado"] == "no_legible" and por[b]["motivo_no_legible"]
    assert entorno["descargas"] == []


def test_actualizar_baja_iol_ppi_y_bull_y_deja_el_estado_con_fecha(entorno):
    r = entorno["cli"].post("/api/v1/costos/tarifarios/actualizar", headers=entorno["cab"], json={})
    assert r.status_code == 200, r.text
    cuerpo = r.json()
    assert [x["broker"] for x in cuerpo["resultados"]] == ["iol", "bull", "ppi"] or {
        x["broker"] for x in cuerpo["resultados"]
    } == {"iol", "bull", "ppi"}
    assert all(x["lectura"] == "ok" and x["se_usa"] for x in cuerpo["resultados"])
    por = {b["broker"]: b for b in cuerpo["estado"]["brokers"]}
    assert por["iol"]["estado"] == "usada" and por["iol"]["tarifa"]["procedencia"].endswith(", hoy")
    assert por["ppi"]["tarifa"]["vigente_desde"] == "2026-07-01"
    assert por["bull"]["tarifa"]["orientativo"] is True
    assert por["iol"]["tarifa"]["instrumentos"][0]["clases_costo"]
    again = entorno["cli"].get("/api/v1/costos/tarifarios", headers=entorno["cab"]).json()
    assert {b["broker"]: b["estado"] for b in again["brokers"]}["bull"] == "usada"


def test_actualizar_un_solo_broker_y_un_fallo_no_detiene_a_los_otros(entorno):
    entorno["paginas"].pop("portfoliopersonal.com")  # PPI responde 503
    r = entorno["cli"].post("/api/v1/costos/tarifarios/actualizar", headers=entorno["cab"], json={})
    res = {x["broker"]: x for x in r.json()["resultados"]}
    assert res["ppi"]["lectura"] == "error" and res["ppi"]["se_usa"] is False and res["ppi"]["mensaje"]
    assert res["iol"]["lectura"] == "ok" and res["bull"]["lectura"] == "ok"
    solo = entorno["cli"].post(
        "/api/v1/costos/tarifarios/actualizar", headers=entorno["cab"], json={"brokers": ["iol"]}
    )
    assert [x["broker"] for x in solo.json()["resultados"]] == ["iol"]


def test_confirmar_sin_nada_retenido_es_409(entorno):
    r = entorno["cli"].post("/api/v1/costos/tarifarios/iol/confirmacion", headers=entorno["cab"])
    assert r.status_code == 409


def test_cambio_grande_queda_retenido_y_se_confirma_por_la_api(entorno):
    cli, cab = entorno["cli"], entorno["cab"]
    cli.post("/api/v1/costos/tarifarios/actualizar", headers=cab, json={"brokers": ["ppi"]})
    entorno["paginas"]["portfoliopersonal.com"] = PPI.replace("0,6 % + IVA", "0,95 % + IVA")
    r = cli.post("/api/v1/costos/tarifarios/actualizar", headers=cab, json={"brokers": ["ppi"]})
    ppi = next(b for b in r.json()["estado"]["brokers"] if b["broker"] == "ppi")
    assert ppi["retenida"]["confirmable"] is True and "0,60 % a 0,95 %" in ppi["retenida"]["mensaje"]
    c = cli.post("/api/v1/costos/tarifarios/ppi/confirmacion", headers=cab)
    assert c.status_code == 200 and c.json()["confirmada"] is True
    ppi2 = next(b for b in c.json()["estado"]["brokers"] if b["broker"] == "ppi")
    assert ppi2["retenida"] is None
    assert next(i for i in ppi2["tarifa"]["instrumentos"] if i["tipo"] == "acciones")["comision_pct"] == "0.95"
