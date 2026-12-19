"""Sondeo de feed (`inversor7` A2): respuestas grabadas sintéticas, sin red."""

from __future__ import annotations

import httpx2
import pytest
from inversor.adaptadores.fuentes.http import ClienteHttp
from inversor.adaptadores.fuentes.noticias import sondeo

RSS = (
    '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Medio ejemplo inventado</title>'
    "<item><title>Nota uno</title><link>https://medio.test/n1</link></item>"
    "<item><title>Nota dos</title><link>https://medio.test/n2</link></item>"
    "<item><title>Nota tres</title><link>https://medio.test/n3</link></item>"
    "</channel></rss>"
).encode("utf-8")

ATOM = (
    '<?xml version="1.0" encoding="UTF-8"?><feed xmlns="http://www.w3.org/2005/Atom"><title>Atom inventado</title>'
    '<entry><title>Una</title><link href="https://medio.test/a1"/></entry></feed>'
).encode("utf-8")

HTML_INDICE = """<!DOCTYPE html><html><head><title>RSS</title>
<link rel="alternate" type="application/rss+xml" title="Economía" href="/rss/pages/economia.xml">
<link rel="alternate" type="application/atom+xml" title="Finanzas" href="https://medio.test/rss/pages/finanzas.xml">
<link rel="stylesheet" href="/estilo.css">
</head><body>
<a href="/rss/pages/negocios.xml">Negocios</a>
<a href="/rss/pages/economia.xml">Economía (repetido)</a>
<a href="https://otro-sitio.test/rss/pages/ajeno.xml">Ajeno</a>
<a href="http://medio.test/rss/inseguro.xml">Inseguro</a>
<a href="/seccion/feed/">Sección</a>
<a href="/rss">Todo</a>
<a href="/contenidos/rss.html">Esta misma página</a>
<a href="/nota/123">Una nota cualquiera</a>
<a href="javascript:void(0)">js</a>
</body></html>""".encode("utf-8")


def _cliente(handler) -> ClienteHttp:
    return ClienteHttp(transport=httpx2.MockTransport(handler), espera_base=0.0)


def _servidor(feed: bytes, *, ct: str = "application/rss+xml; charset=utf-8", robots: str = ""):
    def _h(req: httpx2.Request) -> httpx2.Response:
        if req.url.path == "/robots.txt":
            return httpx2.Response(200, headers={"Content-Type": "text/plain"}, text=robots)
        return httpx2.Response(200, headers={"Content-Type": ct}, content=feed)

    return _h


def test_rss_valido_es_feed_con_cantidad_de_items_y_titulo():
    with _cliente(_servidor(RSS)) as cli:
        r = sondeo.sondear_feed("https://medio.test/rss.xml", cliente=cli)
    assert r.es_feed is True
    assert r.items == 3
    assert r.titulo == "Medio ejemplo inventado"
    assert r.candidatos == ()
    assert r.motivo is None


def test_atom_valido_es_feed():
    with _cliente(_servidor(ATOM, ct="application/atom+xml")) as cli:
        r = sondeo.sondear_feed("https://medio.test/atom.xml", cliente=cli)
    assert r.es_feed is True and r.items == 1


def test_html_indice_devuelve_candidatos_del_mismo_host_sin_repetidos_ni_inseguros():
    with _cliente(_servidor(HTML_INDICE, ct="text/html; charset=utf-8")) as cli:
        r = sondeo.sondear_feed("https://medio.test/contenidos/rss.html", cliente=cli)
    assert r.es_feed is False and r.es_pagina is True
    assert r.items == 0
    assert r.motivo and "no un feed" in r.motivo.lower()
    urls = [c.url for c in r.candidatos]
    assert urls == [
        "https://medio.test/rss/pages/economia.xml",
        "https://medio.test/rss/pages/finanzas.xml",
        "https://medio.test/rss/pages/negocios.xml",
        "https://medio.test/seccion/feed/",
        "https://medio.test/rss",
    ]
    assert r.candidatos[0].titulo == "Economía"
    assert r.candidatos[2].titulo == "Negocios"


