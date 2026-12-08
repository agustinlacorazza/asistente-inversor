"""Prueba de humo de factibilidad en carpeta temporal (%TEMP%/inversor-humo/).

Comprueba con la versión actual de Python:
1. Ventana nativa de pywebview con servidor HTTP local y cierre automático a los 3 s.
2. keyring con backend explícito WinVaultKeyring (16 D-38), guardando, leyendo y borrando InversorPrueba/humo.
3. Empaquetado con PyInstaller de un ejecutable que importa numpy, scipy, keyring y webview.
"""

from __future__ import annotations

import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path


def _carpeta_humo() -> Path:
    base = Path(tempfile.gettempdir()) / "inversor-humo"
    base.mkdir(parents=True, exist_ok=True)
    return base


def _probar_ventana() -> str:
    import webview

    class Manejador(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            cuerpo = b"<!doctype html><html><body><h1>Inversor Humo</h1></body></html>"
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(cuerpo)))
            self.end_headers()
            self.wfile.write(cuerpo)

        def log_message(self, format: str, *args: object) -> None:
            return

    servidor = HTTPServer(("127.0.0.1", 0), Manejador)
    puerto = servidor.server_address[1]
    hilo_http = threading.Thread(target=servidor.serve_forever, daemon=True)
    hilo_http.start()
    try:
        ventana = webview.create_window("Inversor · humo", f"http://127.0.0.1:{puerto}", width=480, height=320)

        def cerrar_despues(v: object) -> None:
            time.sleep(3.0)
            v.destroy()

        webview.start(cerrar_despues, ventana)
        return "ok"
    finally:
        servidor.shutdown()
        servidor.server_close()


def _probar_keyring() -> str:
    import keyring
    from keyring.backends.Windows import WinVaultKeyring

    keyring.set_keyring(WinVaultKeyring())
    activo = keyring.get_keyring()
    if type(activo) is not WinVaultKeyring:
        return f"error: backend inesperado {type(activo).__name__}"
    servicio, usuario = "InversorPrueba", "humo"
    valor = f"humo-{secrets.token_hex(12)}"
    keyring.set_password(servicio, usuario, valor)
    try:
        leido = keyring.get_password(servicio, usuario)
        if leido != valor:
            return "error: lo leído no coincide con lo guardado"
    finally:
        try:
            keyring.delete_password(servicio, usuario)
        except Exception:
            pass
    if keyring.get_password(servicio, usuario) is not None:
        return "error: la credencial de prueba no se borró"
    return "ok"


def _probar_empaquetado(carpeta: Path) -> str:
    trabajo = carpeta / "pyinstaller"
    if trabajo.exists():
        shutil.rmtree(trabajo, ignore_errors=True)
    trabajo.mkdir(parents=True, exist_ok=True)
    script = trabajo / "hola.py"
    script.write_text(
        "import keyring\n"
        "import numpy\n"
        "import scipy\n"
        "import webview\n"
        "print('OK', numpy.__version__, scipy.__version__)\n",
        encoding="utf-8",
    )
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onedir",
        "--name",
        "HumoHola",
        "--distpath",
        str(trabajo / "dist"),
        "--workpath",
        str(trabajo / "build"),
        "--specpath",
        str(trabajo),
        str(script),
    ]
    comp = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if comp.returncode != 0:
        return f"error pyinstaller ({comp.returncode}): {comp.stderr[-400:]}"
    exe = trabajo / "dist" / "HumoHola" / ("HumoHola.exe" if os.name == "nt" else "HumoHola")
    if not exe.is_file():
        return "error: no se generó el ejecutable"
    ejec = subprocess.run([str(exe)], capture_output=True, text=True, timeout=60)
    if ejec.returncode != 0 or "OK" not in ejec.stdout:
        return f"error ejecutando ({ejec.returncode}): {ejec.stdout} {ejec.stderr}"
    return "ok"


def main() -> int:
    carpeta = _carpeta_humo()
    resultado = {
        "python": sys.version.split()[0],
        "ventana": "pendiente",
        "keyring": "pendiente",
        "empaquetado": "pendiente",
    }
    for clave, fn in (
        ("ventana", _probar_ventana),
        ("keyring", _probar_keyring),
        ("empaquetado", lambda: _probar_empaquetado(carpeta)),
    ):
        try:
            resultado[clave] = fn()
        except Exception as e:
            resultado[clave] = f"error: {type(e).__name__}: {e}"
    salida = carpeta / "resultado.json"
    salida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    print(salida)
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    return 0 if all(resultado[k] == "ok" for k in ("ventana", "keyring", "empaquetado")) else 1


if __name__ == "__main__":
    raise SystemExit(main())
