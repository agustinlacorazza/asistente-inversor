"""Configuración común de pytest: carpetas temporales, bloqueo de red y perfiles de Hypothesis."""

import os
import shutil
import socket
import tempfile
import time_machine
from pathlib import Path

import pytest
from hypothesis import settings

# Si se ejecuta directo con pytest (sin importar `tests` antes), aislar datos e informes en carpeta temporal.
if "INVERSOR_DATOS" not in os.environ or "INVERSOR_INFORMES" not in os.environ:
    _CARPETA_PYTEST = tempfile.mkdtemp(prefix="inversor-pytest-")
    os.environ.setdefault("INVERSOR_DATOS", os.path.join(_CARPETA_PYTEST, "datos"))
    os.environ.setdefault("INVERSOR_INFORMES", os.path.join(_CARPETA_PYTEST, "informes"))
    import atexit

    atexit.register(shutil.rmtree, _CARPETA_PYTEST, ignore_errors=True)

settings.register_profile("rapido", max_examples=50, database=None)
settings.register_profile("completo", max_examples=500, database=None)
settings.load_profile(os.environ.get("HYPOTHESIS_PROFILE", "rapido"))

_DESTINOS_LOCALES = {"127.0.0.1", "::1", "localhost", "", "0.0.0.0"}


def pytest_addoption(parser):
    parser.addoption("--actualizar-golden", action="store_true", help="Regenera las instantáneas golden master.")


@pytest.fixture(scope="session")
def base_sintetica_ruta(tmp_path_factory):
    """Genera una sola vez por sesión la base SQLite sintética (15 años) con fecha congelada."""
    from tests.datos_sinteticos.generar import crear_base_sintetica

    ruta = tmp_path_factory.mktemp("sintetica") / "sintetica.db"
    with time_machine.travel("2026-12-08 15:00:00-03:00", tick=False):
        base = crear_base_sintetica(ruta)
        base.close()
    return ruta


@pytest.fixture
def copia_base_sintetica(base_sintetica_ruta, tmp_path):
    """Copia aislada de la base sintética en SQLite para cada prueba."""
    destino = tmp_path / "inversor.db"
    shutil.copy2(base_sintetica_ruta, destino)
    return Path(destino)


@pytest.fixture(autouse=True)
def _bloquear_red_en_pruebas(request, monkeypatch):
    """Impide conexiones salientes salvo en pruebas marcadas con `@pytest.mark.red`."""
    if request.node.get_closest_marker("red") is not None:
        return

    original = socket.socket.connect

    def connect_seguro(self, address):
        host = address[0] if isinstance(address, tuple) and address else None
        if isinstance(host, bytes):
            host = host.decode("ascii", "ignore")
        if host not in _DESTINOS_LOCALES:
            raise AssertionError(f"Red bloqueada durante las pruebas: intento de conexión a {address!r}")
        return original(self, address)

    monkeypatch.setattr(socket.socket, "connect", connect_seguro)
