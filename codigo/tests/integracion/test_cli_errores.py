"""Pruebas de errores de configuración en CLI: sin traza de Python y código de salida 2."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]


def test_cli_con_perfil_invalido_sale_con_codigo_2_sin_traceback(tmp_path: Path):
    datos = tmp_path / "datos"
    informes = tmp_path / "informes"
    datos.mkdir()
    informes.mkdir()
    (datos / "perfil_usuario.json").write_text('{"asignacion": {"pesos": 95}}', encoding="utf-8")

    env = dict(os.environ)
    env["INVERSOR_DATOS"] = str(datos)
    env["INVERSOR_INFORMES"] = str(informes)
    res = subprocess.run(
        [sys.executable, "-m", "inversor", "mensual", "--sin-bajar"],
        cwd=str(RAIZ / "codigo"),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )
    assert res.returncode == 2
    assert "Traceback" not in res.stderr
    assert "Traceback" not in res.stdout
    assert "perfil_usuario.json" in res.stderr


def test_cli_con_planes_invalido_sale_con_codigo_2_sin_traceback(tmp_path: Path):
    datos = tmp_path / "datos"
    informes = tmp_path / "informes"
    datos.mkdir()
    informes.mkdir()
    (datos / "planes_usuario.json").write_text('{"nivel_cvar": 5}', encoding="utf-8")

    env = dict(os.environ)
    env["INVERSOR_DATOS"] = str(datos)
    env["INVERSOR_INFORMES"] = str(informes)
    res = subprocess.run(
        [sys.executable, "-m", "inversor", "plan", "--sin-bajar"],
        cwd=str(RAIZ / "codigo"),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )
    assert res.returncode == 2
    assert "Traceback" not in res.stderr
    assert "planes_usuario.json" in res.stderr
