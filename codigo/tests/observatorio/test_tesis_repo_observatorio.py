"""Pruebas del repositorio de `tesis`: guardado, lectura y memoria entre meses (E27, `15/06` §3)."""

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


@pytest.fixture
def base(tmp_path: Path) -> sqlite3.Connection:
    con = conexion.abrir(tmp_path / "tesis.db")
    yield con
    con.close()


def test_guardar_y_leer_tesis(base: sqlite3.Connection):
    corrida_id = _corrida(base, "2026-12-08")
    analisis_id = _analisis(base, corrida_id)
    tesis_id = observatorio_repo.guardar_tesis(
        base,
        {"panorama": {"nacional": "texto", "internacional": "texto"}},
        analisis_id=analisis_id,
        corrida_id=corrida_id,
        dossier_id=None,
        tesis_anterior_id=None,
        fecha="2026-12-08",
        estado="lista",
        revision={"veredicto": "aprobar", "observaciones": []},
        quitadas=2,
        proveedor="claude",
        modelo="m1",
        huella="h" * 64,
    )
    leida = observatorio_repo.leer_tesis_de_analisis(base, analisis_id)
    assert leida["id"] == tesis_id
    assert leida["estado"] == "lista"
    assert leida["contenido"]["panorama"]["nacional"] == "texto"
    assert leida["revision"]["veredicto"] == "aprobar"
    assert leida["quitadas"] == 2


def test_leer_ultima_tesis_memoria_entre_meses(base: sqlite3.Connection):
    corrida_nov = _corrida(base, "2026-11-08")
    analisis_nov = _analisis(base, corrida_nov)
    observatorio_repo.guardar_tesis(
        base,
        {"panorama": {"nacional": "noviembre", "internacional": "x"}},
        analisis_id=analisis_nov,
        corrida_id=corrida_nov,
        dossier_id=None,
        tesis_anterior_id=None,
        fecha="2026-11-08",
        estado="lista",
        revision=None,
        quitadas=0,
        proveedor="claude",
        modelo="m1",
        huella="a" * 64,
    )
    corrida_dic = _corrida(base, "2026-12-08")

    ultima = observatorio_repo.leer_ultima_tesis(base, corrida_dic)
    assert ultima is not None
    assert ultima["contenido"]["panorama"]["nacional"] == "noviembre"

    # Sin corridas anteriores (primera vez), no hay tesis anterior.
    assert observatorio_repo.leer_ultima_tesis(base, corrida_nov) is None


def test_tesis_una_sola_por_analisis(base: sqlite3.Connection):
    corrida_id = _corrida(base, "2026-12-08")
    analisis_id = _analisis(base, corrida_id)
    observatorio_repo.guardar_tesis(
        base,
        {"panorama": {}},
        analisis_id=analisis_id,
        corrida_id=corrida_id,
        dossier_id=None,
        tesis_anterior_id=None,
        fecha="2026-12-08",
        estado="lista",
        revision=None,
        quitadas=0,
        proveedor="claude",
        modelo="m1",
        huella="b" * 64,
    )
    with pytest.raises(sqlite3.IntegrityError):
        observatorio_repo.guardar_tesis(
            base,
            {"panorama": {}},
            analisis_id=analisis_id,
            corrida_id=corrida_id,
            dossier_id=None,
            tesis_anterior_id=None,
            fecha="2026-12-08",
            estado="lista",
            revision=None,
            quitadas=0,
            proveedor="claude",
            modelo="m1",
            huella="c" * 64,
        )
