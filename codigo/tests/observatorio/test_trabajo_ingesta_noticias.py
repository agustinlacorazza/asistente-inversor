"""Pruebas del trabajo `ingesta_noticias` en `GestorTrabajos` y endpoint `/api/v1/trabajos` (`15/06`)."""

from __future__ import annotations

import threading
from pathlib import Path

from fastapi.testclient import TestClient
from inversor.adaptadores.base import RepositorioSQLite
from inversor.api.app import crear_app
from inversor.aplicacion.trabajos import GestorTrabajos


def test_gestor_corre_ingesta_noticias_y_emite_eventos(tmp_path: Path):
    bd = tmp_path / "trab_not.db"
    RepositorioSQLite.abrir(bd).cerrar()
    llamado: dict[str, object] = {}

    def ejecutor_noticias(repo, ctx):
        job = repo.leer_trabajo(ctx.trabajo_id) or {}
        llamado["opciones"] = job.get("opciones")
        ctx.paso("descarga", "empieza")
        ctx.detalle("noticias", "Noticias: 1 de 1 (bcra_prensa)", avance=1.0, metricas={"fuente": "bcra_prensa"})
        ctx.paso("descarga", "termina")
        return {}

    gestor = GestorTrabajos(
        lambda: RepositorioSQLite.abrir(bd),
        ejecutor_noticias=ejecutor_noticias,
        intervalo_latido_s=0.05,
        intervalo_vigilante_s=0.1,
    )
    try:
        creado = gestor.lanzar("ingesta_noticias", {"fuente": "bcra_prensa", "completo": True})
        tid = creado["trabajo_id"]
        assert tid is not None
        assert creado["analisis_trabajo_id"] is None

        ok = gestor.esperar(tid, timeout=5.0)
        assert ok is True
        assert llamado["opciones"] == {"fuente": "bcra_prensa", "completo": True}

        detalle = gestor.leer_trabajo_con_progreso(tid)
        assert detalle is not None
        assert detalle["estado"] == "terminado"
        tipos_ev = [e["tipo"] for e in detalle["eventos"]]
        assert "paso" in tipos_ev
        assert "detalle" in tipos_ev
        assert "fin" in tipos_ev
    finally:
        gestor.cerrar(esperar=True)


def test_api_acepta_ingesta_noticias_y_bloquea_carril_ocupado(tmp_path: Path):
    bd = tmp_path / "api_not.db"
    RepositorioSQLite.abrir(bd).cerrar()
    liberar = threading.Event()

    def ejecutor_lento(_repo, _ctx):
        liberar.wait(timeout=3.0)
        return {}

    gestor = GestorTrabajos(
        lambda: RepositorioSQLite.abrir(bd),
        ejecutor_noticias=ejecutor_lento,
        intervalo_latido_s=0.05,
        intervalo_vigilante_s=0.1,
    )
    app = crear_app(puerto=8765, gestor=gestor, modo="prueba")
    secreto = app.state.inversor.sesion.secreto_inicial
    headers = {"X-Inversor": "1"}

    try:
        with TestClient(app, base_url="http://127.0.0.1:8765") as client:
            rs = client.post("/api/v1/sesion", json={"k": secreto}, headers=headers)
            assert rs.status_code == 204
            r1 = client.post(
                "/api/v1/trabajos",
                json={"tipo": "ingesta_noticias", "opciones": {"completo": True}},
                headers=headers,
            )
            assert r1.status_code == 202
            tid = r1.json()["trabajo_id"]

            r2 = client.post(
                "/api/v1/trabajos",
                json={"tipo": "ingesta_noticias", "opciones": {}},
                headers=headers,
            )
            assert r2.status_code == 409
            assert r2.json()["codigo"] == "carril_ocupado"

            liberar.set()
            ok = gestor.esperar(tid, timeout=5.0)
            assert ok is True
            detalle = gestor.leer_trabajo_con_progreso(tid)
            assert detalle is not None
            assert detalle["estado"] == "terminado"
    finally:
        liberar.set()
        gestor.cerrar(esperar=True)
