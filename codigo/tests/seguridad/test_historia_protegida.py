"""Pruebas de protección de la historia y disparadores SQLite (`09` T14, `16` D-07, D-08, §2.11)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from inversor.adaptadores.base import RepositorioSQLite
from inversor.nucleo.errores import Conflicto

from tests import base_de_prueba


def _crear_base_v6_con_datos(tmp_path: Path) -> sqlite3.Connection:
    db_path = tmp_path / "historia.db"
    conn = base_de_prueba.crear(db_path)
    repo = RepositorioSQLite(conn)
    conn.execute("INSERT INTO aportes (mes, monto_ars, creado) VALUES ('2026-12', 100000, '2026-12-01T10:00:00Z')")
    conn.execute("INSERT INTO perfiles (creado, json) VALUES ('2026-12-01T10:00:00Z', '{}')")
    conn.execute(
        "INSERT INTO operaciones (fecha, broker, ticker, operacion, cantidad, precio, moneda, comision, origen, "
        "corrida_id, creado) VALUES ('2026-12-01', 'cocos', 'SPY', 'compra', 1, 500, 'USD', 3, 'manual', 1, "
        "'2026-12-01T10:00:00Z')"
    )
    conn.execute(
        "INSERT INTO ordenes (creado, entorno, corrida_id, ticker, cantidad, precio, monto, external_id, "
        "presupuesto_json, respuesta_json, estado, actualizado) VALUES "
        "('2026-12-01T10:00:00Z', 'prueba', 1, 'SPY', 1, 500, 500, 'ext-1', '{}', '{}', 'pendiente', "
        "'2026-12-01T10:00:00Z')"
    )
    repo.guardar_corrida(
        {"fecha": "2026-12-08", "estado": "ok"},
        [("SPY", "mercado_amplio", 1.0, 500.0, "USD", 1200.0)],
    )
    corrida_id = repo.ultima_corrida()["corrida"]
    repo.guardar_paquete(corrida_id, {"huella": "h1", "version_motor": "3.0"})
    plan_id = repo.guardar_plan(
        corrida_id,
        {
            "fecha": "2026-12-08",
            "plan": "moderado",
            "horizonte": 3,
            "monto": 100000,
            "huella": "hp1",
            "version_motor": "3.0",
            "estado": "abierto",
        },
        "manual",
        [("SPY", "mercado_amplio", 1.0, 500.0, "USD", 1200.0)],
    )
    repo.guardar_resultado_plan(
        plan_id,
        {
            "fecha_cierre": "2027-03-08",
            "resultado_usd": 100.0,
            "esperado_usd": 98.0,
            "p10": 90.0,
            "p90": 110.0,
            "var": 92.0,
            "dentro_del_rango": 1,
            "supero_var": 0,
        },
    )
    repo.guardar_validacion(
        {
            "fecha": "2026-12-08",
            "version_motor": "3.0",
            "resultados": [{"horizonte": 3, "perfil": "moderado"}],
        }
    )
    repo.guardar_llamada_ia(corrida_id, "analista_mundo", {"ok": True}, 100, 50, 0.01)
    conn.execute(
        "INSERT INTO auditoria (momento, accion, objeto, detalle_json, hash_anterior, hash) "
        "VALUES ('2026-12-08T10:00:00Z', 'prueba', 'x', '{}', '0', 'h1')"
    )
    conn.execute(
        "INSERT INTO comisiones_persona (broker, plan, clase, campo, valor, desde, nota, creado) "
        "VALUES ('cocos', 'estandar', 'cedear', 'comision_pct', '0.5', '2026-12-08', 'test', '2026-12-08T10:00:00Z')"
    )
    conn.execute(
        "INSERT INTO analisis_ia (corrida_id, version, trabajo_id, proveedor, modelo, estado, creado) "
        "VALUES (?, 1, 't1', 'gemini', 'g-pro', 'en_curso', '2026-12-08T10:00:00Z')",
        (corrida_id,),
    )
    analisis_id = conn.execute("SELECT MAX(id) FROM analisis_ia").fetchone()[0]
    conn.execute(
        "INSERT INTO secciones_ia (analisis_id, seccion, intento, estado, contenido_json, creado) "
        "VALUES (?, 'resumen', 1, 'lista', '{}', '2026-12-08T10:00:00Z')",
        (analisis_id,),
    )
    conn.execute(
        "INSERT INTO elecciones_variante (corrida_id, variante, analisis_version, momento) "
        "VALUES (?, 'reglas', NULL, '2026-12-08T10:00:00Z')",
        (corrida_id,),
    )
    conn.commit()
    return conn


SENTENCIAS_DELETE = {
    "corridas": "DELETE FROM corridas",
    "recomendaciones": "DELETE FROM recomendaciones",
    "paquetes_plan": "DELETE FROM paquetes_plan",
    "planes": "DELETE FROM planes",
    "plan_posiciones": "DELETE FROM plan_posiciones",
    "plan_resultados": "DELETE FROM plan_resultados",
    "validaciones_plan": "DELETE FROM validaciones_plan",
    "aportes": "DELETE FROM aportes",
    "perfiles": "DELETE FROM perfiles",
    "operaciones": "DELETE FROM operaciones",
    "ordenes": "DELETE FROM ordenes",
    "auditoria": "DELETE FROM auditoria",
    "llamadas_ia": "DELETE FROM llamadas_ia",
    "comisiones_persona": "DELETE FROM comisiones_persona",
    "analisis_ia": "DELETE FROM analisis_ia",
    "secciones_ia": "DELETE FROM secciones_ia",
    "elecciones_variante": "DELETE FROM elecciones_variante",
}


@pytest.mark.parametrize("tabla", list(SENTENCIAS_DELETE))
def test_disparadores_impiden_borrar_tablas_historicas(tmp_path: Path, tabla: str):
    conn = _crear_base_v6_con_datos(tmp_path)
    try:
        with pytest.raises(sqlite3.DatabaseError):
            conn.execute(SENTENCIAS_DELETE[tabla])
    finally:
        conn.close()


def test_corridas_d07_d08_y_modificaciones_permitidas(tmp_path: Path):
    conn = _crear_base_v6_con_datos(tmp_path)
    repo = RepositorioSQLite(conn)
    try:
        corrida_id = repo.ultima_corrida()["corrida"]

        # D-07: modificar json de corrida ya guardada falla
        with pytest.raises(sqlite3.DatabaseError):
            conn.execute("UPDATE corridas SET json='{\"alterado\":1}' WHERE id=?", (corrida_id,))

        # D-07: guardar_corrida sigue funcionando (inserta '{}' y completa)
        nueva_id = repo.guardar_corrida(
            {"fecha": "2026-12-09", "estado": "ok"},
            [("SPY", "mercado_amplio", 1.0, 505.0, "USD", 1210.0)],
        )
        assert nueva_id > corrida_id

        # D-08: primera aprobación pasa; segunda dispara Conflicto / trigger
        assert repo.aprobar(corrida_id) is True
        with pytest.raises(Conflicto):
            repo.aprobar(corrida_id)
        with pytest.raises(sqlite3.DatabaseError):
            conn.execute("UPDATE corridas SET aprobada='2026-12-10T00:00:00Z' WHERE id=?", (corrida_id,))

        # planes: solo estado
        conn.execute("UPDATE planes SET estado='cerrado'")
        with pytest.raises(sqlite3.DatabaseError):
            conn.execute("UPDATE planes SET monto_ars=999")

        # analisis_ia: variante_json una vez; estado solo desde en_curso/parcial
        analisis_id = conn.execute("SELECT MAX(id) FROM analisis_ia").fetchone()[0]
        conn.execute("UPDATE analisis_ia SET variante_json='{\"ok\":1}' WHERE id=?", (analisis_id,))
        with pytest.raises(sqlite3.DatabaseError):
            conn.execute("UPDATE analisis_ia SET variante_json='{\"otro\":2}' WHERE id=?", (analisis_id,))
        conn.execute(
            "UPDATE analisis_ia SET estado='completo', terminado='2026-12-08T10:05:00Z' WHERE id=?",
            (analisis_id,),
        )
        with pytest.raises(sqlite3.DatabaseError):
            conn.execute("UPDATE analisis_ia SET estado='parcial' WHERE id=?", (analisis_id,))
    finally:
        conn.close()


def test_tablas_inmutables_impiden_update(tmp_path: Path):
    conn = _crear_base_v6_con_datos(tmp_path)
    try:
        with pytest.raises(sqlite3.DatabaseError):
            conn.execute("UPDATE recomendaciones SET peso=0.5")
        with pytest.raises(sqlite3.DatabaseError):
            conn.execute("UPDATE aportes SET monto_ars=1")
        with pytest.raises(sqlite3.DatabaseError):
            conn.execute("UPDATE auditoria SET accion='otra'")
        with pytest.raises(sqlite3.DatabaseError):
            conn.execute("UPDATE comisiones_persona SET valor='99'")
        with pytest.raises(sqlite3.DatabaseError):
            conn.execute("UPDATE secciones_ia SET estado='fallida'")
        with pytest.raises(sqlite3.DatabaseError):
            conn.execute("UPDATE elecciones_variante SET variante='con_ajustes_ia'")
    finally:
        conn.close()
