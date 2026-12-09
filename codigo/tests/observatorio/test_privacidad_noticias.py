"""Pruebas de privacidad y red para el adaptador de noticias (S-42, `15/05` §4)."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import httpx2
from inversor.adaptadores.fuentes.http import USER_AGENT, ClienteHttp
from inversor.adaptadores.fuentes.noticias.adaptador import DescargadorNoticias
from inversor.config.modelos_observatorio import FuenteNoticias

DATOS_SENSIBLES = (
    "20-12345678-9",
    "20123456789",
    "Persona Secreta Prueba",
    "15000000",
    "AL30=99999",
    "sk-clave-ultra-secreta",
)


def test_descargador_no_envia_cookies_datos_personales_ni_hosts_fuera_de_lista(tmp_path: Path):
    pedidos: list[httpx2.Request] = []

    def responder(request: httpx2.Request) -> httpx2.Response:
        pedidos.append(request)
        url = str(request.url)
        if url.endswith("/robots.txt"):
            return httpx2.Response(
                200,
                text="User-agent: *\nAllow: /\n",
                headers={"content-type": "text/plain", "set-cookie": "tracking=abc123; Path=/"},
            )
        if url == "https://oficial.test/feed.xml":
            return httpx2.Response(
                200,
                content=(
                    b'<?xml version="1.0" encoding="utf-8"?>'
                    b"<rss version='2.0'><channel><item>"
                    b"<title>ejemplo inventado de comunicacion</title>"
                    b"<link>https://oficial.test/nota-1</link>"
                    b"<description>Nota breve de prueba.</description>"
                    b"<pubDate>Tue, 08 Dec 2026 12:00:00 -0300</pubDate>"
                    b"</item><item>"
                    b"<title>Enlace hacia otro host ignorado</title>"
                    b"<link>https://otro-dominio.test/tracker?cuit=20123456789</link>"
                    b"<description>No debe descargarse su texto completo.</description>"
                    b"</item></channel></rss>"
                ),
                headers={"content-type": "application/rss+xml", "set-cookie": "session=xyz; Path=/"},
            )
        if url == "https://oficial.test/nota-1":
            return httpx2.Response(
                200,
                content=b"<html><body><article><p>Contenido ejemplo inventado oficial.</p></article></body></html>",
                headers={"content-type": "text/html"},
            )
        return httpx2.Response(404)

    fuente = FuenteNoticias(
        id="oficial_priv",
        nombre="Oficial Privacidad",
        tipo="rss",
        url="https://oficial.test/feed.xml",
        url_verificada=datetime(2026, 12, 8).date(),
        host_permitidos=["oficial.test"],
        ambito="nacional",
        idioma="es",
        oficial=True,
        texto_completo=True,
        ejes_sugeridos=[],
        activa=True,
        nota_terminos="Prueba S-42",
    )

    cliente = ClienteHttp(transport=httpx2.MockTransport(responder), espera_base=0.0)
    desc = DescargadorNoticias(cliente)
    try:
        res = desc.descargar_fuente(fuente, ahora_dt=datetime(2026, 12, 8, 15, 0, tzinfo=timezone.utc))
        assert res["ok"] is True
        assert len(res["documentos"]) >= 1
        assert pedidos
        for req in pedidos:
            assert req.method == "GET"
            assert req.url.host == "oficial.test"
            assert req.headers.get("user-agent") == USER_AGENT
            assert "cookie" not in {k.lower() for k in req.headers.keys()}
            crudo = f"{req.url!s} {dict(req.headers)!r} {req.content!r}"
            for secreto in DATOS_SENSIBLES:
                assert secreto not in crudo
    finally:
        cliente.cerrar()
