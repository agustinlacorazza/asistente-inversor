"""Nuevas consultas del repositorio para la API del Observatorio (E29, `15/06` §5)."""

from __future__ import annotations

import hashlib
import sqlite3
from datetime import datetime
from pathlib import Path

import pytest
from inversor.adaptadores.base import conexion, observatorio_repo
from inversor.dominio.observatorio.documento import DocumentoNormalizado, construir_huella_contenido
from inversor.nucleo.fechas import ZONA


@pytest.fixture
def base(tmp_path: Path) -> sqlite3.Connection:
    con = conexion.abrir(tmp_path / "consultas_api.db")
    yield con
    con.close()


def _doc(
    url: str, *, titulo: str, fuente: str = "medio1", ambito: str = "nacional", oficial: bool = False
) -> DocumentoNormalizado:
    h_url = hashlib.sha256(url.encode("utf-8")).hexdigest()
    return DocumentoNormalizado(
        fuente=fuente,
        origen="feed",
        url=url,
        url_segura=True,
        huella_url=h_url,
        titulo=titulo,
        resumen="resumen de prueba",
        texto="texto de prueba",
        idioma="es",
        ambito=ambito,
        oficial=oficial,
        publicado=datetime(2026, 12, 1, 12, 0, tzinfo=ZONA),
        marcas=(),
        huella_contenido=construir_huella_contenido(titulo, "resumen de prueba", "texto de prueba"),
    )


def test_buscar_documentos_filtra_por_ambito_y_oficial(base: sqlite3.Connection):
    observatorio_repo.guardar_lote_fuente(
        base,
        [
            (_doc("https://a.test/1", titulo="nacional no oficial", ambito="nacional", oficial=False), {}),
            (_doc("https://a.test/2", titulo="internacional oficial", ambito="internacional", oficial=True), {}),
        ],
        version_clasificador="v1",
    )
    solo_internacional, _ = observatorio_repo.buscar_documentos(base, ambito="internacional")
    assert {d["titulo"] for d in solo_internacional} == {"internacional oficial"}

    solo_oficiales, _ = observatorio_repo.buscar_documentos(base, oficial=True)
    assert {d["titulo"] for d in solo_oficiales} == {"internacional oficial"}

    solo_no_oficiales, _ = observatorio_repo.buscar_documentos(base, oficial=False)
    assert {d["titulo"] for d in solo_no_oficiales} == {"nacional no oficial"}


def test_leer_documento_por_id_devuelve_none_si_no_existe(base: sqlite3.Connection):
    assert observatorio_repo.leer_documento_por_id(base, 999) is None


def test_leer_documento_por_id_devuelve_el_documento(base: sqlite3.Connection):
    resultado = observatorio_repo.guardar_lote_fuente(
        base, [(_doc("https://a.test/3", titulo="un titulo"), {})], version_clasificador="v1"
    )
    doc_id = resultado["ids"][0]
    doc = observatorio_repo.leer_documento_por_id(base, doc_id)
    assert doc is not None
    assert doc["id"] == doc_id
    assert doc["titulo"] == "un titulo"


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


def _tesis(base: sqlite3.Connection, *, fecha: str, senales: list[dict]) -> tuple[int, int]:
    corrida_id = _corrida(base, fecha)
    analisis_id = _analisis(base, corrida_id)
    tesis_id = observatorio_repo.guardar_tesis(
        base,
        {
            "panorama": {"nacional": "s/d", "internacional": "s/d"},
            "ejes": [{"eje": "AR-ACT", "estado": "estable", "conviccion": "media"}],
            "senales": senales,
        },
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


def _senal(serie="ar.riesgo", descripcion="prueba"):
    return {
        "serie": serie,
        "condicion": "sube",
        "magnitud": "leve",
        "plazo_dias": 30,
        "escenario": "base",
        "descripcion": descripcion,
    }


def test_listar_senales_sin_filtro_devuelve_todas_con_resultado_null_si_no_evaluadas(base: sqlite3.Connection):
    tesis_id, corrida_id = _tesis(base, fecha="2026-11-08", senales=[_senal()])
    todas = observatorio_repo.listar_senales(base)
    assert len(todas) == 1
    assert todas[0]["tesis_id"] == tesis_id
    assert todas[0]["resultado"] is None


def test_listar_senales_filtra_por_tesis(base: sqlite3.Connection):
    tesis_1, _ = _tesis(base, fecha="2026-10-08", senales=[_senal(serie="ar.riesgo")])
    tesis_2, _ = _tesis(base, fecha="2026-11-08", senales=[_senal(serie="ar.ccl")])
    solo_2 = observatorio_repo.listar_senales(base, tesis_id=tesis_2)
    assert len(solo_2) == 1
    assert solo_2[0]["tesis_id"] == tesis_2


def test_listar_senales_filtra_por_estado_pendiente_y_evaluado(base: sqlite3.Connection):
    tesis_id, corrida_id = _tesis(base, fecha="2026-11-08", senales=[_senal()])
    senal_id = base.execute("SELECT id FROM senales WHERE tesis_id=?", (tesis_id,)).fetchone()[0]

    pendientes = observatorio_repo.listar_senales(base, estado="pendiente")
    assert len(pendientes) == 1

    observatorio_repo.guardar_evaluacion_senal(
        base,
        senal_id=senal_id,
        corrida_id=corrida_id,
        version_metodo="v1",
        valor_inicio=1.0,
        valor_fin=2.0,
        cambio=1.0,
        sigma=0.1,
        cambio_en_sigmas=10.0,
        ventanas=24,
        resultado="cumplida",
        procedencia={},
    )
    pendientes_despues = observatorio_repo.listar_senales(base, estado="pendiente")
    assert pendientes_despues == []
    cumplidas = observatorio_repo.listar_senales(base, estado="cumplida")
    assert len(cumplidas) == 1
    assert cumplidas[0]["resultado"] == "cumplida"


def test_leer_tesis_de_corrida_devuelve_la_propia_no_la_anterior(base: sqlite3.Connection):
    tesis_1, corrida_1 = _tesis(base, fecha="2026-10-08", senales=[_senal()])
    tesis_2, corrida_2 = _tesis(base, fecha="2026-11-08", senales=[_senal()])
    assert observatorio_repo.leer_tesis_de_corrida(base, corrida_2)["id"] == tesis_2
    assert observatorio_repo.leer_tesis_de_corrida(base, corrida_1)["id"] == tesis_1
    assert observatorio_repo.leer_tesis_de_corrida(base, 999999) is None


def test_leer_tesis_mas_reciente(base: sqlite3.Connection):
    assert observatorio_repo.leer_tesis_mas_reciente(base) is None
    _tesis(base, fecha="2026-10-08", senales=[_senal()])
    tesis_2, _ = _tesis(base, fecha="2026-11-08", senales=[_senal()])
    assert observatorio_repo.leer_tesis_mas_reciente(base)["id"] == tesis_2


def test_listar_resumen_tesis_respeta_limite_y_orden(base: sqlite3.Connection):
    _tesis(base, fecha="2026-09-08", senales=[_senal()])
    _tesis(base, fecha="2026-11-08", senales=[_senal()])
    _tesis(base, fecha="2026-10-08", senales=[_senal()])
    resumen = observatorio_repo.listar_resumen_tesis(base, limite=2)
    assert len(resumen) == 2
    assert [r["fecha"] for r in resumen] == ["2026-11-08", "2026-10-08"]
    assert resumen[0]["mapa_ejes"] == [{"eje": "AR-ACT", "estado": "estable", "conviccion": "media"}]
