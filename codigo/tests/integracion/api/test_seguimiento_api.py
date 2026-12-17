"""Pruebas de seguimiento real de recomendaciones a 1/3/6/12 meses con flujos y faltantes (`v4` §4.3)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

from fastapi.testclient import TestClient
from inversor.adaptadores.base import RepositorioSQLite
from inversor.api.app import crear_app
from inversor.aplicacion.seguimiento import evaluar_pendientes
from inversor.nucleo import rutas


def test_evaluar_pendientes_con_cupones_y_faltantes_y_endpoint(tmp_path: Path, monkeypatch) -> None:
    datos_dir = tmp_path / "datos"
    informes_dir = tmp_path / "informes"
    datos_dir.mkdir(parents=True, exist_ok=True)
    informes_dir.mkdir(parents=True, exist_ok=True)
    db_path = datos_dir / "inversor.db"

    monkeypatch.setattr(rutas, "DATOS", datos_dir)
    monkeypatch.setattr(rutas, "INFORMES", informes_dir)
    monkeypatch.setenv("INVERSOR_DATOS", str(datos_dir))
    monkeypatch.setenv("INVERSOR_INFORMES", str(informes_dir))

    repo = RepositorioSQLite.abrir(db_path)
    try:
        # Series desde 2026-06-01 hasta 2026-12-10
        fechas = (
            date(2026, 6, 1),
            date(2026, 7, 1),
            date(2026, 9, 1),
            date(2026, 12, 1),
        )
        repo.guardar_serie("px:SPY", [(f, 500.0 + i * 15.0) for i, f in enumerate(fechas)], "Yahoo")
        repo.guardar_serie("px:VEA", [(f, 50.0 + i * 1.0) for i, f in enumerate(fechas)], "Yahoo")
        repo.guardar_serie("px:QQQ", [(f, 450.0 + i * 12.0) for i, f in enumerate(fechas)], "Yahoo")
        repo.guardar_serie("px:XLE", [(f, 90.0 + i * 2.0) for i, f in enumerate(fechas)], "Yahoo")
        repo.guardar_serie("px:GLD", [(f, 220.0 + i * 5.0) for i, f in enumerate(fechas)], "Yahoo")
        # Bono GD30 paga cupón/amortización el 2026-07-09
        repo.guardar_serie(
            "bono:GD30", [(date(2026, 6, 1), 60.0), (date(2026, 7, 1), 61.0), (date(2026, 9, 1), 58.0)], "data912"
        )
        repo.guardar_serie("dolar:ccl", [(f, 1500.0) for f in fechas], "ArgentinaDatos")
        repo.guardar_serie("bcra:badlar", [(f, 32.0) for f in fechas], "BCRA")

        # Corrida #1 aprobada (completa)
        cid1 = repo.guardar_corrida(
            {"fecha": "2026-06-01", "estado": "ok"},
            [
                ("SPY", "mercado_amplio", 0.5, 500.0, "USD", 1500.0),
                ("GD30", "bonos_usd", 0.5, 60.0, "USD", 1500.0),
            ],
        )
        repo.aprobar(cid1)

        # Corrida #2 aprobada con ticker sin serie de precios -> rend_recomendada None + procedencia
        cid2 = repo.guardar_corrida(
            {"fecha": "2026-06-01", "estado": "ok"},
            [("TICKER_SIN_PRECIO", "mercado_amplio", 1.0, 100.0, "USD", 1500.0)],
        )
        repo.aprobar(cid2)

        guardados = evaluar_pendientes(repo, hoy=date(2026, 9, 5))
        # A 2026-09-05 vencen horizontes 1m y 3m para ambas corridas
        assert len(guardados) == 4
        h3_c1 = next(x for x in guardados if x["corrida_id"] == cid1 and x["horizonte_meses"] == 3)
        assert h3_c1["incluye_flujos"] is True
        # GD30 cobró amortización+cupón del 2026-07-09 (> 0.03 de retorno adicional vs precio solo)
        assert Decimal(h3_c1["rend_recomendada"]) > Decimal("0.05")
        assert any(p.get("flujos_usd", 0) > 0 for p in h3_c1["procedencia"] if p.get("ticker") == "GD30")

        h3_c2 = next(x for x in guardados if x["corrida_id"] == cid2 and x["horizonte_meses"] == 3)
        assert h3_c2["rend_recomendada"] is None
        assert any("falta precio de TICKER_SIN_PRECIO" in str(p.get("motivo", "")) for p in h3_c2["procedencia"])
    finally:
        repo.cerrar()

    app = crear_app(puerto=8775, abrir_repo=lambda: RepositorioSQLite.abrir(db_path))
    cl = TestClient(app, base_url="http://127.0.0.1:8775")
    cab = {
        "Host": "127.0.0.1:8775",
        "Origin": "http://127.0.0.1:8775",
        "Sec-Fetch-Site": "same-origin",
        "X-Inversor": "1",
    }
    assert (
        cl.post("/api/v1/sesion", json={"k": app.state.inversor.sesion.secreto_inicial}, headers=cab).status_code == 204
    )

    r = cl.get("/api/v1/seguimiento?horizonte=3", headers=cab)
    assert r.status_code == 200
    body = r.json()
    assert body["horizonte"] == 3
    assert len(body["filas"]) == 2
    assert body["resumen"]["total"] == 1
    assert body["resumen"]["ganadas_vs_fija"] in (0, 1)

    r_est = cl.get("/api/v1/estrategias", headers=cab)
    assert r_est.status_code == 200
