"""Pruebas de integración de `GET /api/v1/decidir/contexto` (`v4` §5.2)."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from inversor.adaptadores.base import RepositorioSQLite, cartera_repo
from inversor.api.app import crear_app
from inversor.nucleo import rutas


@pytest.fixture()
def entorno_contexto(tmp_path: Path):
    datos_dir = tmp_path / "datos"
    datos_dir.mkdir(parents=True, exist_ok=True)
    bd = datos_dir / "inversor.db"
    RepositorioSQLite.abrir(bd).cerrar()

    ant_datos = rutas.DATOS
    rutas.DATOS = datos_dir
    try:
        app = crear_app(puerto=8772, abrir_repo=lambda: RepositorioSQLite.abrir(bd))
        cliente = TestClient(app, base_url="http://127.0.0.1:8772")
        cab = {
            "Host": "127.0.0.1:8772",
            "Origin": "http://127.0.0.1:8772",
            "Sec-Fetch-Site": "same-origin",
            "X-Inversor": "1",
        }
        ses = cliente.post("/api/v1/sesion", json={"k": app.state.inversor.sesion.secreto_inicial}, headers=cab)
        assert ses.status_code == 204
        yield {"cliente": cliente, "cab": cab, "bd": bd}
    finally:
        rutas.DATOS = ant_datos


def _sembrar_corrida_y_paquete(bd: Path) -> int:
    repo = RepositorioSQLite.abrir(bd)
    try:
        datos = {
            "version": "4.0.0",
            "fecha": "2026-12-16",
            "estado": "completa",
            "ccl": 1450.0,
            "renta_variable": [
                {"ticker": "SPY", "cedear": 20340.0, "tendencia": True},
                {"ticker": "QQQ", "cedear": 55525.0, "tendencia": True},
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
            "series": {"SPY": [["2026-12-15", 500.0], ["2026-12-16", 505.0]]},
        }
        cid = int(repo.guardar_corrida(datos, []))
        lim = {
            "max_clase": {
                "mercado_amplio": 40.0,
                "tecnologia_ia": 20.0,
                "energia": 20.0,
                "refugio": 20.0,
                "cripto": 0.0,
                "acciones_ar": 0.0,
                "bonos_usd": 40.0,
                "pesos": 30.0,
                "dolares": 100.0,
                "liquidez": 100.0,
            },
            "renta_variable": 60.0,
            "argentina": 55.0,
            "tesoro": 40.0,
            "liquidez_minima": 5.0,
        }
        esc = {"R": [[0.01] * 10, [-0.02] * 10], "p": [0.6, 0.4], "nombres": ["Suba", "Baja"]}
        paquete = {
            "estado": "ok",
            "huella": "paq-test-1234",
            "version_motor": "1.0",
            "robustez": 0.005,
            "escenarios": {"6": esc, "12": esc},
            "limites": {"largo": {"12": lim}, "moderado": {"6": lim}, "alto": {"6": lim}},
            "frontera": {
                "moderado": {"6": [[[20, 10, 5, 5, 0, 0, 30, 15, 0, 15], 0.04, 0.06]]},
                "alto": {"6": [[[20, 10, 5, 5, 0, 0, 30, 15, 0, 15], 0.05, 0.09]]},
            },
            "topes": {"moderado": {"6": {"defecto": 0.06}}, "alto": {"6": {"defecto": 0.11}}},
        }
        repo.guardar_paquete(cid, paquete)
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


def test_contexto_decision_sin_corrida_responde_404(entorno_contexto) -> None:
    r = entorno_contexto["cliente"].get("/api/v1/decidir/contexto", headers=entorno_contexto["cab"])
    assert r.status_code == 404
    assert r.json()["codigo"] == "no_encontrado"


def test_contexto_decision_devuelve_huella_y_datos_para_motor(entorno_contexto) -> None:
    cid = _sembrar_corrida_y_paquete(entorno_contexto["bd"])
    c = entorno_contexto["cliente"]
    cab = entorno_contexto["cab"]

    r1 = c.get("/api/v1/decidir/contexto", headers=cab)
    r2 = c.get(f"/api/v1/decidir/contexto?corrida_id={cid}", headers=cab)
    assert r1.status_code == 200
    assert r2.status_code == 200
    d1, d2 = r1.json(), r2.json()
    assert d1["huella"] == d2["huella"]
    assert len(d1["huella"]) == 16
    assert d1["corrida_id"] == cid
    assert d1["precios"]["SPY"] == 20340.0
    assert d1["precios"]["GD29"] == pytest.approx(876.0)
    assert d1["precios"]["S30E7"] == pytest.approx(1420.0)
    # una entrada por clave real que el paquete tiene (este paquete mínimo solo trae los 12 y los 6 meses)
    assert set(d1["planes"].keys()) == {"largo", "moderado_6", "alto_6"}
    assert {k: v["meses"] for k, v in d1["planes"].items()} == {"largo": 12, "moderado_6": 6, "alto_6": 6}
    for entrada in d1["planes"].values():
        # el paquete mínimo no trae lo necesario para elegir el reparto: no se inventa uno ni se cae a la estrategia
        assert entrada["justificado"] is False
        assert entrada["motivo"]
        assert entrada["pesos_clase"] is None
        assert entrada["procedencia"]["plazo_meses"] == entrada["meses"]
    assert len(d1["tenencias_valuadas"]["items"]) == 1
    assert d1["etiquetas_version"] == 2
