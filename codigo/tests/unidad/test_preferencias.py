import tempfile
from pathlib import Path

from inversor.adaptadores.base.adaptador import RepositorioSQLite
from inversor.adaptadores.base.preferencias import clave_valida


def test_aviso_legal_version_es_una_preferencia_valida():
    assert clave_valida("aviso_legal_version")


def test_aviso_legal_version_persiste_y_se_puede_leer():
    with tempfile.TemporaryDirectory() as tmp:
        bd = Path(tmp) / "inversor.db"
        repo = RepositorioSQLite.abrir(bd)
        try:
            assert repo.leer_preferencias().get("aviso_legal_version") is None
            repo.guardar_preferencia("aviso_legal_version", "1")
            assert repo.leer_preferencias()["aviso_legal_version"] == "1"
        finally:
            repo.cerrar()