def test_candidatos_se_acotan_a_diez():
    enlaces = "".join(f'<a href="/rss/s{i}.xml">Sección {i}</a>' for i in range(30))
    html = f"<html><body>{enlaces}</body></html>".encode("utf-8")
    with _cliente(_servidor(html, ct="text/html")) as cli:
        r = sondeo.sondear_feed("https://medio.test/rss.html", cliente=cli)
    assert r.es_feed is False
    assert len(r.candidatos) == 10


def test_html_sin_candidatos_explica_el_motivo():
    html = b"<html><body><p>Hola</p><a href='/nota/1'>nota</a></body></html>"
    with _cliente(_servidor(html, ct="text/html")) as cli:
        r = sondeo.sondear_feed("https://medio.test/", cliente=cli)
    assert r.es_feed is False and r.candidatos == ()
    assert r.motivo


def test_http_404_es_motivo_y_no_feed():
    def _h(req: httpx2.Request) -> httpx2.Response:
        if req.url.path == "/robots.txt":
            return httpx2.Response(404)
        return httpx2.Response(404, text="no")

    with _cliente(_h) as cli:
        r = sondeo.sondear_feed("https://medio.test/rss.xml", cliente=cli)
    assert r.es_feed is False and r.es_pagina is False
    assert r.motivo and "404" in r.motivo


def test_error_de_red_es_motivo_y_no_feed():
    def _h(req: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("sin conexión de prueba", request=req)

    with _cliente(_h) as cli:
        r = sondeo.sondear_feed("https://medio.test/rss.xml", cliente=cli)
    assert r.es_feed is False
    assert r.motivo


def test_robots_que_prohibe_se_respeta_y_se_explica():
    with _cliente(_servidor(RSS, robots="User-agent: *\nDisallow: /")) as cli:
        r = sondeo.sondear_feed("https://medio.test/rss.xml", cliente=cli)
    assert r.es_feed is False
    assert r.motivo and "robots.txt" in r.motivo


def test_xml_con_doctype_se_rechaza_como_no_feed_con_motivo():
    malo = b'<?xml version="1.0"?><!DOCTYPE rss [<!ENTITY x "y">]><rss version="2.0"><channel/></rss>'
    with _cliente(_servidor(malo, ct="application/xml")) as cli:
        r = sondeo.sondear_feed("https://medio.test/rss.xml", cliente=cli)
    assert r.es_feed is False
    assert r.motivo and "DOCTYPE" in r.motivo


def test_xml_que_no_es_rss_ni_atom_no_es_feed():
    otro = b'<?xml version="1.0"?><sitemapindex><sitemap/></sitemapindex>'
    with _cliente(_servidor(otro, ct="application/xml")) as cli:
        r = sondeo.sondear_feed("https://medio.test/sitemap.xml", cliente=cli)
    assert r.es_feed is False and r.motivo


def test_redireccion_a_otro_host_se_rechaza():
    def _h(req: httpx2.Request) -> httpx2.Response:
        if req.url.path == "/robots.txt":
            return httpx2.Response(404)
        return httpx2.Response(302, headers={"Location": "https://ajeno.test/rss.xml"})

    with _cliente(_h) as cli:
        r = sondeo.sondear_feed("https://medio.test/rss.xml", cliente=cli)
    assert r.es_feed is False
    assert r.motivo and "ajeno.test" in r.motivo


def test_url_http_no_se_sondea_y_no_hace_pedidos():
    pedidos: list[str] = []

    def _h(req: httpx2.Request) -> httpx2.Response:
        pedidos.append(str(req.url))
        return httpx2.Response(200, content=RSS)

    with _cliente(_h) as cli:
        r = sondeo.sondear_feed("http://medio.test/rss.xml", cliente=cli)
    assert r.es_feed is False and pedidos == []


@pytest.mark.parametrize("pedido", [b"", b"   "])
def test_respuesta_vacia_no_es_feed(pedido):
    with _cliente(_servidor(pedido, ct="application/xml")) as cli:
        r = sondeo.sondear_feed("https://medio.test/rss.xml", cliente=cli)
    assert r.es_feed is False and r.motivo
