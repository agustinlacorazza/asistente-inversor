"""G17: `POST /api/v1/observatorio/lectura` lanza solo la lectura con el motor elegido."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from inversor.adaptadores.base import RepositorioSQLite
from inversor.api.servidor import crear_app
from inversor.aplicacion import evaluacion_ia
from inversor.aplicacion.trabajos import GestorTrabajos
from inversor.nucleo import rutas

CAB = {
    "Host": "127.0.0.1:8775",
    "Origin": "http://127.0.0.1:8775",
    "Sec-Fetch-Site": "same-origin",
    "X-Inversor": "1",
}


def _cliente(tmp_path: Path, vistos: list[dict]):
    datos_dir = tmp_path / "datos"
    datos_dir.mkdir(parents=True, exist_ok=True)
    rutas.DATOS = datos_dir
    bd = datos_dir / "inversor.db"
    repo = RepositorioSQLite.abrir(bd)
    datos = dict(evaluacion_ia.casos_evaluacion_fijos()[0])
    datos["fecha"] = "2026-12-08"
    datos["estado"] = "ok"
    cid = repo.guardar_corrida(datos, [])
    repo.cerrar()

    def _ejecutor(repo_, ctx):
        vistos.append(dict(ctx.opts))
        return {"analisis_version": None}

    gestor = GestorTrabajos(lambda: RepositorioSQLite.abrir(bd), ejecutor_lectura=_ejecutor)
    app = crear_app(puerto=8775, abrir_repo=lambda: RepositorioSQLite.abrir(bd), gestor=gestor)
    cli = TestClient(app, base_url="http://127.0.0.1:8775")
    assert (
        cli.post("/api/v1/sesion", json={"k": app.state.inversor.sesion.secreto_inicial}, headers=CAB).status_code
        == 204
    )
    return cli, gestor, cid


def test_lanza_la_lectura_con_el_proveedor_elegido_y_sin_respaldo_externo(tmp_path: Path):
    ant = rutas.DATOS
    vistos: list[dict] = []
    cli, gestor, cid = _cliente(tmp_path, vistos)
    try:
        r = cli.post(
            "/api/v1/observatorio/lectura",
            json={"corrida_id": cid, "proveedor": "local"},
            headers=CAB,
        )
        assert r.status_code == 202, r.text
        assert gestor.esperar(r.json()["trabajo_id"], timeout=5.0)
        assert vistos[0]["proveedor"] == "local"
        assert vistos[0]["permitir_respaldo_externo"] is False
        assert vistos[0]["corrida_id"] == cid
    finally:
        rutas.DATOS = ant
        gestor.cerrar()


def test_respaldo_externo_solo_si_lo_pide(tmp_path: Path):
    ant = rutas.DATOS
    vistos: list[dict] = []
    cli, gestor, cid = _cliente(tmp_path, vistos)
    try:
        r = cli.post(
            "/api/v1/observatorio/lectura",
            json={"corrida_id": cid, "proveedor": "local", "permitir_respaldo_externo": True},
            headers=CAB,
        )
        assert gestor.esperar(r.json()["trabajo_id"], timeout=5.0)
        assert vistos[0]["permitir_respaldo_externo"] is True
    finally:
        rutas.DATOS = ant
        gestor.cerrar()


def test_proveedor_desconocido_se_rechaza(tmp_path: Path):
    ant = rutas.DATOS
    cli, gestor, cid = _cliente(tmp_path, [])
    try:
        r = cli.post("/api/v1/observatorio/lectura", json={"corrida_id": cid, "proveedor": "otro"}, headers=CAB)
        assert r.status_code == 422
    finally:
        rutas.DATOS = ant
        gestor.cerrar()


def test_corrida_inexistente_es_404(tmp_path: Path):
    ant = rutas.DATOS
    cli, gestor, _ = _cliente(tmp_path, [])
    try:
        r = cli.post("/api/v1/observatorio/lectura", json={"corrida_id": 999}, headers=CAB)
        assert r.status_code == 404
    finally:
        rutas.DATOS = ant
        gestor.cerrar()
