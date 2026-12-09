"""Pruebas de límites de tamaño de cuerpo (100 KB / 413) y tope de conexiones SSE (5 / 429) (`09` T17)."""

from __future__ import annotations

import json
import socket
import threading
import time
from pathlib import Path
from unittest import mock

from inversor.api import servidor
from inversor.nucleo import rutas

from tests import base_de_prueba
from tests.seguridad._helpers_api import canjear_sesion, pedir_http


def test_rechaza_cuerpo_mayor_a_100_kb_con_413_content_length_y_chunked(tmp_path: Path):
    datos = tmp_path / "datos"
    informes = tmp_path / "informes"
    base_de_prueba.crear(datos / "inversor.db").close()
    with mock.patch.object(rutas, "DATOS", datos), mock.patch.object(rutas, "INFORMES", informes):
        srv = servidor.servir(puerto=0, abrir_navegador=False)
        try:
            puerto = srv.server_address[1]
            cookie = canjear_sesion(puerto, srv.secreto_arranque)
            grande = json.dumps({"valor": "a" * 110_000}).encode("utf-8")

            # Vía Content-Length normal
            st, _, body = pedir_http(
                puerto,
                "PUT",
                "/api/v1/preferencias/tema",
                cuerpo_raw=grande,
                cabeceras={"Content-Type": "application/json"},
                cookie=cookie,
            )
            assert st == 413
            assert json.loads(body)["codigo"] == "cuerpo_demasiado_grande"

            # Vía Transfer-Encoding: chunked sin Content-Length
            with socket.create_connection(("127.0.0.1", puerto), timeout=5) as sock:
                req_head = (
                    f"PUT /api/v1/preferencias/tema HTTP/1.1\r\n"
                    f"Host: 127.0.0.1:{puerto}\r\n"
                    f"Cookie: {cookie}\r\n"
                    f"X-Inversor: 1\r\n"
                    f"Content-Type: application/json\r\n"
                    f"Transfer-Encoding: chunked\r\n"
                    f"Connection: close\r\n\r\n"
                ).encode("ascii")
                chunk = f"{len(grande):x}\r\n".encode("ascii") + grande + b"\r\n0\r\n\r\n"
                sock.sendall(req_head + chunk)
                resp = b""
                while True:
                    parte = sock.recv(4096)
                    if not parte:
                        break
                    resp += parte
            assert b"413" in resp.splitlines()[0]
        finally:
            srv.apagar()


def test_mas_de_5_conexiones_sse_responde_429_con_retry_after(tmp_path: Path):
    datos = tmp_path / "datos"
    informes = tmp_path / "informes"
    base = base_de_prueba.crear(datos / "inversor.db")
    base.close()

    pausa = threading.Event()
    with (
        mock.patch.object(rutas, "DATOS", datos),
        mock.patch.object(rutas, "INFORMES", informes),
        mock.patch.object(
            servidor,
            "_ejecutor_calculo_defecto",
            side_effect=lambda repo, ctx: (pausa.wait(timeout=4.0), {"corrida_id": 1})[1],
        ),
    ):
        srv = servidor.servir(puerto=0, abrir_navegador=False)
        sockets_abiertos: list[socket.socket] = []
        try:
            puerto = srv.server_address[1]
            cookie = canjear_sesion(puerto, srv.secreto_arranque)
            st, _, body = pedir_http(
                puerto,
                "POST",
                "/api/v1/trabajos",
                cuerpo={"tipo": "planes", "opciones": {"descargar": False}},
                cookie=cookie,
            )
            assert st == 202
            tid = json.loads(body)["trabajo_id"]

            for _ in range(5):
                s = socket.create_connection(("127.0.0.1", puerto), timeout=5)
                s.sendall(
                    (
                        f"GET /api/v1/trabajos/{tid}/eventos HTTP/1.1\r\n"
                        f"Host: 127.0.0.1:{puerto}\r\n"
                        f"Cookie: {cookie}\r\n\r\n"
                    ).encode("ascii")
                )
                cab = s.recv(1024)
                assert b"200 OK" in cab
                sockets_abiertos.append(s)

            time.sleep(0.05)
            st_6, hdrs_6, body_6 = pedir_http(puerto, "GET", f"/api/v1/trabajos/{tid}/eventos", cookie=cookie)
            assert st_6 == 429
            assert json.loads(body_6)["codigo"] == "demasiados_intentos"
            assert "retry-after" in hdrs_6
        finally:
            pausa.set()
            for s in sockets_abiertos:
                s.close()
            srv.apagar()
