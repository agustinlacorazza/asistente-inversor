"""Almacén de credenciales en el Administrador de credenciales de Windows (`keyring` + DPAPI, `09` §7, D-38)."""

from __future__ import annotations

import hashlib
import os
from typing import Any

from inversor.nucleo.errores import ErrorConfiguracion, ErrorSecretos
from inversor.nucleo.registro import registrar_secreto

SERVICIO = "Inversor"
NOMBRES_PERMITIDOS = frozenset(
    {
        "ia.gemini",
        "ia.claude",
        "ia.openai",
        "ia.openrouter",
        "ppi.prueba.publica",
        "ppi.prueba.privada",
        "ppi.real.publica",
        "ppi.real.privada",
        "app.pin",
    }
)

_ENTORNO_POR_PROVEEDOR = {
    "gemini": ("GEMINI_API_KEY",),
    "claude": ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"),
    "openai": ("OPENAI_API_KEY",),
    "openrouter": ("OPENROUTER_API_KEY",),
}


def validar_secreto_texto(valor: str) -> str:
    """Valida rango 8..1000 caracteres y ausencia de espacios o saltos (`16` S-09)."""
    if not isinstance(valor, str) or any(ch.isspace() for ch in valor):
        raise ErrorConfiguracion("La clave no puede contener espacios ni saltos de línea.")
    if not (8 <= len(valor) <= 1000):
        raise ErrorConfiguracion("La clave debe tener entre 8 y 1000 caracteres.")
    return valor


def verificar_backend_windows(*, backend_actual: Any | None = None) -> Any:
    """Fija y verifica `WinVaultKeyring` explícito; nunca cae a un almacén en texto plano (`16` D-38)."""
    import keyring

    if backend_actual is not None:
        if type(backend_actual).__name__ != "WinVaultKeyring":
            raise ErrorSecretos(
                f"Backend de credenciales no permitido ({type(backend_actual).__name__}); se requiere WinVaultKeyring."
            )
        return backend_actual

    if os.name == "nt":
        from keyring.backends import Windows as kb_win

        inst = kb_win.WinVaultKeyring()
        keyring.set_keyring(inst)
        activo = keyring.get_keyring()
        if not isinstance(activo, kb_win.WinVaultKeyring):
            raise ErrorSecretos("No se pudo activar WinVaultKeyring del Administrador de credenciales de Windows.")
        return activo

    raise ErrorSecretos("El Administrador de credenciales de Windows solo está disponible en Windows.")


def huella_clave(valor: str) -> str:
    """Huella corta estable de una clave para cuotas y caché sin exponer el secreto (`15` §6.1)."""
    return hashlib.sha256(valor.encode("utf-8")).hexdigest()[:12]


class AlmacenCredenciales:
    """Puerta única al Administrador de credenciales sin caché global de secretos (`09` §7.1)."""

    def __init__(self, *, backend: Any | None = None, servicio: str = SERVICIO) -> None:
        self._backend_inyectado = backend
        self._servicio = servicio

    def _backend(self) -> Any:
        if self._backend_inyectado is not None:
            return self._backend_inyectado
        return verificar_backend_windows()

    def _validar_nombre(self, nombre: str) -> str:
        if nombre not in NOMBRES_PERMITIDOS:
            raise ErrorConfiguracion(f"Nombre de credencial no permitido: {nombre}")
        return nombre

    def guardar_secreto(self, nombre: str, valor: str, *, validar_formato: bool = True) -> None:
        self._validar_nombre(nombre)
        if validar_formato:
            validar_secreto_texto(valor)
        registrar_secreto(valor)
        backend = self._backend()
        backend.set_password(self._servicio, nombre, valor)
        verif = backend.get_password(self._servicio, nombre)
        if verif != valor:
            try:
                backend.delete_password(self._servicio, nombre)
            except Exception:
                pass
            raise ErrorSecretos(f"No se pudo verificar la credencial {nombre} en el Administrador de Windows.")

    def leer_secreto(self, nombre: str) -> str | None:
        self._validar_nombre(nombre)
        valor = self._backend().get_password(self._servicio, nombre)
        if valor is not None:
            registrar_secreto(valor)
        return str(valor) if valor is not None else None

    def borrar_secreto(self, nombre: str) -> None:
        self._validar_nombre(nombre)
        backend = self._backend()
        try:
            if backend.get_password(self._servicio, nombre) is not None:
                backend.delete_password(self._servicio, nombre)
        except Exception:
            pass

    def guardar_clave_ia(self, proveedor: str, clave: str) -> None:
        self.guardar_secreto(f"ia.{proveedor}", clave, validar_formato=True)

    def leer_clave_ia(self, proveedor: str) -> str | None:
        if proveedor == "local":
            return None
        return self.leer_secreto(f"ia.{proveedor}")

    def borrar_clave_ia(self, proveedor: str) -> None:
        if proveedor == "local":
            return
        self.borrar_secreto(f"ia.{proveedor}")

    def resolver_clave_ia(
        self, proveedor: str, *, sesion_ant_disponible: bool = False
    ) -> tuple[str | None, str | None]:
        """Orden `06` §7.1: almacén -> variables de entorno -> sesión `ant` (solo Claude)."""
        if proveedor == "local":
            return None, None
        guardada = self.leer_clave_ia(proveedor)
        if guardada:
            return guardada, "almacen"
        for var in _ENTORNO_POR_PROVEEDOR.get(proveedor, ()):
            val = (os.environ.get(var) or "").strip()
            if val:
                registrar_secreto(val)
                return val, "entorno"
        if proveedor == "claude" and sesion_ant_disponible:
            return None, "sesion_ant"
        return None, None

    def guardar_pin_hash(self, valor_codificado: str) -> None:
        self.guardar_secreto("app.pin", valor_codificado, validar_formato=False)

    def leer_pin_hash(self) -> str | None:
        return self.leer_secreto("app.pin")

    def borrar_pin_y_broker(self) -> None:
        for nombre in ("app.pin", "ppi.prueba.publica", "ppi.prueba.privada", "ppi.real.publica", "ppi.real.privada"):
            self.borrar_secreto(nombre)

    def borrar_todo(self) -> None:
        for nombre in NOMBRES_PERMITIDOS:
            self.borrar_secreto(nombre)
