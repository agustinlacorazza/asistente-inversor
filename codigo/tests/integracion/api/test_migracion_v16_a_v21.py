"""Prueba de migración aditiva desde v16 hasta la última (v23) conservando corridas y auditoría."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from inversor.adaptadores.base import RepositorioSQLite, migraciones


def _crear_base_v16(db_path: Path) -> None:
    conn = sqlite3.connect(db_path)
    conn.execute("CREATE TABLE version_esquema (version INTEGER PRIMARY KEY, aplicada TEXT)")
    for num, sentencias in migraciones.MIGRACIONES:
        if num <= 16:
            for sql in sentencias:
                conn.execute(sql)
            conn.execute("INSERT INTO version_esquema VALUES (?,?)", (num, "2026-12-12T10:00:00Z"))
    conn.execute(
        "INSERT INTO corridas (fecha, creado, estado, json) VALUES ('2026-12-01', '2026-12-01T10:00:00Z', 'ok', '{}')"
    )
    conn.execute(
        "INSERT INTO auditoria (momento, accion, objeto, detalle_json, hash_anterior, hash) "
        "VALUES ('2026-12-01T10:00:00Z', 'corrida', 'corridas:1', '{\"origen\": \"test\"}', '0', 'abc')"
    )
    conn.commit()
    conn.close()


def test_migra_v16_a_v21_conservando_filas_y_triggers(tmp_path: Path) -> None:
    db_path = tmp_path / "inversor.db"
    _crear_base_v16(db_path)

    repo = RepositorioSQLite.abrir(db_path)
    try:
        assert repo.version_esquema() == 25
        assert repo.conexion.execute("SELECT COUNT(*) FROM corridas").fetchone()[0] == 1
        assert repo.conexion.execute("SELECT COUNT(*) FROM auditoria").fetchone()[0] == 1

        tablas = {f[0] for f in repo.conexion.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        assert {
            "instrumentos",
            "verificaciones_cronograma",
            "seguimiento_recomendaciones",
            "lotes_orden",
            "ordenes_v4",
            "eventos_orden",
            "seguimiento_mensual",
            "planes_reemplazados",
        } <= tablas

        repo.conexion.execute(
            "INSERT INTO verificaciones_cronograma "
            "(ticker, fecha, tipo, referencia, campo, resultado, creado) "
            "VALUES ('AL30', '2026-12-17', 'prospecto', 'SEC 424B5', 'flujos', 'ok', '2026-12-17T10:00:00Z')"
        )
        with pytest.raises(sqlite3.DatabaseError):
            repo.conexion.execute("DELETE FROM verificaciones_cronograma")

        repo.conexion.execute(
            "INSERT INTO seguimiento_recomendaciones "
            "(corrida_id, horizonte_meses, fecha_evaluacion, rend_recomendada, rend_fija, rend_sp500, "
            "incluye_flujos, procedencia_json, version_metodo, creado) "
            "VALUES (1, 3, '2026-12-17', '0.05', '0.02', '0.04', 1, '{}', 1, '2026-12-17T10:00:00Z')"
        )
        with pytest.raises(sqlite3.DatabaseError):
            repo.conexion.execute("UPDATE seguimiento_recomendaciones SET rend_recomendada = '0.99'")
    finally:
        repo.cerrar()
