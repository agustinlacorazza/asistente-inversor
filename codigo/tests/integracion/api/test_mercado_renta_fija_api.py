"""Pruebas de integración de `/api/v1/mercado/{instrumentos,instrumentos/*/flujos,verificaciones}` (`v4` §4.1)."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from inversor.adaptadores.base import RepositorioSQLite
from inversor.api.app import crear_app
from inversor.nucleo import rutas


def test_mercado_instrumentos_flujos_y_verificaciones(tmp_path: Path, monkeypatch) -> None:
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
        repo.guardar_foto("arg_bonds", {"AL30D": {"c": 65.0, "v": 1500.0}, "GD30D": {"c": 68.0, "v": 1900.0}})
        repo.guardar_foto(
            "letras",
            {
                "letras": [
                    {
                        "ticker": "S30E7",
                        "fechaVencimiento": "2027-01-30",
                        "temPorcentaje": 3.1,
                        "teaPorcentaje": 44.2,
                        "tnaPorcentaje": 37.5,
                        "volumenEfectivoArs": 5000000,
                    }
                ]
            },
        )
        repo.guardar_foto("arg_notes", {"S30E7": {"c": 115.2, "v": 5000000.0}})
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

    r_list = cl.get("/api/v1/mercado/instrumentos", headers=cab)
    assert r_list.status_code == 200
    body = r_list.json()
    tickers = {it["ticker"]: it for it in body["items"]}
    assert tickers["AL30"]["estado"] == "analizado"
    assert tickers["AL30"]["tir"] is not None
    # Instrumentos ampliados sin prospecto no pueden inventar flujos -> sin_cronograma
    assert tickers["TX26"]["estado"] == "sin_cronograma"
    assert tickers["TX26"]["aviso"] == "Sin análisis: falta el cronograma"
    assert "TX26" in body["pendientes_cronograma"]

    r_cer = cl.get("/api/v1/mercado/instrumentos?tipo=bono_cer", headers=cab)
    assert r_cer.status_code == 200
    assert all(it["tipo"] == "bono_cer" for it in r_cer.json()["items"])

    r_fl = cl.get("/api/v1/mercado/instrumentos/AL30/flujos", headers=cab)
    assert r_fl.status_code == 200
    assert r_fl.json()["estado"] == "analizado"
    assert len(r_fl.json()["flujos"]) > 0
    assert r_fl.json()["flujos"][0]["procedencia"]["fuente"]

    r_fl_sc = cl.get("/api/v1/mercado/instrumentos/TX26/flujos", headers=cab)
    assert r_fl_sc.status_code == 200
    assert r_fl_sc.json()["estado"] == "sin_cronograma"
    assert r_fl_sc.json()["flujos"] == []

    r_ver = cl.get("/api/v1/mercado/verificaciones", headers=cab)
    assert r_ver.status_code == 200
    assert any(p["ticker"] == "TX26" for p in r_ver.json()["pendientes"])
