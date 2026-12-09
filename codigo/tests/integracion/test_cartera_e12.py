"""Pruebas de migración 10, repositorio de tenencias y rebalanceo por flujo (`12` E12)."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from pathlib import Path
from unittest import mock

from inversor.adaptadores.base import RepositorioSQLite, cartera_repo, conexion, migraciones
from inversor.api import servidor
from inversor.dominio.cartera import (
    calcular_resultados_recomendaciones,
    rebalancear_con_flujo,
    valuar_tenencias,
)
from inversor.nucleo import rutas

from tests import base_de_prueba
from tests.seguridad._helpers_api import canjear_sesion, pedir_http


def test_migracion_9_a_10_sobre_base_con_datos(tmp_path: Path):
    """Migra una base con datos previos de la versión 9 a la 10 preservando todo."""
    db_path = tmp_path / "m9.db"
    m_hasta_9 = [m for m in migraciones.MIGRACIONES if m[0] <= 9]
    with mock.patch.object(conexion, "MIGRACIONES", m_hasta_9):
        base9 = conexion.abrir(db_path)
        assert migraciones.version(base9) == 9
        base9.execute(
            """
            INSERT INTO tenencias (fecha, broker, ticker, tipo, cantidad, moneda, origen, creado)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            ("2026-12-01", "balanz", "SPY", "cedear", 5.0, "ARS", "manual", "2026-12-01T10:00:00Z"),
        )
        base9.commit()
        base9.close()

    with mock.patch.object(conexion, "MIGRACIONES", [m for m in migraciones.MIGRACIONES if m[0] <= 10]):
        base10 = conexion.abrir(db_path)
    try:
        assert migraciones.version(base10) == 10
        cols = {row[1] for row in base10.execute("PRAGMA table_info(tenencias)").fetchall()}
        assert {"importacion_id", "fila_origen", "precio_promedio"}.issubset(cols)
        filas = cartera_repo.listar_tenencias(base10)
        assert len(filas) == 1
        assert filas[0]["ticker"] == "SPY"

        mapeo = cartera_repo.guardar_mapeo(
            base10,
            nombre="Balanz CSV",
            broker="balanz",
            columnas={"ticker": "Especie", "cantidad": "Cantidad", "moneda": "Moneda"},
        )
        imp_id = cartera_repo.registrar_importacion(
            base10,
            archivo_huella="sha256-sintetica",
            filas=1,
            mapeo_id=mapeo["id"],
        )
        nuevo = cartera_repo.agregar_tenencia(
            base10,
            fecha="2026-12-08",
            broker="balanz",
            ticker="AL30",
            tipo="bonos_usd",
            cantidad=100.0,
            moneda="ARS",
            origen="csv",
            precio_promedio="850",
            importacion_id=imp_id,
            fila_origen=2,
        )
        assert nuevo["importacion_id"] == imp_id
        assert len(cartera_repo.listar_mapeos(base10)) == 1
        assert len(cartera_repo.ultimas_tenencias_importaciones(base10)) == 1
        assert cartera_repo.eliminar_tenencia(base10, nuevo["id"]) is True
    finally:
        base10.close()


def test_valuacion_fuera_de_universo_rebalanceo_y_resultados(tmp_path: Path):
    tenencias = [
        {"id": 1, "fecha": "2026-12-08", "broker": "balanz", "ticker": "SPY", "cantidad": 10, "moneda": "ARS"},
        {
            "id": 2,
            "fecha": "2026-12-08",
            "broker": "balanz",
            "ticker": "XYZ_RARO",
            "cantidad": 20,
            "moneda": "ARS",
            "precio_promedio": "500",
        },
    ]
    precios = {"SPY": (Decimal("30000"), "2026-12-08", "yahoo")}
    ticker_a_clase = {"SPY": "mercado_amplio", "AL30": "bonos_usd"}
    objetivos = {"mercado_amplio": Decimal("0.5"), "bonos_usd": Decimal("0.5")}

    posiciones, desvios, total_ars, total_usd = valuar_tenencias(
        tenencias, precios, ticker_a_clase, objetivos, Decimal("1500")
    )
    assert posiciones[0].en_universo is True
    assert posiciones[1].en_universo is False
    assert posiciones[1].motivo_sd is not None
    # Solo el universo entra en los pesos objetivos
    assert total_ars == Decimal("300000.00")
    assert total_usd == Decimal("200.00")
    desv_spy = next(d for d in desvios if d.clase == "mercado_amplio")
    assert desv_spy.peso_actual_pct == Decimal("100.00")
    assert desv_spy.desvio_pp == Decimal("50.00")

    reb = rebalancear_con_flujo(
        {"mercado_amplio": Decimal("200"), "bonos_usd": Decimal("0")},
        objetivos,
        Decimal("100"),
        Decimal("1500"),
        permitir_ventas=False,
    )
    r_spy = next(r for r in reb if r.clase == "mercado_amplio")
    r_bonos = next(r for r in reb if r.clase == "bonos_usd")
    assert r_spy.compra_usd == Decimal("0.00")
    assert r_bonos.compra_usd == Decimal("100.00")

    reb_v = rebalancear_con_flujo(
        {"mercado_amplio": Decimal("200"), "bonos_usd": Decimal("0")},
        objetivos,
        Decimal("100"),
        Decimal("1500"),
        permitir_ventas=True,
    )
    rv_spy = next(r for r in reb_v if r.clase == "mercado_amplio")
    assert rv_spy.venta_usd == Decimal("50.00")
    assert rv_spy.costo_venta_ars is not None and rv_spy.costo_venta_ars > Decimal("0")

    corridas = [
        {
            "id": 1,
            "fecha": "2026-06-01",
            "recomendacion": {"filas": [{"ticker": "SPY", "peso": 100.0}]},
        }
    ]
    series = {
        "SPY": [
            ("2026-06-01", 100.0),
            ("2026-07-01", 110.0),
            ("2026-09-01", 120.0),
            ("2026-12-01", 130.0),
        ]
    }
    res = calcular_resultados_recomendaciones(corridas, series, {"SPY": 1.0}, date(2026, 12, 8))
    assert res[0]["horizontes"]["1m"]["recomendado_pct"] == 10.0
    assert res[0]["horizontes"]["6m"]["recomendado_pct"] == 30.0
    assert res[0]["horizontes"]["12m"]["recomendado_pct"] is None
    repo = RepositorioSQLite.abrir(tmp_path / "r.db")
    try:
        assert json.loads(json.dumps(res))[0]["corrida_id"] == 1
    finally:
        repo.cerrar()


