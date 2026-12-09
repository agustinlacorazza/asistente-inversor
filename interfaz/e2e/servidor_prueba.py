"""Servidor mínimo aislado en carpeta temporal para pruebas Playwright E9+."""

from __future__ import annotations

import json
import os
import socket
import sys
import tempfile
from pathlib import Path

import uvicorn

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "codigo"))


def _puerto_libre() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def main() -> None:
    tmp = tempfile.TemporaryDirectory(prefix="inversor_e2e_")
    os.environ["INVERSOR_DATOS"] = tmp.name
    os.environ["INVERSOR_INTERFAZ"] = os.environ.get("INVERSOR_INTERFAZ", "3")
    os.environ["INVERSOR_DEPURAR"] = os.environ.get("INVERSOR_DEPURAR", "1")
    os.environ["INVERSOR_SIN_IA_REAL"] = "1"

    from inversor.api.app import crear_app

    puerto = _puerto_libre()
    app = crear_app(puerto=puerto, modo="prueba")
    secreto = app.state.inversor.sesion.nuevo_secreto_arranque()

    payload = {
        "puerto": puerto,
        "urlBase": f"http://127.0.0.1:{puerto}",
        "urlArranque": f"http://127.0.0.1:{puerto}/mes#k={secreto}",
    }
    print(json.dumps(payload), flush=True)
    try:
        uvicorn.run(app, host="127.0.0.1", port=puerto, log_level="warning")
    finally:
        tmp.cleanup()


if __name__ == "__main__":
    main()
