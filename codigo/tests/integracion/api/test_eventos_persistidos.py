"""Todo tipo de evento de la API se puede emitir: o se guarda en la base, o es transitorio."""

from __future__ import annotations

from pathlib import Path

import pytest
from inversor.adaptadores.base import RepositorioSQLite
from inversor.api.esquemas.trabajos import TipoEvento
from inversor.aplicacion.trabajos import GestorTrabajos


@pytest.mark.parametrize("tipo", [t.value for t in TipoEvento])
def test_emitir_cada_tipo_de_evento_no_falla(tmp_path: Path, tipo: str) -> None:
    bd = tmp_path / "inversor.db"
    repo = RepositorioSQLite.abrir(bd)
    repo.crear_trabajo("t1", "analisis_ia", "ia", {})
    repo.cerrar()
    gestor = GestorTrabajos(lambda: RepositorioSQLite.abrir(bd))
    try:
        assert gestor.emitir_evento("t1", tipo, "paso", {"texto": "x"})["tipo"] == tipo
    finally:
        gestor.cerrar()
