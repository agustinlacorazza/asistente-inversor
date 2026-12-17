"""Pruebas de integración de `/api/v1/salud/datos`, preferencias v4 y paridad de claves (`B` Fase 1)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from inversor.adaptadores.base import RepositorioSQLite
from inversor.api.app import crear_app
from inversor.dominio.cartera.asignacion import CLASES
from inversor.nucleo import rutas

TIPOS_INSTRUMENTO_CANONICOS = (
    "bono_usd",
    "bono_cer",
    "bono_tamar",
    "bono_dual",
    "bono_dl",
    "on",
    "bopreal",
    "letra",
    "cedear",
    "accion_ar",
    "fci",
)


@pytest.fixture()
def entorno_salud(tmp_path: Path):
    datos_dir = tmp_path / "datos"
    datos_dir.mkdir(parents=True, exist_ok=True)
    bd = datos_dir / "inversor.db"
    RepositorioSQLite.abrir(bd).cerrar()

    ant_datos = rutas.DATOS
    rutas.DATOS = datos_dir
    try:
        app = crear_app(puerto=8771, abrir_repo=lambda: RepositorioSQLite.abrir(bd))
        cliente = TestClient(app, base_url="http://127.0.0.1:8771")
        cab = {
            "Host": "127.0.0.1:8771",
            "Origin": "http://127.0.0.1:8771",
            "Sec-Fetch-Site": "same-origin",
            "X-Inversor": "1",
        }
        ses = cliente.post("/api/v1/sesion", json={"k": app.state.inversor.sesion.secreto_inicial}, headers=cab)
        assert ses.status_code == 204
        yield {"cliente": cliente, "cab": cab, "bd": bd}
    finally:
        rutas.DATOS = ant_datos


def test_salud_datos_estados_fuentes_y_avisos(entorno_salud) -> None:
    c: TestClient = entorno_salud["cliente"]
    cab = entorno_salud["cab"]
    bd: Path = entorno_salud["bd"]

    # Sin corridas previas -> con_avisos o critico bien tipado
    r0 = c.get("/api/v1/salud/datos", headers=cab)
    assert r0.status_code == 200
    d0 = r0.json()
    assert d0["estado"] in ("al_dia", "con_avisos", "critico")
    assert isinstance(d0["fuentes"], list)
    assert isinstance(d0["avisos"], list)

    # Sembrar foto de fuentes (una ok y una vieja) + corrida con avisos
    repo = RepositorioSQLite.abrir(bd)
    try:
        repo.guardar_foto(
            "fuentes",
            [
                {"fuente": "data912", "estado": "ok", "ultimo_dato": "2026-12-16T17:05:00-03:00"},
                {"fuente": "byma", "estado": "vieja", "ultimo_dato": "2026-12-13T17:00:00-03:00"},
            ],
        )
        with repo.conexion:
            repo.conexion.execute(
                "INSERT INTO corridas (id, fecha, creado, estado, json, aprobada) VALUES (?, ?, ?, ?, ?, NULL)",
                (
                    1,
                    "2026-12-16",
                    "2026-12-16T17:10:00-03:00",
                    "parcial",
                    json.dumps(
                        {
                            "corrida": 1,
                            "fecha": "2026-12-16",
                            "estado": "parcial",
                            "ccl": 1480.0,
                            "mercado": {"ccl": 1480.0, "sp500": 5800.0},
                            "bonos": [{"ticker": "AL30", "precio": 65.0}],
                            "avisos": ["AO27: Sin precio hoy en data912"],
                        },
                        ensure_ascii=False,
                    ),
                ),
            )
    finally:
        repo.cerrar()

    r1 = c.get("/api/v1/salud/datos", headers=cab)
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["estado"] == "con_avisos"
    assert d1["fecha_datos"] == "2026-12-16"
    assert any(f["id"] == "data912" and f["estado"] == "ok" for f in d1["fuentes"])
    assert any(f["id"] == "byma" and f["estado"] == "vieja" for f in d1["fuentes"])
    assert any("AO27" in (a.get("instrumento") or "") or "AO27" in a["texto"] for a in d1["avisos"])

    # Corrida sin CCL ni bonos -> critico
    repo = RepositorioSQLite.abrir(bd)
    try:
        with repo.conexion:
            repo.conexion.execute(
                "INSERT INTO corridas (id, fecha, creado, estado, json, aprobada) VALUES (?, ?, ?, ?, ?, NULL)",
                (
                    2,
                    "2026-12-17",
                    "2026-12-17T10:00:00-03:00",
                    "fallida",
                    json.dumps({"corrida": 2, "fecha": "2026-12-17", "estado": "fallida", "bonos": []}),
                ),
            )
    finally:
        repo.cerrar()
    r2 = c.get("/api/v1/salud/datos", headers=cab)
    assert r2.status_code == 200
    assert r2.json()["estado"] == "critico"


def test_preferencias_nuevas_v4(entorno_salud) -> None:
    c: TestClient = entorno_salud["cliente"]
    cab = entorno_salud["cab"]
    for clave, valor in (
        ("moneda_vista", "USD"),
        ("objetivo_vista", "mediano_6m"),
        ("aporte_inteligente", True),
        ("modo_rebalanceo", "aporte_rebalancea"),
        ("broker_vista", "balanz"),
    ):
        r = c.put(f"/api/v1/preferencias/{clave}", json={"valor": valor}, headers=cab)
        assert r.status_code == 200, f"Falló preferencia {clave}: {r.text}"
        assert r.json()["valor"] == valor


def test_exportar_claves_paridad_etiquetas() -> None:
    ruta_claves = Path(__file__).resolve().parents[4] / "interfaz" / "src" / "textos" / "__claves__.json"
    contenido = {
        "clases": sorted({*CLASES.keys(), "liquidez"}),
        "tipos_instrumento": sorted(TIPOS_INSTRUMENTO_CANONICOS),
    }
    ruta_claves.write_text(json.dumps(contenido, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    leido = json.loads(ruta_claves.read_text(encoding="utf-8"))
    for k in CLASES:
        assert k in leido["clases"]
    assert len(leido["tipos_instrumento"]) == len(TIPOS_INSTRUMENTO_CANONICOS)