def _json(puerto: int, metodo: str, ruta: str, *, cookie: str, cuerpo: object = None):
    st, hdrs, raw = pedir_http(puerto, metodo, ruta, cookie=cookie, cuerpo=cuerpo)
    return st, hdrs, (json.loads(raw.decode("utf-8")) if raw else None)


def test_api_cartera_csv_manual_rebalanceo_y_resultados(tmp_path: Path):
    datos = tmp_path / "datos"
    informes = tmp_path / "informes"
    base = base_de_prueba.crear(datos / "inversor.db")
    base.execute(
        "INSERT OR REPLACE INTO series (serie, fecha, valor, fuente, ingestado) VALUES (?, ?, ?, ?, ?)",
        ("CCL", "2026-12-08", 1500.0, "dolarapi", "2026-12-08T00:00:00Z"),
    )
    base.execute(
        "INSERT OR REPLACE INTO series (serie, fecha, valor, fuente, ingestado) VALUES (?, ?, ?, ?, ?)",
        ("SPY", "2026-12-08", 30000.0, "yahoo", "2026-12-08T00:00:00Z"),
    )
    base.commit()
    base.close()

    csv_sintetico = (
        "Fecha;Especie;Cantidad;Moneda;PrecioPromedio;Titular\n"
        "2026-12-08;SPY;10;ARS;28000;Persona Oculta\n"
        "2026-12-08;RAROX;5;ARS;1000;Persona Oculta\n"
    )

    with mock.patch.object(rutas, "DATOS", datos), mock.patch.object(rutas, "INFORMES", informes):
        srv = servidor.servir(puerto=0, abrir_navegador=False)
        try:
            puerto = srv.server_address[1]
            cookie = canjear_sesion(puerto, srv.secreto_arranque)

            st, _, prev = _json(
                puerto,
                "POST",
                "/api/v1/cartera/importar/previsualizar",
                cookie=cookie,
                cuerpo={"contenido_csv": csv_sintetico, "broker_defecto": "balanz"},
            )
            assert st == 200
            assert "Titular" not in prev["cabeceras"]
            assert len(prev["filas_validas"]) == 2

            st, _, conf = _json(
                puerto,
                "POST",
                "/api/v1/cartera/importar/confirmar",
                cookie=cookie,
                cuerpo={
                    "contenido_csv": csv_sintetico,
                    "mapeo": prev["mapeo_sugerido"],
                    "broker_defecto": "balanz",
                    "guardar_mapeo_nombre": "Mapeo Balanz",
                },
            )
            assert st == 201
            assert conf["filas_importadas"] == 2
            assert conf["mapeo_id"] is not None

            st, _, cartera = _json(puerto, "GET", "/api/v1/cartera", cookie=cookie)
            assert st == 200
            assert float(cartera["total_ars"]) == 300000.0
            assert any(not p["en_universo"] for p in cartera["tenencias"])

            st, _, mapeos = _json(puerto, "GET", "/api/v1/cartera/mapeos", cookie=cookie)
            assert st == 200
            assert len(mapeos["items"]) == 1

            st, _, reb = _json(
                puerto,
                "POST",
                "/api/v1/cartera/rebalanceo",
                cookie=cookie,
                cuerpo={"aporte_ars": "300000", "permitir_ventas": False},
            )
            assert st == 200
            assert reb["permitir_ventas"] is False
            spy_reb = next(r for r in reb["rebalanceo"] if r["clase"] == "mercado_amplio")
            assert float(spy_reb["compra_usd"]) == 0.0

            st, _, alta = _json(
                puerto,
                "POST",
                "/api/v1/cartera/tenencias",
                cookie=cookie,
                cuerpo={
                    "fecha": "2026-12-08",
                    "broker": "cocos",
                    "ticker": "AL30",
                    "cantidad": 50,
                    "moneda": "ARS",
                    "precio_promedio": "900",
                },
            )
            assert st == 201
            tid = alta["id"]

            st, _, _ = _json(puerto, "DELETE", f"/api/v1/cartera/tenencias/{tid}", cookie=cookie)
            assert st == 204
        finally:
            srv.apagar()
