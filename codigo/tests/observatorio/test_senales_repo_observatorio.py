"""Pruebas del repositorio de señales y evaluaciones (M-O3, E28, `15/06` §3)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from inversor.adaptadores.base import conexion, observatorio_repo


def _corrida(base: sqlite3.Connection, fecha: str) -> int:
    cur = base.execute("INSERT INTO corridas (fecha, creado, estado, json) VALUES (?,?,?,?)", (fecha, "t", "ok", "{}"))
    base.commit()
    return int(cur.lastrowid)


def _analisis(base: sqlite3.Connection, corrida_id: int) -> int:
    cur = base.execute(
        "INSERT INTO analisis_ia (corrida_id, version, estado, proveedor, modelo, "
        "huella_foto, huella_config, huella_textos, costo_usd, creado) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (corrida_id, 1, "completo", "claude", "m1", "hf", "hc", "ht", 0.0, "2026-12-08T15:00:00Z"),
    )
    base.commit()
    return int(cur.lastrowid)


def _senal(serie="ar.riesgo", condicion="sube", magnitud="leve", plazo_dias=30, escenario="base"):
    return {
        "serie": serie,
        "condicion": condicion,
        "magnitud": magnitud,
        "plazo_dias": plazo_dias,
        "escenario": escenario,
        "descripcion": "descripcion de prueba",
    }


@pytest.fixture
def base(tmp_path: Path) -> sqlite3.Connection:
    con = conexion.abrir(tmp_path / "senales.db")
    yield con
    con.close()


def _tesis_con_senales(base, *, fecha="2026-11-08", senales=None):
    corrida_id = _corrida(base, fecha)
    analisis_id = _analisis(base, corrida_id)
    tesis_id = observatorio_repo.guardar_tesis(
        base,
        {"panorama": {}, "senales": senales or [_senal()]},
        analisis_id=analisis_id,
        corrida_id=corrida_id,
        dossier_id=None,
        tesis_anterior_id=None,
        fecha=fecha,
        estado="lista",
        revision=None,
        quitadas=0,
        proveedor="claude",
        modelo="m1",
        huella="d" * 64,
    )
    return tesis_id, corrida_id


def test_guardar_tesis_inserta_senales_con_vencimiento(base: sqlite3.Connection):
    tesis_id, _ = _tesis_con_senales(base, fecha="2026-11-08", senales=[_senal(plazo_dias=30)])
    fila = base.execute("SELECT codigo, serie, vence FROM senales WHERE tesis_id=?", (tesis_id,)).fetchone()
    assert fila[0] == "S1"
    assert fila[1] == "ar.riesgo"
    assert fila[2] == "2026-12-08"  # 2026-11-08 + 30 días


def test_senales_son_idempotentes_por_tesis_y_codigo(base: sqlite3.Connection):
    tesis_id, _ = _tesis_con_senales(base, senales=[_senal()])
    insertadas = observatorio_repo._insertar_senales(
        base, tesis_id=tesis_id, fecha_tesis="2026-11-08", senales=[_senal()], creado_iso="2026-12-10T00:00:00Z"
    )
    assert insertadas == 0  # ya existía (UNIQUE tesis_id, codigo)
    total = base.execute("SELECT COUNT(*) FROM senales WHERE tesis_id=?", (tesis_id,)).fetchone()[0]
    assert total == 1


def test_listar_senales_pendientes_respeta_vencimiento_y_version(base: sqlite3.Connection):
    tesis_id, corrida_id = _tesis_con_senales(fecha="2026-11-08", base=base, senales=[_senal(plazo_dias=30)])
    pendientes_antes = observatorio_repo.listar_senales_pendientes(
        base, fecha_corrida="2026-12-01", version_metodo="v1"
    )
    assert pendientes_antes == []  # todavía no vence (vence 2026-12-08)

    pendientes = observatorio_repo.listar_senales_pendientes(base, fecha_corrida="2026-12-08", version_metodo="v1")
    assert len(pendientes) == 1
    assert pendientes[0]["fecha_tesis"] == "2026-11-08"

    senal_id = pendientes[0]["id"]
    observatorio_repo.guardar_evaluacion_senal(
        base,
        senal_id=senal_id,
        corrida_id=corrida_id,
        version_metodo="v1",
        valor_inicio=500.0,
        valor_fin=520.0,
        cambio=20.0,
        sigma=5.0,
        cambio_en_sigmas=4.0,
        ventanas=24,
        resultado="cumplida",
        procedencia={"serie": "riesgo_pais"},
    )
    assert observatorio_repo.listar_senales_pendientes(base, fecha_corrida="2026-12-08", version_metodo="v1") == []
    # otra version_metodo: vuelve a estar pendiente (nunca pisa, agrega aparte)
    pendientes_v2 = observatorio_repo.listar_senales_pendientes(base, fecha_corrida="2026-12-08", version_metodo="v2")
    assert len(pendientes_v2) == 1


def test_guardar_evaluacion_senal_es_idempotente(base: sqlite3.Connection):
    tesis_id, corrida_id = _tesis_con_senales(base, fecha="2026-11-08")
    senal_id = base.execute("SELECT id FROM senales WHERE tesis_id=?", (tesis_id,)).fetchone()[0]
    kwargs = dict(
        senal_id=senal_id,
        corrida_id=corrida_id,
        version_metodo="v1",
        valor_inicio=1.0,
        valor_fin=2.0,
        cambio=1.0,
        sigma=0.5,
        cambio_en_sigmas=2.0,
        ventanas=24,
        resultado="cumplida",
        procedencia={},
    )
    id1 = observatorio_repo.guardar_evaluacion_senal(base, **kwargs)
    id2 = observatorio_repo.guardar_evaluacion_senal(base, **kwargs)
    assert id1 == id2
    total = base.execute("SELECT COUNT(*) FROM evaluaciones_senal WHERE senal_id=?", (senal_id,)).fetchone()[0]
    assert total == 1


def test_listar_evaluaciones_con_senal_incluye_escenario(base: sqlite3.Connection):
    tesis_id, corrida_id = _tesis_con_senales(base, senales=[_senal(escenario="favorable")])
    senal_id = base.execute("SELECT id FROM senales WHERE tesis_id=?", (tesis_id,)).fetchone()[0]
    observatorio_repo.guardar_evaluacion_senal(
        base,
        senal_id=senal_id,
        corrida_id=corrida_id,
        version_metodo="v1",
        valor_inicio=1.0,
        valor_fin=2.0,
        cambio=1.0,
        sigma=0.5,
        cambio_en_sigmas=2.0,
        ventanas=24,
        resultado="cumplida",
        procedencia={},
    )
    evaluaciones = observatorio_repo.listar_evaluaciones_con_senal(base)
    assert len(evaluaciones) == 1
    assert evaluaciones[0]["escenario"] == "favorable"
    assert evaluaciones[0]["resultado"] == "cumplida"


def test_migrar_senales_desde_tesis_es_idempotente(base: sqlite3.Connection, tmp_path: Path):
    """Simula una tesis guardada antes de que `senales` existiera: la migración debe poblarla sin duplicar."""
    corrida_id = _corrida(base, "2026-10-08")
    analisis_id = _analisis(base, corrida_id)
    tesis_id = observatorio_repo.guardar_tesis(
        base,
        {"panorama": {}, "senales": [_senal(plazo_dias=60)]},
        analisis_id=analisis_id,
        corrida_id=corrida_id,
        dossier_id=None,
        tesis_anterior_id=None,
        fecha="2026-10-08",
        estado="lista",
        revision=None,
        quitadas=0,
        proveedor="claude",
        modelo="m1",
        huella="e" * 64,
    )
    # Ya se insertó normalmente (tabla existe); igual probamos que la migración no duplica.
    insertadas_1 = observatorio_repo.migrar_senales_desde_tesis(base)
    assert insertadas_1 == 0
    insertadas_2 = observatorio_repo.migrar_senales_desde_tesis(base)
    assert insertadas_2 == 0
    total = base.execute("SELECT COUNT(*) FROM senales WHERE tesis_id=?", (tesis_id,)).fetchone()[0]
    assert total == 1
