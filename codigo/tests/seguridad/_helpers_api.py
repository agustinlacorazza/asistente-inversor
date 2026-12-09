"""Helper compartido de pruebas de seguridad HTTP reales contra `servidor.servir(puerto=0)`."""

from __future__ import annotations

import http.client
import json
from http.cookies import SimpleCookie


def canjear_sesion(puerto: int, secreto: str) -> str:
    """Ejecuta `POST /api/v1/sesion` con secreto de arranque y devuelve el par `cookie=valor`."""
    con = http.client.HTTPConnection("127.0.0.1", puerto, timeout=10)
    try:
        cuerpo = json.dumps({"k": secreto}).encode("utf-8")
        con.request(
            "POST",
            "/api/v1/sesion",
            cuerpo,
            {
                "Host": f"127.0.0.1:{puerto}",
                "Content-Type": "application/json",
                "X-Inversor": "1",
            },
        )
        resp = con.getresponse()
        resp.read()
        assert resp.status == 204, f"Canje de sesión devolvió {resp.status}"
        set_cookie = resp.getheader("Set-Cookie") or ""
        galleta = SimpleCookie()
        galleta.load(set_cookie)
        nombre = f"inversor_sesion_{puerto}"
        assert nombre in galleta, f"Falta cookie {nombre} en {set_cookie}"
        return f"{nombre}={galleta[nombre].value}"
    finally:
        con.close()


def pedir_http(
    puerto: int,
    metodo: str,
    ruta: str,
    *,
    cuerpo: object = None,
    cuerpo_raw: bytes | None = None,
    cabeceras: dict[str, str] | None = None,
    cookie: str | None = None,
) -> tuple[int, dict[str, str], bytes]:
    con = http.client.HTTPConnection("127.0.0.1", puerto, timeout=10)
    try:
        hdrs: dict[str, str] = {"Host": f"127.0.0.1:{puerto}"}
        if cookie:
            hdrs["Cookie"] = cookie
        if metodo != "GET":
            hdrs.setdefault("X-Inversor", "1")
        datos: bytes | None = cuerpo_raw
        if cuerpo is not None:
            datos = json.dumps(cuerpo, ensure_ascii=False).encode("utf-8")
            hdrs.setdefault("Content-Type", "application/json")
        if cabeceras:
            hdrs.update(cabeceras)
        con.request(metodo, ruta, datos, hdrs)
        resp = con.getresponse()
        body = resp.read()
        resp_hdrs = {k.lower(): v for k, v in resp.getheaders()}
        return resp.status, resp_hdrs, body
    finally:
        con.close()
