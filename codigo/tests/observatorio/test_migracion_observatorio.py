"""Pruebas de migración 12 (M-O1) y repositorio SQLite del Observatorio (`15/06` §3)."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

import pytest
from inversor.adaptadores.base import RepositorioSQLite, auditoria, conexion, migraciones, observatorio_repo
from inversor.adaptadores.base.migraciones import MIGRACIONES
from inversor.dominio.observatorio.documento import DocumentoNormalizado, construir_huella_contenido
from inversor.nucleo.fechas import ZONA


def _doc_ejemplo(
    url: str = "https://oficial.test/c1",
    titulo: str = "ejemplo inventado de comunicado",
    resumen: str | None = "Resumen inicial.",
    texto: str | None = "Texto completo oficial inventado.",
    *,
    fuente: str = "bcra_prensa",
    oficial: bool = True,
    publicado: datetime | None = datetime(2026, 12, 8, 12, 0, tzinfo=ZONA),
) -> DocumentoNormalizado:
    import hashlib

    h_url = hashlib.sha256(url.encode("utf-8")).hexdigest()
    return DocumentoNormalizado(
        fuente=fuente,
        origen="feed",
        url=url,
        url_segura=True,
        huella_url=h_url,
        titulo=titulo,
        resumen=resumen,
        texto=texto,
        idioma="es",
        ambito="nacional",
        oficial=oficial,
        publicado=publicado,
        marcas=(),
        huella_contenido=construir_huella_contenido(titulo, resumen, texto),
    )


def test_migracion_10_a_12_nunca_usa_11_y_preserva_trabajos_y_eventos(tmp_path: Path):
    bd = tmp_path / "m10.db"
    m_hasta_10 = [m for m in MIGRACIONES if m[0] <= 10]
    with mock.patch.object(conexion, "MIGRACIONES", m_hasta_10):
        b10 = conexion.abrir(bd)
        assert migraciones.version(b10) == 10
        b10.execute(
            "INSERT INTO trabajos (id, tipo, estado, carril, opciones_json, creado) VALUES (?,?,?,?,?,?)",
            ("t-prev", "actualizar_datos", "terminado", "calculo", "{}", "2026-12-01T10:00:00Z"),
        )
        b10.execute(
            "INSERT INTO eventos_trabajo (trabajo_id, orden, momento, tipo, paso, datos_json) VALUES (?,?,?,?,?,?)",
            ("t-prev", 1, "2026-12-01T10:00:01Z", "fin", "fin", '{"estado":"terminado"}'),
        )
        b10.commit()
        b10.close()

    numeros = [m[0] for m in MIGRACIONES]
    assert 11 not in numeros
    assert 12 in numeros

    b12 = conexion.abrir(bd)
    try:
        assert migraciones.version(b12) == max(numeros)
        assert b12.execute("PRAGMA foreign_key_check").fetchall() == []
        fila_prev = b12.execute("SELECT tipo, estado FROM trabajos WHERE id='t-prev'").fetchone()
        assert fila_prev == ("actualizar_datos", "terminado")
        b12.execute(
            "INSERT INTO trabajos (id, tipo, estado, carril, opciones_json, creado) VALUES (?,?,?,?,?,?)",
            ("t-obs", "ingesta_noticias", "en_cola", "calculo", "{}", "2026-12-09T10:00:00Z"),
        )
        b12.commit()
    finally:
        b12.close()


def test_triggers_documentos_deduplicacion_correcciones_y_purga(tmp_path: Path):
    bd = tmp_path / "obs.db"
    repo = RepositorioSQLite.abrir(bd)
    try:
        d1 = _doc_ejemplo()
        clasif = {
            "ejes": [{"eje": "AR-MON", "puntaje": 6}],
            "instrumentos": ["AL30"],
            "entidades": ["BCRA"],
        }
        guardado1 = observatorio_repo.guardar_lote_fuente(
            repo.conexion,
            [(d1, clasif)],
            version_clasificador="v1",
            obtenido_iso="2026-12-08T15:00:00Z",
        )
        assert guardado1["nuevos"] == 1
        assert guardado1["correcciones"] == 0
        id1 = guardado1["ids"][0]

        # Misma huella_url y huella_contenido -> nada nuevo
        dup = observatorio_repo.guardar_lote_fuente(
            repo.conexion,
            [(d1, clasif)],
            version_clasificador="v1",
            obtenido_iso="2026-12-08T16:00:00Z",
        )
        assert dup["nuevos"] == 0 and dup["duplicados"] == 1

        # Misma huella_url, distinto contenido -> fila nueva con reemplaza_a=id1
        d1_corr = _doc_ejemplo(resumen="Resumen corregido oficialmente.")
        corr = observatorio_repo.guardar_lote_fuente(
            repo.conexion,
            [(d1_corr, clasif)],
            version_clasificador="v1",
            obtenido_iso="2026-12-08T17:00:00Z",
        )
        assert corr["nuevos"] == 1 and corr["correcciones"] == 1
        id2 = corr["ids"][0]
        assert id2 > id1

        vigentes = observatorio_repo.listar_documentos_vigentes(repo.conexion)
        assert [v["id"] for v in vigentes] == [id2]
        assert vigentes[0]["reemplaza_a"] == id1

        # Triggers: DELETE y UPDATE normal deben abortar
        with pytest.raises(sqlite3.DatabaseError, match="solo agregar"):
            repo.conexion.execute("DELETE FROM documentos WHERE id=?", (id1,))
        with pytest.raises(sqlite3.DatabaseError, match="solo se puede purgar el texto"):
            repo.conexion.execute("UPDATE documentos SET titulo='alterado' WHERE id=?", (id1,))

        # Purga por antigüedad (36 meses): d_viejo se purga y deja fila en auditoría
        viejo = _doc_ejemplo(
            url="https://oficial.test/viejo",
            titulo="ejemplo inventado antiguo",
            publicado=datetime(2022, 1, 1, 12, 0, tzinfo=ZONA),
        )
        observatorio_repo.guardar_lote_fuente(
            repo.conexion,
            [(viejo, clasif)],
            version_clasificador="v1",
            obtenido_iso="2022-01-01T15:00:00Z",
        )
        purgados = observatorio_repo.purgar_textos_antiguos(
            repo.conexion,
            retencion_meses=36,
            ahora=datetime(2026, 12, 9, 15, 0, tzinfo=timezone.utc),
        )
        assert purgados == 1
        fila_v = repo.conexion.execute(
            "SELECT texto, texto_purgado FROM documentos WHERE url='https://oficial.test/viejo'"
        ).fetchone()
        assert fila_v[0] is None and fila_v[1] is not None
        assert auditoria.verificar_cadena(repo.conexion) is True
        ult_aud = repo.listar_auditoria(limite=5)
        assert any(a["accion"] == "observatorio.purga_texto" for a in ult_aud)
        _ = timedelta(days=1)
    finally:
        repo.cerrar()
