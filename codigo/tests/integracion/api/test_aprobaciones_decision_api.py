"""Pruebas de integración de `POST /api/v1/decidir/aprobaciones` (`v4` §5.4)."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from inversor.adaptadores.base import RepositorioSQLite, aprobaciones_repo, cartera_repo
from inversor.api.app import crear_app
from inversor.aplicacion.aprobacion_decision import evaluar_y_comparar_aprobacion
from inversor.nucleo import rutas


@pytest.fixture()
def entorno_aprobaciones(tmp_path: Path):
    datos_dir = tmp_path / "datos"
    datos_dir.mkdir(parents=True, exist_ok=True)
    bd = datos_dir / "inversor.db"
    RepositorioSQLite.abrir(bd).cerrar()

    ant_datos = rutas.DATOS
    rutas.DATOS = datos_dir
    try:
        app = crear_app(puerto=8773, abrir_repo=lambda: RepositorioSQLite.abrir(bd))
        cliente = TestClient(app, base_url="http://127.0.0.1:8773")
        cab = {
            "Host": "127.0.0.1:8773",
            "Origin": "http://127.0.0.1:8773",
            "Sec-Fetch-Site": "same-origin",
            "X-Inversor": "1",
        }
        ses = cliente.post("/api/v1/sesion", json={"k": app.state.inversor.sesion.secreto_inicial}, headers=cab)
        assert ses.status_code == 204
        yield {"cliente": cliente, "cab": cab, "bd": bd}
    finally:
        rutas.DATOS = ant_datos


def _sembrar_corrida(bd: Path) -> int:
    repo = RepositorioSQLite.abrir(bd)
    try:
        datos = {
            "version": "4.0.0",
            "fecha": "2026-12-16",
            "estado": "completa",
            "ccl": 1450.0,
            "renta_variable": [
                {"ticker": "SPY", "cedear": 20340.0, "tendencia": True},
                {"ticker": "VEA", "cedear": 11420.0, "tendencia": True},
                {"ticker": "QQQ", "cedear": 55525.0, "tendencia": True},
                {"ticker": "XLE", "cedear": 50300.0, "tendencia": True},
                {"ticker": "GLD", "cedear": 11950.0, "tendencia": True},
            ],
            "bonos": [
                {
                    "ticker": "GD29",
                    "tir": 0.12,
                    "duracion": 1.5,
                    "ley": "ny",
                    "volumen": 5000,
                    "spread": 0.06,
                    "precio_ars": 87600.0,
                }
            ],
            "pesos": {
                "letras": [
                    {
                        "ticker": "S30E7",
                        "tem": 0.028,
                        "dias": 60,
                        "volumen": 2_000_000_000,
                        "real": 0.005,
                        "vence": "2027-01-30",
                        "precio": 142000.0,
                    }
                ]
            },
            "backtests": {"estrategias": [{"clave": "tendencia", "estado": "aprobada"}]},
        }
        cid = int(repo.guardar_corrida(datos, []))
        cartera_repo.agregar_tenencia(
            repo.conexion,
            fecha="2026-12-16",
            broker="balanz",
            ticker="SPY",
            tipo="cedear",
            cantidad=5.0,
            moneda="ARS",
            origen="manual",
            precio_promedio=20000.0,
        )
        return cid
    finally:
        repo.cerrar()


def test_aprobar_decision_con_resultado_coincidente_persiste_y_audita(entorno_aprobaciones) -> None:
    cid = _sembrar_corrida(entorno_aprobaciones["bd"])
    c = entorno_aprobaciones["cliente"]
    cab = entorno_aprobaciones["cab"]

    ctx = c.get(f"/api/v1/decidir/contexto?corrida_id={cid}", headers=cab).json()
    entrada = {
        "aporte_ars": "2500000.00",
        "horizonte": "largo",
        "modo": "rebalanceo_compra",
        "ajustes": [{"objetivo": "bonos_usd", "delta_pp": 3.0, "motivo": "Cobertura", "grupo": ""}],
        "propuestas_aplicadas": [],
        "broker": "balanz",
        "plan_broker": "estandar",
    }
    coincide, oficial = evaluar_y_comparar_aprobacion(ctx, (), entrada, {"compras": []})
    assert not coincide

    res_cli = {
        "compras": oficial["compras"]["compras"],
        "liquidez": oficial["compras"]["liquidez"],
        "pesos_por_clase": oficial["pesos_por_clase"],
        "filas": oficial["filas"],
    }
    r = c.post(
        "/api/v1/decidir/aprobaciones",
        json={
            "corrida_id": cid,
            "huella_contexto": ctx["huella"],
            "entrada": entrada,
            "resultado_cliente": res_cli,
        },
        headers=cab,
    )
    assert r.status_code == 201
    body = r.json()
    assert body["coincide"] is True
    assert body["corrida_id"] == cid
    # Sin planes generados para esa corrida, la aprobación vale igual y dice por qué no se sigue ningún plan.
    assert body["plan_seguido_id"] is None
    assert body["plan_seguido_motivo"]

    repo = RepositorioSQLite.abrir(entorno_aprobaciones["bd"])
    try:
        ult = aprobaciones_repo.ultima_aprobacion(repo.conexion, cid)
        assert ult is not None
        assert ult["aprobacion_id"] == body["aprobacion_id"]
        assert repo.aporte_del_mes("2026-12") == pytest.approx(2500000.0)
    finally:
        repo.cerrar()


def test_aprobar_decision_con_discrepancia_responde_409_con_resultado_oficial(entorno_aprobaciones) -> None:
    cid = _sembrar_corrida(entorno_aprobaciones["bd"])
    c = entorno_aprobaciones["cliente"]
    cab = entorno_aprobaciones["cab"]

    ctx = c.get(f"/api/v1/decidir/contexto?corrida_id={cid}", headers=cab).json()
    entrada = {
        "aporte_ars": "2500000.00",
        "horizonte": "largo",
        "modo": "aislado",
        "ajustes": [],
        "broker": None,
        "plan_broker": "estandar",
    }
    _, oficial = evaluar_y_comparar_aprobacion(ctx, (), entrada, {"compras": []})
    compras_alteradas = [dict(x) for x in oficial["compras"]["compras"]]
    compras_alteradas[0]["monto"] = str(Decimal(compras_alteradas[0]["monto"]) + Decimal("25.00"))

    r = c.post(
        "/api/v1/decidir/aprobaciones",
        json={
            "corrida_id": cid,
            "huella_contexto": ctx["huella"],
            "entrada": entrada,
            "resultado_cliente": {"compras": compras_alteradas},
        },
        headers=cab,
    )
    assert r.status_code == 409
    body = r.json()
    assert body["codigo"] == "resultado_distinto"
    assert "resultado" in body
    assert body["resultado"]["compras"]["compras"] == oficial["compras"]["compras"]


def test_aprobar_decision_con_huella_vieja_responde_409_contexto_viejo(entorno_aprobaciones) -> None:
    cid = _sembrar_corrida(entorno_aprobaciones["bd"])
    c = entorno_aprobaciones["cliente"]
    cab = entorno_aprobaciones["cab"]

    r = c.post(
        "/api/v1/decidir/aprobaciones",
        json={
            "corrida_id": cid,
            "huella_contexto": "huella-obsoleta",
            "entrada": {"aporte_ars": "1000000"},
            "resultado_cliente": {"compras": []},
        },
        headers=cab,
    )
    assert r.status_code == 409
    assert r.json()["codigo"] == "contexto_viejo"
