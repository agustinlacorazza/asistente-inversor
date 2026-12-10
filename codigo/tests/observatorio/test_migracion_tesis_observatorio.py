"""Pruebas de Migración 15 (`tesis` y ampliación de `secciones_ia`) (E27, `15/06` §3)."""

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
    cur_a = base.execute(
        "INSERT INTO analisis_ia (corrida_id, version, estado, proveedor, modelo, "
        "huella_foto, huella_config, huella_textos, costo_usd, creado) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (corrida_id, 1, "completo", "claude", "m1", "hf1", "hc1", "ht1", 0.0, "2026-12-08T15:00:00Z"),
    )
    analisis_id = int(cur_a.lastrowid)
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
        "huella": "e" * 64,
    }
    dossier_id = observatorio_repo.guardar_dossier(base, dos, corrida_id=corrida_id, ahora_iso="2026-12-08T15:00:00Z")
    return corrida_id, analisis_id, dossier_id


def test_migracion_14_a_15_crea_tesis_inmutable_y_amplia_secciones_ia(tmp_path: Path):
    bd = tmp_path / "m14.db"
    m_14 = [m for m in MIGRACIONES if m[0] <= 14]
    with mock.patch.object(conexion, "MIGRACIONES", m_14):
        b14 = conexion.abrir(bd)
        assert migraciones.version(b14) == 14
        corrida_id, analisis_id, dossier_id = _preparar_padres(b14)
        # Una sección previa a la migración, con los valores que ya existían (debe sobrevivir intacta).
        b14.execute(
            "INSERT INTO secciones_ia (analisis_id, seccion, intento, estado, fuentes_json, creado) "
            "VALUES (?,?,?,?,?,?)",
            (analisis_id, "resumen", 1, "lista", "{}", "2026-12-08T15:02:00Z"),
        )
        b14.commit()
        b14.close()

    b15 = conexion.abrir(bd)
    try:
        assert migraciones.version(b15) >= 15

        # La fila previa de `secciones_ia` se preservó tal cual tras la reconstrucción de la tabla.
        fila = b15.execute(
            "SELECT analisis_id, seccion, intento, estado, creado FROM secciones_ia WHERE analisis_id=?",
            (analisis_id,),
        ).fetchone()
        assert fila == (analisis_id, "resumen", 1, "lista", "2026-12-08T15:02:00Z")

        # `seccion` ahora acepta 'vision' y `estado` acepta 'parcial' (CHECK ampliado).
        b15.execute(
            "INSERT INTO secciones_ia (analisis_id, seccion, intento, estado, fuentes_json, creado) "
            "VALUES (?,?,?,?,?,?)",
            (analisis_id, "vision", 1, "parcial", "{}", "2026-12-08T15:03:00Z"),
        )
        b15.commit()
        with pytest.raises(sqlite3.IntegrityError):
            b15.execute(
                "INSERT INTO secciones_ia (analisis_id, seccion, intento, estado, fuentes_json, creado) "
                "VALUES (?,?,?,?,?,?)",
                (analisis_id, "seccion_inexistente", 2, "lista", "{}", "2026-12-08T15:04:00Z"),
            )

        # Los disparadores de solo-agregar sobreviven a la reconstrucción.
        with pytest.raises(sqlite3.IntegrityError):
            b15.execute("DELETE FROM secciones_ia WHERE analisis_id=?", (analisis_id,))
        with pytest.raises(sqlite3.IntegrityError):
            b15.execute(
                "UPDATE secciones_ia SET estado='fallida' WHERE analisis_id=? AND seccion='resumen'", (analisis_id,)
            )

        # Tabla `tesis` nueva, STRICT y solo-agregar.
        cur_t = b15.execute(
            "INSERT INTO tesis (analisis_id, corrida_id, dossier_id, tesis_anterior_id, fecha, estado, "
            "contenido_json, revision_json, quitadas, proveedor, modelo, huella, creado) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                analisis_id,
                corrida_id,
                dossier_id,
                None,
                "2026-12-08",
                "lista",
                '{"panorama": {}}',
                None,
                0,
                "claude",
                "m1",
                "h" * 64,
                "2026-12-08T15:05:00Z",
            ),
        )
        tesis_id = int(cur_t.lastrowid)
        b15.commit()

        fila_t = b15.execute("SELECT analisis_id, estado FROM tesis WHERE id=?", (tesis_id,)).fetchone()
        assert fila_t == (analisis_id, "lista")

        with pytest.raises(sqlite3.IntegrityError):
            b15.execute("DELETE FROM tesis WHERE id=?", (tesis_id,))
        with pytest.raises(sqlite3.IntegrityError):
            b15.execute("UPDATE tesis SET estado='parcial' WHERE id=?", (tesis_id,))
        with pytest.raises(sqlite3.IntegrityError):
            b15.execute(
                "INSERT INTO tesis (analisis_id, corrida_id, dossier_id, tesis_anterior_id, fecha, estado, "
                "contenido_json, revision_json, quitadas, proveedor, modelo, huella, creado) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    analisis_id,
                    corrida_id,
                    dossier_id,
                    None,
                    "2026-12-08",
                    "estado_invalido",
                    "{}",
                    None,
                    0,
                    "claude",
                    "m1",
                    "i" * 64,
                    "2026-12-08T15:06:00Z",
                ),
            )
    finally:
        b15.close()
