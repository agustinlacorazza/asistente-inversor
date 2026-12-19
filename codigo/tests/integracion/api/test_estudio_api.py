"""G20: endpoints del estudio económico (lanzar, leer el vigente, historial y uno puntual)."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from inversor.adaptadores.base import RepositorioSQLite
from inversor.api.servidor import crear_app
from inversor.aplicacion.trabajos import GestorTrabajos
from inversor.nucleo import rutas

CAB = {
    "Host": "127.0.0.1:8776",
    "Origin": "http://127.0.0.1:8776",
    "Sec-Fetch-Site": "same-origin",
    "X-Inversor": "1",
}
ESTUDIO = {
    "version": "1",
    "fecha": "2026-12-18",
    "estado": "ok",
    "modulos": [{"id": "M1", "nombre": "Actividad", "estado": "ok", "contenido": {"tendencia": "estable"}}],
    "sintesis": {"tesis_central": "x"},
    "revision": None,
    "avisos": [],
    "marcas": {},
    "metricas": {"modulos_ok": 1},
    "proveedores": [{"proveedor": "local", "modelo": "qwen3:14b"}],
    "uso": {"entrada": 1, "salida": 1},
    "costo_usd": "0",
}


def _cliente(tmp_path: Path, vistos: list[dict]):
    datos_dir = tmp_path / "datos"
    datos_dir.mkdir(parents=True, exist_ok=True)
    rutas.DATOS = datos_dir
    bd = datos_dir / "inversor.db"
    RepositorioSQLite.abrir(bd).cerrar()

    def _ejecutor(repo_, ctx):
        vistos.append(dict(ctx.opts))
        return {}

    gestor = GestorTrabajos(lambda: RepositorioSQLite.abrir(bd), ejecutor_estudio=_ejecutor)
    app = crear_app(puerto=8776, abrir_repo=lambda: RepositorioSQLite.abrir(bd), gestor=gestor)
    cli = TestClient(app, base_url="http://127.0.0.1:8776")
    assert (
        cli.post("/api/v1/sesion", json={"k": app.state.inversor.sesion.secreto_inicial}, headers=CAB).status_code
        == 204
    )
    return cli, gestor, bd


def test_lanza_el_estudio_con_el_motor_elegido(tmp_path: Path):
    ant = rutas.DATOS
    vistos: list[dict] = []
    cli, gestor, _ = _cliente(tmp_path, vistos)
    try:
        r = cli.post("/api/v1/observatorio/estudio", json={"proveedor": "local"}, headers=CAB)
        assert r.status_code == 202, r.text
        assert gestor.esperar(r.json()["trabajo_id"], timeout=5.0)
        assert vistos[0] == {"proveedor": "local", "permitir_respaldo_externo": False}
    finally:
        rutas.DATOS = ant
        gestor.cerrar()


def test_sin_estudio_devuelve_null_y_con_estudio_el_ultimo_que_sirve(tmp_path: Path):
    ant = rutas.DATOS
    cli, gestor, bd = _cliente(tmp_path, [])
    try:
        assert cli.get("/api/v1/observatorio/estudio", headers=CAB).json() == {"estudio": None}
        repo = RepositorioSQLite.abrir(bd)
        primero = repo.guardar_estudio(ESTUDIO)
        repo.guardar_estudio({**ESTUDIO, "estado": "fallido", "fecha": "2026-12-19"})
        repo.cerrar()
        vigente = cli.get("/api/v1/observatorio/estudio", headers=CAB).json()["estudio"]
        assert vigente["id"] == primero and vigente["contenido"]["sintesis"]["tesis_central"] == "x"
        historial = cli.get("/api/v1/observatorio/estudio/historial", headers=CAB).json()
        assert [h["estado"] for h in historial] == ["fallido", "ok"]
        puntual = cli.get(f"/api/v1/observatorio/estudio/{primero}", headers=CAB)
        assert puntual.status_code == 200 and puntual.json()["fecha"] == "2026-12-18"
        assert cli.get("/api/v1/observatorio/estudio/9999", headers=CAB).status_code == 404
    finally:
        rutas.DATOS = ant
        gestor.cerrar()


def test_proveedor_desconocido_se_rechaza(tmp_path: Path):
    ant = rutas.DATOS
    cli, gestor, _ = _cliente(tmp_path, [])
    try:
        assert cli.post("/api/v1/observatorio/estudio", json={"proveedor": "otro"}, headers=CAB).status_code == 422
    finally:
        rutas.DATOS = ant
        gestor.cerrar()
