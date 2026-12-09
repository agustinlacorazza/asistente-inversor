"""Pruebas de transporte seguro `ClienteHttp.solicitar_bytes` (S-33, S-34, S-42)."""

from __future__ import annotations

import httpx2
import pytest
from inversor.adaptadores.base import RepositorioSQLite
from inversor.adaptadores.fuentes.http import USER_AGENT, ClienteHttp
from inversor.nucleo.errores import ErrorNoticias, HostNoPermitido, XmlRechazado


def test_solicitar_bytes_200_304_429_500_y_sin_cookies(tmp_path):
    bd = tmp_path / "http.db"
    repo = RepositorioSQLite.abrir(bd)
    pedidos: list[httpx2.Request] = []
    secuencia = [
        httpx2.Response(
            500,
            text="error temporal",
        ),
        httpx2.Response(
            429,
            headers={"Retry-After": "0"},
            text="rate limit",
        ),
        httpx2.Response(
            200,
            headers={
                "Content-Type": "application/rss+xml; charset=utf-8",
                "ETag": '"v1"',
                "Last-Modified": "Tue, 08 Dec 2026 12:00:00 GMT",
                "Set-Cookie": "sid=no-guardar; Path=/; HttpOnly",
            },
            content=b"<rss><channel><title>ejemplo inventado</title></channel></rss>",
        ),
        httpx2.Response(
            304,
            headers={"Set-Cookie": "otro=tampoco"},
        ),
    ]

    def _handler(req: httpx2.Request) -> httpx2.Response:
        pedidos.append(req)
        return secuencia.pop(0)

    try:
        cli = ClienteHttp(repo=repo, transport=httpx2.MockTransport(_handler), espera_base=0.0)
        res1 = cli.solicitar_bytes(
            "https://oficial.test/rss.xml",
            fuente="noticias:of",
            host_permitidos=("oficial.test",),
            tipos_contenido=("xml", "text/plain"),
        )
        assert res1.estado_http == 200
        assert b"ejemplo inventado" in res1.datos

        res2 = cli.solicitar_bytes(
            "https://oficial.test/rss.xml",
            fuente="noticias:of",
            host_permitidos=("oficial.test",),
            tipos_contenido=("xml", "text/plain"),
        )
        assert res2.estado_http == 304
        assert res2.datos == res1.datos
        assert pedidos[-1].headers.get("if-none-match") == '"v1"'
        assert pedidos[-1].headers.get("if-modified-since") == "Tue, 08 Dec 2026 12:00:00 GMT"
        for req in pedidos:
            assert req.headers.get("user-agent") == USER_AGENT
            assert "cookie" not in {k.lower() for k in req.headers}
    finally:
        repo.cerrar()


def test_redirecciones_manuales_dentro_y_fuera_de_host_permitidos(tmp_path):
    bd = tmp_path / "redir.db"
    repo = RepositorioSQLite.abrir(bd)
    try:

        def _ok_redir(req: httpx2.Request) -> httpx2.Response:
            if str(req.url).endswith("/inicio"):
                return httpx2.Response(302, headers={"Location": "https://cdn.oficial.test/final.xml"})
            return httpx2.Response(200, headers={"Content-Type": "application/xml"}, content=b"<rss/>")

        cli = ClienteHttp(repo=repo, transport=httpx2.MockTransport(_ok_redir), espera_base=0.0)
        res = cli.solicitar_bytes(
            "https://oficial.test/inicio",
            fuente="noticias:of",
            host_permitidos=("oficial.test", "cdn.oficial.test"),
            tipos_contenido=("xml",),
        )
        assert res.url == "https://cdn.oficial.test/final.xml"

        def _mala_redir(_req: httpx2.Request) -> httpx2.Response:
            return httpx2.Response(302, headers={"Location": "https://otro-host.test/trampa.xml"})

        cli_mal = ClienteHttp(repo=repo, transport=httpx2.MockTransport(_mala_redir), espera_base=0.0)
        with pytest.raises(HostNoPermitido) as exc:
            cli_mal.solicitar_bytes(
                "https://oficial.test/feed",
                fuente="noticias:mal",
                host_permitidos=("oficial.test",),
                tipos_contenido=("xml",),
                usar_copia=False,
            )
        assert exc.value.codigo == "observatorio_host_no_permitido"
        cant = repo.conexion.execute("SELECT COUNT(*) FROM respuestas_fuente WHERE fuente='noticias:mal'").fetchone()[0]
        assert cant == 0

        def _http_redir(_req: httpx2.Request) -> httpx2.Response:
            return httpx2.Response(301, headers={"Location": "http://oficial.test/sin-tls"})

        cli_http = ClienteHttp(repo=repo, transport=httpx2.MockTransport(_http_redir), espera_base=0.0)
        with pytest.raises(HostNoPermitido):
            cli_http.solicitar_bytes(
                "https://oficial.test/feed",
                fuente="noticias:http",
                host_permitidos=("oficial.test",),
                tipos_contenido=("xml",),
                usar_copia=False,
            )
    finally:
        repo.cerrar()


def test_rechaza_tamano_excedido_y_content_type_invalido(tmp_path):
    bd = tmp_path / "lim.db"
    repo = RepositorioSQLite.abrir(bd)
    try:
        cli_big = ClienteHttp(
            repo=repo,
            transport=httpx2.MockTransport(
                lambda _r: httpx2.Response(200, headers={"Content-Type": "application/xml"}, content=b"x" * 2048)
            ),
            espera_base=0.0,
        )
        with pytest.raises(XmlRechazado, match="tamaño"):
            cli_big.solicitar_bytes(
                "https://oficial.test/grande.xml",
                fuente="noticias:big",
                host_permitidos=("oficial.test",),
                tipos_contenido=("xml",),
                max_bytes=512,
                usar_copia=False,
            )

        cli_img = ClienteHttp(
            repo=repo,
            transport=httpx2.MockTransport(
                lambda _r: httpx2.Response(200, headers={"Content-Type": "image/png"}, content=b"\x89PNG")
            ),
            espera_base=0.0,
        )
        with pytest.raises(ErrorNoticias, match="Content-Type"):
            cli_img.solicitar_bytes(
                "https://oficial.test/foto.png",
                fuente="noticias:img",
                host_permitidos=("oficial.test",),
                tipos_contenido=("xml", "text/plain"),
                usar_copia=False,
            )
    finally:
        repo.cerrar()
