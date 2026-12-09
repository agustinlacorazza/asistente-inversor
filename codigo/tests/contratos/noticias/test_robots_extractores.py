"""Pruebas de contrato para `robots.txt` (24h, 404, 500) y extractores oficiales (`15/01` §5.3 y §7)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import httpx2
from inversor.adaptadores.base import RepositorioSQLite
from inversor.adaptadores.fuentes.http import ClienteHttp
from inversor.adaptadores.fuentes.noticias import extractores, robots


class _RelojVariable:
    def __init__(self, actual: datetime) -> None:
        self.actual = actual

    def ahora(self) -> datetime:
        return self.actual


def test_robots_txt_permite_prohibe_404_500_y_cache_24h(tmp_path):
    bd = tmp_path / "robots.db"
    repo = RepositorioSQLite.abrir(bd)
    reloj = _RelojVariable(datetime(2026, 12, 9, 10, 0, tzinfo=timezone.utc))
    conteo = {"llamadas": 0}

    def _handler(req: httpx2.Request) -> httpx2.Response:
        conteo["llamadas"] += 1
        host = req.url.host
        if host == "prohibe.test":
            return httpx2.Response(
                200,
                headers={"Content-Type": "text/plain"},
                content=b"User-agent: Inversor\nDisallow: /privado/\n",
            )
        if host == "cuatro04.test":
            return httpx2.Response(404, text="Not found")
        if host == "falla.test":
            return httpx2.Response(500, text="Error servidor")
        return httpx2.Response(
            200,
            headers={"Content-Type": "text/plain"},
            content=b"User-agent: *\nAllow: /\n",
        )

    try:
        cli = ClienteHttp(repo=repo, transport=httpx2.MockTransport(_handler), espera_base=0.0, reloj=reloj)
        # 1. Prohibición explícita a agente Inversor vs ruta permitida
        assert (
            robots.puede_descargar(
                cli, "https://prohibe.test/privado/doc1", host_permitidos=("prohibe.test",), ahora=reloj.actual
            )
            is False
        )
        assert (
            robots.puede_descargar(
                cli, "https://prohibe.test/prensa/doc1", host_permitidos=("prohibe.test",), ahora=reloj.actual
            )
            is True
        )
        # En menos de 24h reutilizó caché sin segunda llamada HTTP al mismo robots.txt
        assert conteo["llamadas"] == 1

        # 2. Pasadas > 24h vuelve a consultar
        reloj.actual += timedelta(hours=25)
        assert (
            robots.puede_descargar(
                cli, "https://prohibe.test/prensa/doc2", host_permitidos=("prohibe.test",), ahora=reloj.actual
            )
            is True
        )
        assert conteo["llamadas"] == 2

        # 3. 404 -> se permite bajar
        assert (
            robots.puede_descargar(
                cli, "https://cuatro04.test/prensa/doc", host_permitidos=("cuatro04.test",), ahora=reloj.actual
            )
            is True
        )

        # 4. 500 -> conservadoramente NO se baja esa vez
        assert (
            robots.puede_descargar(
                cli, "https://falla.test/prensa/doc", host_permitidos=("falla.test",), ahora=reloj.actual
            )
            is False
        )
    finally:
        repo.cerrar()


def test_extractor_comunicado_prioriza_article_main_y_parrafos_y_sanea():
    html_article = (
        "<html><body>"
        "<nav>Menú principal</nav>"
        "<article><h1>Comunicado oficial inventado</h1>"
        "<script>alert(1)</script><p>Párrafo del comunicado &amp; tasa.</p></article>"
        "<main><p>Texto secundario fuera de article.</p></main>"
        "</body></html>"
    ).encode("utf-8")
    texto, rec = extractores.extraer_texto_comunicado(html_article)
    assert "Menú principal" not in texto
    assert "alert(1)" not in texto
    assert "Texto secundario" not in texto
    assert "Comunicado oficial inventado" in texto
    assert "Párrafo del comunicado & tasa." in texto
    assert rec is False

    html_main = (
        "<html><body><header>Cabecera</header><main><p>Contenido main.</p></main><footer>Pie</footer></body></html>"
    ).encode("utf-8")
    t_main, _ = extractores.extraer_texto_comunicado(html_main)
    assert t_main == "Contenido main."

    html_p = "<html><body><div><p>Uno.</p><p>Dos.</p></div><nav>Navegación</nav></body></html>".encode("utf-8")
    t_p, _ = extractores.extraer_texto_comunicado(html_p)
    assert "Uno." in t_p and "Dos." in t_p and "Navegación" not in t_p
