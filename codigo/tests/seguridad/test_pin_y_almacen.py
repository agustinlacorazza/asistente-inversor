"""Pruebas de seguridad de almacén Windows (`keyring`), longitud de secretos y PIN `scrypt` (S-06..S-09, D-38)."""

from __future__ import annotations

import os
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from inversor.adaptadores.base import RepositorioSQLite
from inversor.adaptadores.secretos.almacen_windows import AlmacenCredenciales, verificar_backend_windows
from inversor.api.app import crear_app
from inversor.aplicacion.seguridad_pin import DemasiadosIntentosSeguridad, PinIncorrecto, ServicioPIN
from inversor.nucleo.errores import ErrorConfiguracion, ErrorSecretos


class _KeyringMemoria:
    def __init__(self) -> None:
        self.datos: dict[tuple[str, str], str] = {}

    def get_password(self, service: str, username: str) -> str | None:
        return self.datos.get((service, username))

    def set_password(self, service: str, username: str, password: str) -> None:
        self.datos[(service, username)] = password

    def delete_password(self, service: str, username: str) -> None:
        self.datos.pop((service, username), None)


def test_backend_explicito_rechaza_texto_plano():
    class PlaintextKeyring:
        pass

    with pytest.raises(ErrorSecretos):
        verificar_backend_windows(backend_actual=PlaintextKeyring())


@pytest.mark.skipif(os.name != "nt", reason="WinVaultKeyring solo existe en Windows")
def test_winvault_keyring_en_windows():
    import keyring.backends.Windows as kb_win

    backend = verificar_backend_windows()
    assert isinstance(backend, kb_win.WinVaultKeyring)


def test_validacion_claves_tamano_y_sin_espacios():
    almacen = AlmacenCredenciales(backend=_KeyringMemoria())
    with pytest.raises(ErrorConfiguracion):
        almacen.guardar_clave_ia("openai", "corta")
    with pytest.raises(ErrorConfiguracion):
        almacen.guardar_clave_ia("openai", "sk con espacio 1234")
    with pytest.raises(ErrorConfiguracion):
        almacen.guardar_clave_ia("openai", "sk-1234567890\nlinea")
    with pytest.raises(ErrorConfiguracion):
        almacen.guardar_clave_ia("openai", "x" * 1001)

    almacen.guardar_clave_ia("openai", "sk-valid-key-123456")
    assert almacen.leer_clave_ia("openai") == "sk-valid-key-123456"
    almacen.borrar_clave_ia("openai")
    assert almacen.leer_clave_ia("openai") is None


def test_pin_scrypt_bloqueo_y_olvido_en_contadores_seguridad():
    with tempfile.TemporaryDirectory() as tmp:
        bd = Path(tmp) / "inversor.db"
        repo0 = RepositorioSQLite.abrir(bd)
        repo0.cerrar()

        kr = _KeyringMemoria()
        almacen = AlmacenCredenciales(backend=kr)
        almacen.guardar_secreto("ppi.real.publica", "pub-real-123456")
        ahora_ref = [datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)]

        srv = ServicioPIN(
            almacen=almacen,
            repo_factory=lambda: RepositorioSQLite.abrir(bd),
            ahora_fn=lambda: ahora_ref[0],
        )
        assert srv.estado()["configurado"] is False

        with pytest.raises(ErrorConfiguracion):
            srv.definir_pin(None, "12345")  # menor a 6

        srv.definir_pin(None, "MiPinSecreto")
        assert srv.estado()["configurado"] is True
        # Nunca guarda el PIN en claro
        raw_pin = kr.get_password("Inversor", "app.pin")
        assert raw_pin and "MiPinSecreto" not in raw_pin and raw_pin.startswith("scrypt$")

        assert srv.verificar_pin("MiPinSecreto") is True
        for _ in range(4):
            with pytest.raises(PinIncorrecto):
                srv.verificar_pin("OtraCosa")
        with pytest.raises(DemasiadosIntentosSeguridad) as exc1:
            srv.verificar_pin("OtraCosa")
        assert exc1.value.reintentar_en_s == 30

        # Aún pasando 29 s sigue bloqueado; a los 31 s libera, pero un nuevo fallo duplica a 60 s
        ahora_ref[0] += timedelta(seconds=29)
        with pytest.raises(DemasiadosIntentosSeguridad):
            srv.verificar_pin("MiPinSecreto")
        ahora_ref[0] += timedelta(seconds=2)
        with pytest.raises(DemasiadosIntentosSeguridad) as exc2:
            srv.verificar_pin("OtraCosa")
        assert exc2.value.reintentar_en_s == 60

        # Olvido de PIN exige BORRAR, borra app.pin y claves PPI y queda en auditoría
        with pytest.raises(ErrorConfiguracion):
            srv.olvido_pin("olvidar")
        srv.olvido_pin("BORRAR")
        assert srv.estado()["configurado"] is False
        assert kr.get_password("Inversor", "ppi.real.publica") is None

        repo_chk = RepositorioSQLite.abrir(bd)
        try:
            acciones = [a["accion"] for a in repo_chk.listar_auditoria()]
            assert "seguridad.pin_olvidado" in acciones
        finally:
            repo_chk.cerrar()


def test_preferencias_no_dejan_tocar_contadores_seguridad():
    with tempfile.TemporaryDirectory() as tmp:
        bd = Path(tmp) / "inversor.db"
        repo0 = RepositorioSQLite.abrir(bd)
        repo0.cerrar()
        app = crear_app(puerto=8765, abrir_repo=lambda: RepositorioSQLite.abrir(bd))
        cliente = TestClient(app, base_url="http://127.0.0.1:8765")
        cab = {
            "Host": "127.0.0.1:8765",
            "Origin": "http://127.0.0.1:8765",
            "Sec-Fetch-Site": "same-origin",
            "X-Inversor": "1",
        }
        cliente.post("/api/v1/sesion", json={"k": app.state.inversor.sesion.secreto_inicial}, headers=cab)
        resp = cliente.put(
            "/api/v1/preferencias/contadores_seguridad",
            json={"valor": {"intentos_fallidos": 0}},
            headers=cab,
        )
        assert resp.status_code == 422
