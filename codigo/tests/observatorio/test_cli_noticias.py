"""Pruebas de CLI `inversor noticias actualizar` y `inversor noticias estado` (`15/06` §4)."""

from __future__ import annotations

from pathlib import Path

import pytest
from inversor import __main__ as cli
from inversor.adaptadores.base import RepositorioSQLite
from inversor.api import dependencias as deps


def test_cli_noticias_actualizar_pasa_flags_e_imprime_resumen(tmp_path: Path, monkeypatch, capsys):
    bd = tmp_path / "cli_not.db"
    RepositorioSQLite.abrir(bd).cerrar()
    recibido: dict[str, object] = {}

    def fake_abrir_repo(ruta=None):
        return RepositorioSQLite.abrir(ruta or bd)

    def fake_ingestar(_repo, *, fuente_id=None, completo=False, **_kwargs):
        recibido["fuente_id"] = fuente_id
        recibido["completo"] = completo
        return {
            "omitida_por_enfriamiento": False,
            "cancelada": False,
            "fuentes_procesadas": 1,
            "fuentes_ok": 1,
            "fuentes_fallidas": 0,
            "nuevos": 3,
            "correcciones": 1,
            "duplicados": 2,
            "purgados": 0,
            "avisos": [],
        }

    monkeypatch.setattr(deps, "abrir_repositorio", fake_abrir_repo)
    monkeypatch.setattr(deps, "ingestar_noticias_ahora", fake_ingestar)

    cli.main(["noticias", "actualizar", "--fuente", "bcra_prensa", "--completo"])
    salida = capsys.readouterr().out
    assert recibido == {"fuente_id": "bcra_prensa", "completo": True}
    assert "3 nuevos" in salida
    assert "1 correcciones" in salida


def test_cli_noticias_estado_sobre_base_limpia(tmp_path: Path, monkeypatch, capsys):
    bd = tmp_path / "cli_estado.db"
    RepositorioSQLite.abrir(bd).cerrar()

    def fake_abrir_repo(ruta=None):
        return RepositorioSQLite.abrir(ruta or bd)

    monkeypatch.setattr(deps, "abrir_repositorio", fake_abrir_repo)
    cli.main(["noticias", "estado"])
    salida = capsys.readouterr().out
    assert "Documentos guardados: 0" in salida
    assert "Ultima ingesta: s/d" in salida


def test_cli_noticias_fuente_invalida_sale_con_codigo_2(tmp_path: Path, monkeypatch, capsys):
    bd = tmp_path / "cli_err.db"
    RepositorioSQLite.abrir(bd).cerrar()

    def fake_abrir_repo(ruta=None):
        return RepositorioSQLite.abrir(ruta or bd)

    def fake_error(_repo, **_kwargs):
        raise ValueError("Fuente 'no_existe' no encontrada en el catálogo.")

    monkeypatch.setattr(deps, "abrir_repositorio", fake_abrir_repo)
    monkeypatch.setattr(deps, "ingestar_noticias_ahora", fake_error)

    with pytest.raises(SystemExit) as exc:
        cli.main(["noticias", "actualizar", "--fuente", "no_existe"])
    assert exc.value.code == 2
    err = capsys.readouterr().err
    assert "no_existe" in err


def test_cli_noticias_dossier_json_y_texto(tmp_path: Path, monkeypatch, capsys):
    bd = tmp_path / "cli_dos.db"
    RepositorioSQLite.abrir(bd).cerrar()

    def fake_abrir_repo(ruta=None):
        return RepositorioSQLite.abrir(ruta or bd)

    monkeypatch.setattr(deps, "abrir_repositorio", fake_abrir_repo)
    cli.main(["noticias", "dossier", "--perfil", "compacto", "--json"])
    salida_json = capsys.readouterr().out
    assert '"perfil": "compacto"' in salida_json
    assert '"huella"' in salida_json

    cli.main(["noticias", "dossier"])
    salida_txt = capsys.readouterr().out
    assert "Dossier (normal)" in salida_txt
    assert "Huella:" in salida_txt


def test_cli_noticias_seguimiento_json_y_texto(tmp_path: Path, monkeypatch, capsys):
    bd = tmp_path / "cli_seg.db"
    RepositorioSQLite.abrir(bd).cerrar()

    def fake_abrir_repo(ruta=None):
        return RepositorioSQLite.abrir(ruta or bd)

    def fake_evaluar(_repo, *, fecha_corrida=None):
        return {"version_metodo": "abc123", "evaluadas": 2, "pendientes": 3}

    monkeypatch.setattr(deps, "abrir_repositorio", fake_abrir_repo)
    monkeypatch.setattr(deps, "evaluar_seguimiento_ahora", fake_evaluar)

    cli.main(["noticias", "seguimiento", "--json"])
    salida_json = capsys.readouterr().out
    assert '"evaluadas": 2' in salida_json

    cli.main(["noticias", "seguimiento"])
    salida_txt = capsys.readouterr().out
    assert "Señales evaluadas: 2/3" in salida_txt
