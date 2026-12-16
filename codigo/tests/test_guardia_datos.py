"""Guardia: ninguna prueba toca los datos reales (`software/datos/`, `software/informes/`, `%APPDATA%/Inversor`)."""

from __future__ import annotations

import builtins
import os
import sqlite3
from pathlib import Path

import time_machine
from inversor.api import dependencias as deps
from inversor.nucleo import rutas

RAIZ = rutas.RAIZ


def _rutas_prohibidas() -> tuple[Path, ...]:
    rutas = [
        (RAIZ / "software" / "datos").resolve(),
        (RAIZ / "software" / "informes").resolve(),
    ]
    appdata = os.environ.get("APPDATA")
    if appdata:
        rutas.append((Path(appdata) / "Inversor").resolve())
    return tuple(rutas)


def _es_prohibida(ruta: object, prohibidas: tuple[Path, ...]) -> bool:
    if not isinstance(ruta, (str, os.PathLike)):
        return False
    texto = os.fspath(ruta)
    if texto == ":memory:" or texto.startswith("file::memory:"):
        return False
    try:
        resuelta = Path(texto).resolve()
    except OSError:
        return False
    return any(resuelta == p or p in resuelta.parents for p in prohibidas)


def test_rutas_de_prueba_estan_aisladas():
    prohibidas = _rutas_prohibidas()
    assert not _es_prohibida(rutas.DATOS, prohibidas), f"DATOS apunta a carpeta real: {rutas.DATOS}"
    assert not _es_prohibida(rutas.INFORMES, prohibidas), f"INFORMES apunta a carpeta real: {rutas.INFORMES}"


def test_corrida_no_abre_datos_ni_informes_reales(copia_base_sintetica, monkeypatch):
    prohibidas = _rutas_prohibidas()
    orig_open = builtins.open
    orig_connect = sqlite3.connect

    def open_vigilado(file, *args, **kwargs):
        if _es_prohibida(file, prohibidas):
            raise AssertionError(f"Intento de abrir archivo protegido: {file}")
        return orig_open(file, *args, **kwargs)

    def connect_vigilado(database, *args, **kwargs):
        if _es_prohibida(database, prohibidas):
            raise AssertionError(f"Intento de conectar a base protegida: {database}")
        return orig_connect(database, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", open_vigilado)
    monkeypatch.setattr(sqlite3, "connect", connect_vigilado)

    repo = deps.abrir_repositorio(copia_base_sintetica)
    try:
        with time_machine.travel("2026-12-08 15:00:00-03:00", tick=False):
            datos = deps.correr_mensual(repo, actualizar_datos=False, ia=False, log=lambda _: None, guardar=True)
        assert datos["recomendacion"]["filas"]
    finally:
        repo.cerrar()


def test_fixtures_observatorio_usan_ejemplo_inventado_sin_datos_reales():
    carpetas = (
        RAIZ / "codigo" / "tests" / "observatorio",
        RAIZ / "codigo" / "tests" / "contratos" / "noticias",
    )
    encontrados = 0
    for carpeta in carpetas:
        if not carpeta.is_dir():
            continue
        for archivo in sorted(carpeta.glob("test_*.py")):
            txt = archivo.read_text(encoding="utf-8")
            assert "software/datos" not in txt and "software\\datos" not in txt
            assert "software/informes" not in txt and "software\\informes" not in txt
            if ("<rss" in txt or "<feed" in txt) and "import " in txt:
                encontrados += 1
                assert "ejemplo inventado" in txt.lower(), (
                    f"{archivo.name} contiene un feed de prueba sin la marca 'ejemplo inventado' (15/05 §5.6)"
                )
    assert encontrados >= 4
