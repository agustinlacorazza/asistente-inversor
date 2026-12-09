"""Pruebas de API para actualizaciones, importación, origen en preferencias y borrado total (`03` §9.2)."""

from __future__ import annotations

import tempfile
from pathlib import Path
from unittest import mock

from fastapi.testclient import TestClient
from inversor.adaptadores.base import RepositorioSQLite
from inversor.api import dependencias as deps
from inversor.api.app import crear_app
from inversor.aplicacion.actualizaciones import ServicioActualizaciones


class _StubAdaptador:
    def buscar(self, origen: str, *, canal: str | None = None):
        return None

    def descargar(self, origen: str, info_cruda, *, canal: str | None = None) -> None:
        pass

    def aplicar_y_reiniciar(self, info_cruda, args=()) -> None:
        pass

    def aplicar_al_cerrar(self, info_cruda) -> None:
        pass


def _cliente_autenticado(base: Path, *, modo: str = "instalado"):
    bd = base / "datos" / "inversor.db"
    servicio = ServicioActualizaciones(
        modo=modo,
        canal="estable",
        origen_defecto=str(base / "publicaciones"),
        adaptador=_StubAdaptador(),
        repo_factory=lambda: RepositorioSQLite.abrir(bd),
        version_actual="2.7.0",
    )
    app = crear_app(
        puerto=8765,
        modo=modo,  # type: ignore[arg-type]
        abrir_repo=lambda: RepositorioSQLite.abrir(bd),
        actualizaciones=servicio,
    )
    cliente = TestClient(app, base_url="http://127.0.0.1:8765")
    cab = {
        "Host": "127.0.0.1:8765",
        "Origin": "http://127.0.0.1:8765",
        "Sec-Fetch-Site": "same-origin",
        "X-Inversor": "1",
    }
    resp_s = cliente.post("/api/v1/sesion", json={"k": app.state.inversor.sesion.secreto_inicial}, headers=cab)
    assert resp_s.status_code == 204
    return cliente, cab, app


def test_rutas_actualizaciones_y_preferencia_http_rechazada():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        base = Path(tmp)
        bd = base / "datos" / "inversor.db"
        repo = RepositorioSQLite.abrir(bd)
        repo.cerrar()
        cliente, cab, app = _cliente_autenticado(base, modo="instalado")

        with mock.patch.object(deps, "abrir_repositorio", side_effect=lambda: RepositorioSQLite.abrir(bd)):
            sin_sesion = TestClient(crear_app(puerto=8765), base_url="http://127.0.0.1:8765").get(
                "/api/v1/app/actualizacion",
                headers={"Host": "127.0.0.1:8765"},
            )
            assert sin_sesion.status_code == 401

            est = cliente.get("/api/v1/app/actualizacion", headers=cab)
            assert est.status_code == 200
            assert est.json()["estado"] == "al_dia"

            mal_origen = cliente.put(
                "/api/v1/preferencias/actualizaciones_origen",
                json={"valor": "http://no-permitido.local"},
                headers=cab,
            )
            assert mal_origen.status_code == 422

            busqueda = cliente.post("/api/v1/app/actualizacion/busqueda", headers=cab)
            assert busqueda.status_code == 202
            hilo = app.state.inversor.actualizaciones._hilo
            if hilo is not None:
                hilo.join(timeout=5)


def test_desarrollo_bloquea_busqueda_y_borrado_exige_confirmacion():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        base = Path(tmp)
        bd = base / "datos" / "inversor.db"
        repo = RepositorioSQLite.abrir(bd)
        repo.cerrar()
        cliente, cab, _ = _cliente_autenticado(base, modo="desarrollo")

        with mock.patch.object(deps, "abrir_repositorio", side_effect=lambda: RepositorioSQLite.abrir(bd)):
            busq = cliente.post("/api/v1/app/actualizacion/busqueda", headers=cab)
            assert busq.status_code == 409

            mal_borrado = cliente.post(
                "/api/v1/sistema/borrado-total",
                json={"confirmacion": "no", "guardar_respaldo": True},
                headers=cab,
            )
            assert mal_borrado.status_code == 422
