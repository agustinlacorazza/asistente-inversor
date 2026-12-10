"""Pruebas de Migración 13 (`dossiers`) y consultas de documentos/dossier en `observatorio_repo` (E25)."""

from __future__ import annotations

import hashlib
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

import pytest
from inversor.adaptadores.base import conexion, migraciones, observatorio_repo
from inversor.adaptadores.base.migraciones import MIGRACIONES
from inversor.dominio.observatorio.documento import DocumentoNormalizado, construir_huella_contenido
from inversor.nucleo.fechas import ZONA


def _doc(did: int, *, titulo: str, fuente: str, publicado: datetime, oficial: bool = False) -> DocumentoNormalizado:
    url = f"https://{fuente}.test/{did}"
    return DocumentoNormalizado(
        fuente=fuente,
        origen="feed",
        url=url,
        url_segura=True,
        huella_url=hashlib.sha256(url.encode("utf-8")).hexdigest(),
        titulo=titulo,
        resumen=f"Resumen de {titulo}.",
        texto="Texto oficial completo inventado." if oficial else None,
        idioma="es",
        ambito="nacional",
        oficial=oficial,
        publicado=publicado,
        marcas=(),
        huella_contenido=construir_huella_contenido(titulo, f"Resumen de {titulo}.", None),
    )


def test_migracion_12_a_13_crea_dossiers_inmutable(tmp_path: Path):
    bd = tmp_path / "m12.db"
    m_12 = [m for m in MIGRACIONES if m[0] <= 12]
    with mock.patch.object(conexion, "MIGRACIONES", m_12):
        b12 = conexion.abrir(bd)
        assert migraciones.version(b12) == 12
        b12.close()

    b13 = conexion.abrir(bd)
    try:
        assert migraciones.version(b13) >= 13
        dossier = {
            "version_dossier": "1",
            "version_clasificador": "vc1",
            "perfil": "normal",
            "desde": "2026-12-01T00:00:00+00:00",
            "hasta": "2026-12-08T15:00:00+00:00",
            "documentos": 2,
            "fuentes": 1,
            "agenda": [],
            "ejes": {},
            "huella": "abc123" * 10 + "abcd",
        }
        did1 = observatorio_repo.guardar_dossier(b13, dossier, corrida_id=None, ahora_iso="2026-12-08T15:01:00+00:00")
        did2 = observatorio_repo.guardar_dossier(b13, dossier, corrida_id=None, ahora_iso="2026-12-08T15:02:00+00:00")
        assert did1 == did2  # idempotente

        leido = observatorio_repo.leer_dossier_por_huella(b13, dossier["huella"])
        assert leido is not None
        assert leido["documentos"] == 2

        with pytest.raises(sqlite3.IntegrityError):
            b13.execute("DELETE FROM dossiers WHERE id=?", (did1,))
        with pytest.raises(sqlite3.IntegrityError):
            b13.execute("UPDATE dossiers SET huella='otra' WHERE id=?", (did1,))
    finally:
        b13.close()


def test_buscar_documentos_con_filtros_cursor_e_instrumentos(tmp_path: Path):
    base = conexion.abrir(tmp_path / "q.db")
    t0 = datetime(2026, 12, 5, 12, 0, tzinfo=ZONA)
    try:
        docs_pares = [
            (
                _doc(1, titulo="ejemplo inventado bcra tasa badlar", fuente="bcra", publicado=t0, oficial=True),
                {"ejes": [{"eje": "AR-MON", "puntaje": 8}], "instrumentos": ["AL30"], "entidades": ["BCRA"]},
            ),
            (
                _doc(
                    2, titulo="ejemplo inventado reservas y dolar", fuente="ambito", publicado=t0 + timedelta(hours=1)
                ),
                {"ejes": [{"eje": "AR-CAM", "puntaje": 6}], "instrumentos": ["GD30", "AL30"], "entidades": []},
            ),
            (
                _doc(
                    3,
                    titulo="ejemplo inventado fed tasas",
                    fuente="fed",
                    publicado=t0 + timedelta(hours=2),
                    oficial=True,
                ),
                {"ejes": [{"eje": "MU-FED", "puntaje": 9}], "instrumentos": ["SPY"], "entidades": ["Fed"]},
            ),
        ]
        observatorio_repo.guardar_lote_fuente(
            base, docs_pares, version_clasificador="v1", obtenido_iso="2026-12-05T18:00:00+00:00"
        )

        pagina1, sig = observatorio_repo.buscar_documentos(base, limite=2)
        assert len(pagina1) == 2
        assert sig is not None
        pagina2, sig2 = observatorio_repo.buscar_documentos(base, cursor=sig, limite=2)
        assert len(pagina2) == 1
        assert sig2 is None

        por_eje, _ = observatorio_repo.buscar_documentos(base, eje="AR-MON")
        assert len(por_eje) == 1
        assert por_eje[0]["fuente"] == "bcra"

        por_texto, _ = observatorio_repo.buscar_documentos(base, texto="badlar")
        assert len(por_texto) == 1

        por_inst = observatorio_repo.documentos_de_instrumento(
            base, "AL30", dias=90, ahora_dt=datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)
        )
        assert len(por_inst) == 2
    finally:
        base.close()
