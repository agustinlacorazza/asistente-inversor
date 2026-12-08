"""Configuración común de pytest: carpetas temporales, bloqueo de red y perfiles de Hypothesis."""

import os
import shutil
import socket
import tempfile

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
