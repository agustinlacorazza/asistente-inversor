"""Instancia única por carpeta de datos con Mutex de Windows e `instancia.json` (`10` §10, `16` §2.8)."""

from __future__ import annotations

import ctypes
import http.client
import json
import os
import socket
import sys
import tempfile
from pathlib import Path
from typing import Any

from inversor import __version__
from inversor.nucleo.fechas import ahora_utc
from inversor.nucleo.huella import huella_codigo

_ERROR_ALREADY_EXISTS = 183
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_STILL_ACTIVE = 259


def _kernel32() -> Any:
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_bool, ctypes.c_wchar_p]
    k32.CreateMutexW.restype = ctypes.c_void_p
    k32.ReleaseMutex.argtypes = [ctypes.c_void_p]
    k32.ReleaseMutex.restype = ctypes.c_bool
    k32.CloseHandle.argtypes = [ctypes.c_void_p]
    k32.CloseHandle.restype = ctypes.c_bool
    k32.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_bool, ctypes.c_uint32]
    k32.OpenProcess.restype = ctypes.c_void_p
    k32.GetExitCodeProcess.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]
    k32.GetExitCodeProcess.restype = ctypes.c_bool
    return k32


class MutexInstancia:
    """Exclusión mutua nombrada por huella de la carpeta `datos`."""

    def __init__(self, huella_datos: str, carpeta_local: Path | None = None) -> None:
        self.huella_datos = huella_datos
        self.nombre = f"Local\\Inversor.Instancia.{huella_datos}"
        self.carpeta_local = carpeta_local or Path(tempfile.gettempdir())
        self._handle: int | None = None
        self._archivo: Any = None

    def tomar(self) -> bool:
        if os.name == "nt":
            kernel32 = _kernel32()
            ctypes.set_last_error(0)
            handle = kernel32.CreateMutexW(None, True, self.nombre)
            if not handle:
                return False
            err = ctypes.get_last_error()
            if err == _ERROR_ALREADY_EXISTS:
                kernel32.CloseHandle(handle)
                return False
            self._handle = int(handle)
            return True

        self.carpeta_local.mkdir(parents=True, exist_ok=True)
        ruta = self.carpeta_local / f"instancia_{self.huella_datos}.lock"
        archivo = open(ruta, "a+b")
        try:
            import fcntl

            fcntl.flock(archivo, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            archivo.close()
            return False
        self._archivo = archivo
        return True

    def soltar(self) -> None:
        if os.name == "nt":
            if self._handle is not None:
                kernel32 = _kernel32()
                kernel32.ReleaseMutex(self._handle)
                kernel32.CloseHandle(self._handle)
                self._handle = None
            return
        if self._archivo is not None:
            self._archivo.close()
            self._archivo = None


def archivo_instancia(carpeta_local: Path) -> Path:
    return Path(carpeta_local) / "instancia.json"


def leer_instancia(carpeta_local: Path) -> dict[str, Any]:
    try:
        datos = json.loads(archivo_instancia(carpeta_local).read_text(encoding="utf-8"))
        return datos if isinstance(datos, dict) else {}
    except (OSError, ValueError, TypeError):
        return {}


def escribir_instancia(
    carpeta_local: Path,
    *,
    puerto: int,
    token_control: str,
    huella_datos: str,
    huella: str | None = None,
) -> Path:
    ruta = archivo_instancia(carpeta_local)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "pid": os.getpid(),
        "puerto": int(puerto),
        "version": __version__,
        "huella": huella or huella_codigo(),
        "token_control": token_control,
        "datos": huella_datos,
        "creado": ahora_utc().strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    ruta.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return ruta


def proceso_vivo(pid: int | None) -> bool:
    if not isinstance(pid, int) or pid <= 0:
        return False
    if os.name == "nt":
        kernel32 = _kernel32()
        handle = kernel32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
        if not handle:
            return False
        try:
            codigo = ctypes.c_uint32()
            if not kernel32.GetExitCodeProcess(handle, ctypes.byref(codigo)):
                return False
            return int(codigo.value) == _STILL_ACTIVE
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def pedir(
    puerto: int,
    metodo: str,
    ruta: str,
    cuerpo: dict[str, Any] | None = None,
    *,
    token_control: str | None = None,
    espera: float = 2.0,
) -> tuple[int, Any]:
    con = http.client.HTTPConnection("127.0.0.1", puerto, timeout=espera)
    try:
        cabeceras: dict[str, str] = {"Host": f"127.0.0.1:{puerto}"}
        if cuerpo is not None or metodo != "GET":
            cabeceras["Content-Type"] = "application/json"
            cabeceras["X-Inversor"] = "1"
        if token_control:
            cabeceras["X-Inversor-Control"] = token_control
        con.request(metodo, ruta, None if cuerpo is None else json.dumps(cuerpo), cabeceras)
        resp = con.getresponse()
        crudo = resp.read()
        return resp.status, (json.loads(crudo) if crudo else {})
    finally:
        con.close()


def salud(puerto: int) -> dict[str, Any] | None:
    """Consulta `/api/v1/salud` (con fallback a `/api/salud`) en `127.0.0.1:<puerto>`."""
    for ruta in ("/api/v1/salud", "/api/salud"):
        try:
            codigo, datos = pedir(puerto, "GET", ruta, espera=1.5)
        except (OSError, ValueError, http.client.HTTPException):
            continue
        if codigo == 200 and isinstance(datos, dict) and datos.get("app") == "inversor":
            return datos
    return None


def _puerto_escuchando(puerto: int) -> bool:
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1", puerto))
            return False
        except OSError:
            return True


def instancia_activa(
    carpeta_local: Path, puerto_habitual: int | None = None
) -> tuple[int, str | None, str | None] | None:
    """Devuelve `(puerto, token_control, huella_remota)` si hay un Inversor activo para estos datos, o None."""
    info = leer_instancia(carpeta_local)
    puerto_anotado = info.get("puerto")
    pid = info.get("pid")
    if isinstance(puerto_anotado, int) and puerto_anotado > 0:
        if pid is None or proceso_vivo(pid):
            datos_salud = salud(puerto_anotado)
            if datos_salud is not None:
                return puerto_anotado, info.get("token_control"), datos_salud.get("huella") or info.get("huella")
    if puerto_habitual and _puerto_escuchando(puerto_habitual):
        datos_salud = salud(puerto_habitual)
        if datos_salud is not None:
            return puerto_habitual, info.get("token_control"), datos_salud.get("huella")
    return None


def pedir_cierre(puerto: int, token_control: str | None) -> str | None:
    """Devuelve `'cerrando'`, `'ocupado'`, `'no_sabe'` o `None` si no respondió."""
    if not token_control:
        return "no_sabe"
    try:
        codigo, _ = pedir(puerto, "POST", "/api/v1/app/cierre", {}, token_control=token_control, espera=5.0)
    except (ValueError, KeyError, TypeError):
        return "no_sabe"
    except (OSError, http.client.HTTPException):
        return None
    return {200: "cerrando", 409: "ocupado"}.get(codigo, "no_sabe")


def avisar_mostrar(puerto: int, generar: bool, token_control: str | None) -> str:
    """Pide traer la ventana al frente y (opcionalmente) iniciar informe."""
    if not token_control:
        return f"http://127.0.0.1:{puerto}"
    codigo, resp = pedir(
        puerto,
        "POST",
        "/api/v1/app/mostrar",
        {"generar": bool(generar)},
        token_control=token_control,
        espera=5.0,
    )
    if codigo == 200 and isinstance(resp, dict) and resp.get("url"):
        return str(resp["url"])
    return f"http://127.0.0.1:{puerto}"


def es_inversor(puerto: int) -> bool:
    return salud(puerto) is not None


def version_propia_sin_consola_windows() -> str:
    return sys.executable
