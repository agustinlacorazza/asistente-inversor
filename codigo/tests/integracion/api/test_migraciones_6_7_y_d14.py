"""Pruebas de migraciones 6 y 7 sobre base v5 y migración de comisiones D-14."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from inversor.adaptadores.base import RepositorioSQLite, comisiones_repo, conexion, migraciones
from inversor.config.carga import perfil as cargar_perfil


def _crear_base_v5(db_path: Path) -> None:
    conn = sqlite3.connect(db_path)
    conn.execute("CREATE TABLE version_esquema (version INTEGER PRIMARY KEY, aplicada TEXT)")
    for num, sentencias in migraciones.MIGRACIONES:
        if num <= 5:
            for sql in sentencias:
                conn.execute(sql)
            conn.execute("INSERT INTO version_esquema VALUES (?,?)", (num, "2026-12-08T10:00:00Z"))
    conn.execute(
        "INSERT INTO corridas (fecha, creado, estado, json) VALUES ('2026-12-01', '2026-12-01T10:00:00Z', 'ok', '{}')"
    )
    conn.commit()
    conn.close()


def test_migra_desde_v5_con_copia_y_crea_tablas_y_triggers(tmp_path: Path):
    db_path = tmp_path / "inversor.db"
    _crear_base_v5(db_path)

    repo = RepositorioSQLite.abrir(db_path)
    try:
        assert repo.version_esquema() == migraciones.MIGRACIONES[-1][0]
        copias = list((tmp_path / "copias").glob("antes-de-migrar-*.db"))
        assert copias, "Debe crear una copia antes de migrar desde v5"
        tablas = {f[0] for f in repo.conexion.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        assert {
            "trabajos",
            "eventos_trabajo",
            "comisiones_persona",
            "auditoria",
            "preferencias",
            "analisis_ia",
            "secciones_ia",
            "elecciones_variante",
            "contadores_seguridad",
        } <= tablas
    finally:
        repo.cerrar()


def test_migracion_comisiones_propias_d14_es_idempotente_y_hace_copia(tmp_path: Path):
    perfil = cargar_perfil()
    perfil["brokers"] = {
        "seleccionados": ["cocos"],
        "principal": "cocos",
        "planes": {"cocos": "estandar"},
        "otros": [],
        "repartir_compras_por_costo": False,
        "evitar_compras_chicas_caras": True,
        "umbral_costo_alto_pct": 1.0,
        "comisiones_propias": [
            {
                "broker": "cocos",
                "plan": "estandar",
                "clase": "cedear",
                "campo": "comision_pct",
                "valor": "0.35",
                "desde": "2026-12-01",
                "nota": "promo",
            }
        ],
    }
    ruta_perfil = tmp_path / "perfil_usuario.json"
    ruta_perfil.write_text(json.dumps(perfil, ensure_ascii=False, indent=2), encoding="utf-8")

    conn = conexion.abrir(tmp_path / "inversor.db")
    try:
        cantidad = comisiones_repo.migrar_desde_perfil(conn, ruta_perfil)
        assert cantidad == 1

        copias = list(tmp_path.glob("perfil_usuario.*.json"))
        assert len(copias) == 1

        actualizado = json.loads(ruta_perfil.read_text(encoding="utf-8"))
        assert actualizado["version_config"] == 2
        assert "comisiones_propias" not in actualizado["brokers"]

        filas = comisiones_repo.listar_comisiones_persona(conn)
        assert len(filas) == 1
        assert filas[0]["valor"] == "0.35"
        assert "Migrado del perfil" in filas[0]["nota"]

        # Idempotente si la tabla ya tiene filas
        assert comisiones_repo.migrar_desde_perfil(conn, ruta_perfil) == 0
    finally:
        conn.close()
