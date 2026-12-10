"""Pruebas de Migración 14 (`hechos`) y reutilización por `huella_bloque` (E26, `15/06` §3)."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from unittest import mock

import pytest
from inversor.adaptadores.base import conexion, migraciones, observatorio_repo
from inversor.adaptadores.base.migraciones import MIGRACIONES


def _preparar_padres(base: sqlite3.Connection) -> tuple[int, int, int]:
    cur_c = base.execute(
        "INSERT INTO corridas (fecha, creado, estado, json) VALUES (?,?,?,?)", ("2026-12-08", "t", "ok", "{}")
    )
    corrida_id = int(cur_c.lastrowid)
    sql_ia = (
        "INSERT INTO analisis_ia (corrida_id, version, estado, proveedor, modelo, "
        "huella_foto, huella_config, huella_textos, costo_usd, creado) VALUES (?,?,?,?,?,?,?,?,?,?)"
    )
    cur_a1 = base.execute(
        sql_ia,
        (corrida_id, 1, "completo", "gemini", "m1", "hf1", "hc1", "ht1", 0.0, "2026-12-08T15:00:00Z"),
    )
    a1 = int(cur_a1.lastrowid)
    cur_a2 = base.execute(
        sql_ia,
        (corrida_id, 2, "completo", "gemini", "m1", "hf1", "hc1", "ht1", 0.0, "2026-12-08T16:00:00Z"),
    )
    a2 = int(cur_a2.lastrowid)
    base.commit()
    dos = {
        "version_dossier": "1",
        "version_clasificador": "vc1",
        "perfil": "normal",
        "desde": "2026-12-01T00:00:00Z",
        "hasta": "2026-12-08T15:00:00Z",
        "documentos": 1,
        "fuentes": 1,
        "agenda": [],
        "ejes": {},
        "huella": "d" * 64,
    }
    dos_id = observatorio_repo.guardar_dossier(base, dos, corrida_id=corrida_id, ahora_iso="2026-12-08T15:00:00Z")
    return a1, a2, dos_id


def test_migracion_13_a_14_crea_hechos_inmutable_y_reutilizacion(tmp_path: Path):
    bd = tmp_path / "m13.db"
    m_13 = [m for m in MIGRACIONES if m[0] <= 13]
    with mock.patch.object(conexion, "MIGRACIONES", m_13):
        b13 = conexion.abrir(bd)
        assert migraciones.version(b13) == 13
        b13.close()

    b14 = conexion.abrir(bd)
    try:
        assert migraciones.version(b14) >= 14
        a1, a2, dos_id = _preparar_padres(b14)

        registros = [
            {
                "eje": "AR-MON",
                "codigo": "AR-MON.1",
                "estado": "valido",
                "motivo": None,
                "contenido": {
                    "codigo": "AR-MON.1",
                    "eje": "AR-MON",
                    "afirmacion": "ejemplo inventado BCRA fijo tasa al 35%.",
                    "tipo": "dato_oficial",
                    "citas": [{"doc": "D1", "texto": "tasa al 35%"}],
                },
                "huella_bloque": "hb-mon-1",
                "huella_textos": "ht-lect-1",
                "proveedor": "gemini",
                "modelo": "m1",
            },
            {
                "eje": "AR-MON",
                "codigo": None,
                "estado": "descartado",
                "motivo": "cifra_sin_cita",
                "contenido": {"afirmacion": "Dato falso 99%.", "motivo": "cifra_sin_cita"},
                "huella_bloque": "hb-mon-1",
                "huella_textos": "ht-lect-1",
                "proveedor": "gemini",
                "modelo": "m1",
            },
            {
                "eje": "AR-MON",
                "codigo": None,
                "estado": "descartado",
                "motivo": "cita_inexistente",
                "contenido": {"afirmacion": "Otra descartada.", "motivo": "cita_inexistente"},
                "huella_bloque": "hb-mon-1",
                "huella_textos": "ht-lect-1",
                "proveedor": "gemini",
                "modelo": "m1",
            },
        ]
        ids1 = observatorio_repo.guardar_lote_hechos(
            b14, analisis_id=a1, dossier_id=dos_id, registros=registros, creado_iso="2026-12-08T15:01:00Z"
        )
        assert len(ids1) == 3

        reuso = observatorio_repo.buscar_hechos_reutilizables(
            b14, huella_bloque="hb-mon-1", huella_textos="ht-lect-1", modelo="m1"
        )
        assert len(reuso) == 3
        assert reuso[0]["codigo"] == "AR-MON.1"

        copias = [{**r, "reutilizado_de": r["id"]} for r in reuso]
        ids2 = observatorio_repo.guardar_lote_hechos(
            b14, analisis_id=a2, dossier_id=dos_id, registros=copias, creado_iso="2026-12-08T16:01:00Z"
        )
        assert len(ids2) == 3

        solos_val = observatorio_repo.listar_hechos_analisis(b14, a2, incluir_descartados=False)
        todos = observatorio_repo.listar_hechos_analisis(b14, a2, incluir_descartados=True)
        assert len(solos_val) == 1
        assert solos_val[0]["reutilizado_de"] == reuso[0]["id"]
        assert len(todos) == 3

        with pytest.raises(sqlite3.IntegrityError):
            b14.execute("DELETE FROM hechos WHERE id=?", (ids1[0],))
        with pytest.raises(sqlite3.IntegrityError):
            b14.execute("UPDATE hechos SET motivo='x' WHERE id=?", (ids1[0],))
    finally:
        b14.close()
