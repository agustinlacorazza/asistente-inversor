# -*- mode: python ; coding: utf-8 -*-
"""Especificación PyInstaller de Inversor (`10` §5): one-dir, sin consola, sin UPX."""

import os
from pathlib import Path
from PyInstaller.utils.hooks import collect_all, collect_data_files, collect_submodules

RAIZ = Path(SPECPATH).resolve().parent
NOMBRE_PAQUETE = os.environ.get("INVERSOR_PACK_NAME", "Inversor")
ARCHIVO_VERSION = os.environ.get("INVERSOR_VERSION_FILE", "")
RUTA_TERCEROS = Path(os.environ.get("INVERSOR_TERCEROS", RAIZ / "build" / "TERCEROS.txt"))

datos = [
    (str(RAIZ / "software" / "web"), "web"),
    (str(RAIZ / "codigo" / "config"), "config"),
    (str(RAIZ / "software" / "iconos"), "iconos"),
    (str(RAIZ / "NOVEDADES.md"), "."),
    (str(RAIZ / "empaquetado" / "actualizaciones.json"), "."),
]
if RUTA_TERCEROS.is_file():
    datos.append((str(RUTA_TERCEROS), "."))

binarios = []
ocultos = [
    "uvicorn.logging",
    "uvicorn.loops",
    "uvicorn.loops.auto",
    "uvicorn.protocols",
    "uvicorn.protocols.http",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.http.h11_impl",
    "uvicorn.lifespan",
    "uvicorn.lifespan.off",
    "inversor.escritorio.principal",
]

for paquete in ("webview", "velopack"):
    d, b, h = collect_all(paquete)
    datos += d
    binarios += b
    ocultos += h

for paquete_datos in ("certifi", "tzdata"):
    datos += collect_data_files(paquete_datos)

for paquete_sub in ("keyring.backends", "anthropic", "openai", "google.genai", "pydantic"):
    ocultos += collect_submodules(paquete_sub)

a = Analysis(
    [str(RAIZ / "empaquetado" / "entrada.py")],
    pathex=[str(RAIZ / "codigo"), str(RAIZ)],
    binaries=binarios,
    datas=datos,
    hiddenimports=ocultos,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "PyQt5", "PyQt6", "PySide2", "PySide6", "matplotlib"],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=NOMBRE_PAQUETE,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    icon=str(RAIZ / "software" / "iconos" / "inversor.ico"),
    version=ARCHIVO_VERSION or None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name=NOMBRE_PAQUETE,
)
