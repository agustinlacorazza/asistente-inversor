"""G20: los estudios económicos se guardan sin pisar los anteriores (append-only) y se leen por corrida o vigencia."""

from __future__ import annotations

import sqlite3

import pytest
from inversor.adaptadores.base import RepositorioSQLite

ESTUDIO = {
    "version": "1",
    "fecha": "2026-12-18",
    "estado": "ok",
    "modulos": [{"id": "M1"}],
    "sintesis": {"tesis_central": "x"},
    "revision": None,
    "avisos": ["a"],
    "marcas": {},
    "metricas": {"modulos_ok": 8},
    "proveedores": [{"proveedor": "local", "modelo": "qwen3:14b"}],
    "uso": {"entrada": 1, "salida": 2},
    "costo_usd": "0",
}


def test_guardar_y_leer_el_ultimo(tmp_path):
    repo = RepositorioSQLite.abrir(tmp_path / "t.db")
    try:
        assert repo.leer_estudio_vigente() is None
        primero = repo.guardar_estudio(ESTUDIO, corrida_id=None)
        segundo = repo.guardar_estudio(
            {**ESTUDIO, "fecha": "2026-12-19", "metricas": {"modulos_ok": 7}}, corrida_id=None
        )
        assert segundo > primero
        vigente = repo.leer_estudio_vigente()
        assert vigente["id"] == segundo and vigente["fecha"] == "2026-12-19"
        assert vigente["contenido"]["metricas"]["modulos_ok"] == 7
        assert repo.leer_estudio(primero)["contenido"]["fecha"] == "2026-12-18"
        historial = repo.listar_estudios()
        assert [h["id"] for h in historial] == [segundo, primero]
        assert "modulos" not in historial[0]
    finally:
        repo.cerrar()


def test_no_se_pueden_modificar_ni_borrar(tmp_path):
    repo = RepositorioSQLite.abrir(tmp_path / "t.db")
    try:
        repo.guardar_estudio(ESTUDIO, corrida_id=None)
        with pytest.raises(sqlite3.DatabaseError):
            repo.conexion.execute("UPDATE estudios_economicos SET estado='x'")
        with pytest.raises(sqlite3.DatabaseError):
            repo.conexion.execute("DELETE FROM estudios_economicos")
    finally:
        repo.cerrar()


def test_los_no_disponibles_no_se_guardan_como_vigentes(tmp_path):
    repo = RepositorioSQLite.abrir(tmp_path / "t.db")
    try:
        repo.guardar_estudio(ESTUDIO, corrida_id=None)
        repo.guardar_estudio({**ESTUDIO, "estado": "fallido", "fecha": "2026-12-20"}, corrida_id=None)
        assert repo.leer_estudio_vigente()["fecha"] == "2026-12-18"  # el vigente es el último que sirvió
    finally:
        repo.cerrar()
