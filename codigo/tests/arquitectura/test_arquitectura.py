"""Pruebas estructurales de arquitectura en capas, límites de tamaño y aislamiento."""

from __future__ import annotations

import ast
import os
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
INVERSOR = RAIZ / "codigo" / "inversor"

PROHIBIDOS_ES = {
    "sqlite3",
    "httpx",
    "httpx2",
    "urllib",
    "socket",
    "keyring",
    "webview",
    "fastapi",
    "subprocess",
    "velopack",
}

MODULOS_PLANOS_VIEJOS = (
    "agentes.py",
    "analitica.py",
    "backtest.py",
    "cartera.py",
    "comun.py",
    "db.py",
    "escenarios.py",
    "escritorio.py",
    "expectativas.py",
    "fuentes.py",
    "gestion_planes.py",
    "informe.py",
    "ingesta.py",
    "mercado_plan.py",
    "perfil.py",
    "pipeline.py",
    "planes.py",
    "planes_config.py",
    "planificador.py",
    "proveedores.py",
    "proyecciones.py",
    "renta_fija.py",
    "riesgo.py",
    "secretos.py",
    "seguimiento_planes.py",
    "servidor.py",
    "validacion.py",
    "vigia.py",
    "acceso_directo.ps1",
)


def _imports_de(ruta: Path) -> set[str]:
    arbol = ast.parse(ruta.read_text(encoding="utf-8"), filename=str(ruta))
    nombres: set[str] = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            for alias in nodo.names:
                nombres.add(alias.name.split(".")[0])
                nombres.add(alias.name)
        elif isinstance(nodo, ast.ImportFrom) and nodo.module:
            nombres.add(nodo.module.split(".")[0])
            nombres.add(nodo.module)
    return nombres


def test_archivos_de_dominio_respetan_limite_de_400_lineas():
    excesos = []
    for archivo in sorted((INVERSOR / "dominio").rglob("*.py")):
        lineas = len(archivo.read_text(encoding="utf-8").splitlines())
        if lineas > 400:
            excesos.append(f"{archivo.relative_to(RAIZ)}: {lineas} líneas")
    assert not excesos, "Archivos de dominio superan 400 líneas:\n" + "\n".join(excesos)


def test_dominio_y_nucleo_no_importan_es_ni_config_carga():
    for carpeta in ("dominio", "nucleo"):
        for archivo in sorted((INVERSOR / carpeta).rglob("*.py")):
            imports = _imports_de(archivo)
            prohibidos = imports & PROHIBIDOS_ES
            assert not prohibidos, f"{archivo.relative_to(RAIZ)} importa módulos de E/S: {sorted(prohibidos)}"
            if carpeta == "dominio":
                assert "inversor.config.carga" not in imports, (
                    f"{archivo.relative_to(RAIZ)} importa inversor.config.carga"
                )
            arbol = ast.parse(archivo.read_text(encoding="utf-8"), filename=str(archivo))
            for nodo in ast.walk(arbol):
                if isinstance(nodo, ast.Call) and isinstance(nodo.func, ast.Name) and nodo.func.id == "open":
                    raise AssertionError(f"{archivo.relative_to(RAIZ)} usa open() directo")


def test_fuentes_sin_globales_mutables():
    for archivo in sorted((INVERSOR / "adaptadores" / "fuentes").rglob("*.py")):
        arbol = ast.parse(archivo.read_text(encoding="utf-8"), filename=str(archivo))
        for nodo in arbol.body:
            if isinstance(nodo, ast.Assign):
                for target in nodo.targets:
                    if isinstance(target, ast.Name) and target.id == "viejos":
                        raise AssertionError(f"{archivo.relative_to(RAIZ)} conserva global mutable 'viejos'")


def test_no_quedan_modulos_planos_viejos():
    presentes = [nombre for nombre in MODULOS_PLANOS_VIEJOS if (INVERSOR / nombre).exists()]
    assert not presentes, f"Quedan módulos planos viejos: {presentes}"


def test_contratos_import_linter():
    env = dict(os.environ)
    res = subprocess.run(
        ["lint-imports"],
        cwd=str(RAIZ),
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert res.returncode == 0, f"lint-imports falló:\n{res.stdout}\n{res.stderr}"
