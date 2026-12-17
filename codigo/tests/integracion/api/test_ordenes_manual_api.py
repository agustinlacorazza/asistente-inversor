"""Pruebas de integración del checklist manual de órdenes (`v4` Fase 6, sin PPI)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from inversor.adaptadores.base import RepositorioSQLite, aprobaciones_repo, cartera_repo
from inversor.api.app import crear_app
from inversor.config.carga import config as cargar_cfg
from inversor.nucleo import rutas


@pytest.fixture()
def entorno_ordenes(tmp_path: Path):
    datos_dir = tmp_path / "datos"
    datos_dir.mkdir(parents=True, exist_ok=True)
    bd = datos_dir / "inversor.db"
    RepositorioSQLite.abrir(bd).cerrar()

    ant_datos = rutas.DATOS
    rutas.DATOS = datos_dir
    try:
        app = crear_app(puerto=8775, abrir_repo=lambda: RepositorioSQLite.abrir(bd))
        cliente = TestClient(app, base_url="http://127.0.0.1:8775")
        cab = {
            "Host": "127.0.0.1:8775",
            "Origin": "http://127.0.0.1:8775",
            "Sec-Fetch-Site": "same-origin",
            "X-Inversor": "1",
        }
        assert (
            cliente.post(
                "/api/v1/sesion", json={"k": app.state.inversor.sesion.secreto_inicial}, headers=cab
            ).status_code
            == 204
        )
        yield {"cliente": cliente, "cab": cab, "bd": bd, "datos_dir": datos_dir}
    finally:
        rutas.DATOS = ant_datos


def _sembrar_aprobacion(bd: Path) -> int:
    repo = RepositorioSQLite.abrir(bd)
    try:
        datos = {
            "version": "4.0.0",
            "fecha": "2026-12-17",
            "estado": "completa",
            "ccl": 1450.0,
            "renta_variable": [{"ticker": "SPY", "cedear": 20000.0, "tendencia": True}],
            "bonos": [{"ticker": "GD29", "tir": 0.12, "duracion": 1.5, "ley": "ny", "precio_ars": 85000.0}],
            "pesos": {"letras": []},
        }
        cid = int(repo.guardar_corrida(datos, []))
        aprob = aprobaciones_repo.guardar_aprobacion(
            repo.conexion,
            cid,
            "h_demo",
            {"aporte_ars": "200000.00", "broker": "otro", "horizonte": "largo", "modo": "aislado"},
            {
                "compras": [
                    {
                        "ticker": "SPY",
                        "lado": "compra",
                        "clase": "mercado_amplio",
                        "cantidad": 5,
                        "precio": "20000.00",
                        "monto": "100000.00",
                        "costo_estimado": None,
                        "nota": "",
                    },
                    {
                        "ticker": "GD29",
                        "lado": "compra",
                        "clase": "bonos_usd",
                        "cantidad": 10,
                        "precio": "850.00",
                        "monto": "8500.00",
                        "costo_estimado": "85.00",
                        "nota": "",
                    },
                ],
                "liquidez": "91500.00",
            },
            True,
        )
        return int(aprob["aprobacion_id"])
    finally:
        repo.cerrar()


def test_ppi_rechazado_con_403_y_manual_sin_topes_con_409(entorno_ordenes) -> None:
    cl = entorno_ordenes["cliente"]
    cab = entorno_ordenes["cab"]
    aprob_id = _sembrar_aprobacion(entorno_ordenes["bd"])

    # Entorno PPI prohibido en Fase 6 -> 403
    for ent in ("ppi_prueba", "ppi_real"):
        r_ppi = cl.post(
            "/api/v1/ordenes/lotes",
            json={"aprobacion_id": aprob_id, "broker": "ppi", "entorno": ent},
            headers=cab,
        )
        assert r_ppi.status_code == 403
        assert r_ppi.json()["codigo"] == "ordenes_apagadas"

    # Lote manual válido
    r_lote = cl.post(
        "/api/v1/ordenes/lotes",
        json={"aprobacion_id": aprob_id, "broker": "otro", "entorno": "manual"},
        headers=cab,
    )
    assert r_lote.status_code == 201
    lote = r_lote.json()
    assert lote["entorno"] == "manual"
    assert len(lote["ordenes"]) == 2
    spy_ord = next(o for o in lote["ordenes"] if o["ticker"] == "SPY")
    assert spy_ord["estado"] == "borrador"
    # Comisión sin dato: None (nunca "0")
    assert spy_ord["costo_estimado"] is None

    # Editar precio límite dentro y fuera de tolerancia (por defecto 2% mientras sea borrador)
    r_bad_px = cl.patch(
        f"/api/v1/ordenes/{spy_ord['id']}",
        json={"precio_limite": "25000.00"},
        headers=cab,
    )
    assert r_bad_px.status_code == 422

    r_ok_px = cl.patch(
        f"/api/v1/ordenes/{spy_ord['id']}",
        json={"precio_limite": "20100.00"},
        headers=cab,
    )
    assert r_ok_px.status_code == 200
    assert r_ok_px.json()["precio_limite"] == "20100.00"

    # Sin limites_ordenes en el perfil -> confirmar ejecución manual da 409
    r_sin_topes = cl.post(
        f"/api/v1/ordenes/{spy_ord['id']}/ejecucion-manual",
        json={"cantidad": 5, "precio": "20050.00"},
        headers=cab,
    )
    assert r_sin_topes.status_code == 409


def test_ejecucion_manual_actualiza_tenencias_y_cancelacion_no_borra(entorno_ordenes) -> None:
    cl = entorno_ordenes["cliente"]
    cab = entorno_ordenes["cab"]
    aprob_id = _sembrar_aprobacion(entorno_ordenes["bd"])

    perfil_base = cargar_cfg("perfil")
    perfil_base["es_ejemplo"] = False
    perfil_base["limites_ordenes"] = {
        "max_por_orden_ars": 500_000,
        "max_mensual_ars": 2_000_000,
        "tolerancia_max_pct": 5.0,
    }
    (entorno_ordenes["datos_dir"] / "perfil_usuario.json").write_text(
        json.dumps(perfil_base, ensure_ascii=False),
        encoding="utf-8",
    )

    r_lote = cl.post(
        "/api/v1/ordenes/lotes",
        json={"aprobacion_id": aprob_id, "broker": "balanz", "entorno": "manual"},
        headers=cab,
    )
    assert r_lote.status_code == 201
    lote = r_lote.json()
    spy_ord = next(o for o in lote["ordenes"] if o["ticker"] == "SPY")

    r_ej = cl.post(
        f"/api/v1/ordenes/{spy_ord['id']}/ejecucion-manual",
        json={"cantidad": 5, "precio": "20050.00"},
        headers=cab,
    )
    assert r_ej.status_code == 200
    assert r_ej.json()["estado"] == "ejecutada_manual"

    repo = RepositorioSQLite.abrir(entorno_ordenes["bd"])
    try:
        tens = cartera_repo.listar_tenencias(repo.conexion)
        assert any(t["ticker"] == "SPY" and t["origen"] == "orden_manual" and t["cantidad"] == 5.0 for t in tens)
        ops_antes = repo.conexion.execute("SELECT COUNT(*) FROM operaciones").fetchone()[0]
        evs_antes = repo.conexion.execute(
            "SELECT COUNT(*) FROM eventos_orden WHERE orden_id=?", (spy_ord["id"],)
        ).fetchone()[0]
        assert ops_antes == 1
        assert evs_antes >= 2
    finally:
        repo.cerrar()

    # Cancelación ("Deshacer"): nunca borra filas, agrega evento cancelada e inversa
    r_can = cl.post(f"/api/v1/ordenes/{spy_ord['id']}/cancelacion", json={"motivo": "Error de carga"}, headers=cab)
    assert r_can.status_code == 200
    assert r_can.json()["estado"] == "cancelada"

    repo = RepositorioSQLite.abrir(entorno_ordenes["bd"])
    try:
        ops_desp = repo.conexion.execute("SELECT COUNT(*) FROM operaciones").fetchone()[0]
        ord_tot = repo.conexion.execute("SELECT COUNT(*) FROM ordenes_v4").fetchone()[0]
        assert ops_desp == 2
        assert ord_tot == 2
    finally:
        repo.cerrar()
