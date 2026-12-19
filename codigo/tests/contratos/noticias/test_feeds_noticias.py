"""Pruebas de contrato para normalización de URLs, fechas y feeds RSS 2.0 / 1.0 / Atom (`15/01` §5, `15/05` §5.1)."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest
from inversor.adaptadores.fuentes.noticias import feeds, urls
from inversor.nucleo.errores import XmlRechazado
from inversor.nucleo.fechas import ZONA

AHORA = datetime(2026, 12, 9, 15, 0, tzinfo=timezone.utc)


def test_canonizar_url_quita_seguimiento_fragmento_y_normaliza_host():
    bruta = (
        "HTTPS://WWW.Ejemplo.TEST/nota/economia?utm_source=x&fbclid=1&b=2&gclid=9&a=1"
        "&mc_cid=k&mc_eid=m&ref=r&cmpid=c&ito=i#seccion"
    )
    canon = urls.canonizar_url(bruta)
    assert canon == "https://www.ejemplo.test/nota/economia?a=1&b=2"
    assert len(urls.huella_url(canon)) == 64
    assert urls.host_de_url(canon) == "www.ejemplo.test"
    assert urls.es_enlace_pdf("https://www.ejemplo.test/informes/ipc.PDF?x=1") is True


def test_clasificar_enlace_por_esquema_y_tipo_fuente():
    assert urls.clasificar_enlace("javascript:alert(1)", oficial=True) is None
    assert urls.clasificar_enlace("data:text/html,hola", oficial=False) is None
    assert urls.clasificar_enlace("http://ejemplo.test/nota", oficial=False) is None
    res_of = urls.clasificar_enlace("http://oficial.test/nota?utm_campaign=z", oficial=True)
    assert res_of == ("http://oficial.test/nota", False, ["inseguro"])
    res_pdf = urls.clasificar_enlace("https://oficial.test/informe.pdf", oficial=True)
    assert res_pdf == ("https://oficial.test/informe.pdf", True, ["pdf"])


def test_rss_20_con_content_encoded_dc_creator_fechas_y_saneamiento():
    rss = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:media="http://search.yahoo.com/mrss/">'
        "<channel><title>Medio inventado</title>"
        "<item>"
        "<title>ejemplo inventado &lt;script&gt;alert(1)&lt;/script&gt; sobre inflación</title>"
        "<link>https://medio.test/n1?utm_medium=rss&amp;id=10#top</link>"
        "<description><![CDATA[<p>Resumen <b>claro</b>.</p>]]></description>"
        "<content:encoded><![CDATA[<p>Cuerpo con <iframe src='x'>malo</iframe> dato oficial.</p>]]></content:encoded>"
        "<dc:creator>Redacción</dc:creator>"
        "<media:content url='https://medio.test/foto.jpg' medium='image'/>"
        "<pubDate>Tue, 08 Dec 2026 18:00:00 +0000</pubDate>"
        "</item>"
        "<item>"
        "<title>Item sin fecha con enlace http inseguro</title>"
        "<link>http://medio.test/inseguro</link>"
        "</item>"
        "<item>"
        "<title>Item con enlace javascript descartado</title>"
        "<link>javascript:void(0)</link>"
        "</item>"
        "</channel></rss>"
    ).encode("utf-8")

    docs, avisos = feeds.parsear_feed(
        rss,
        fuente_id="medio_demo",
        oficial=False,
        idioma="es",
        ambito="nacional",
        ahora=AHORA,
    )
    assert len(docs) == 1
    doc = docs[0]
    assert "ejemplo inventado" in doc.titulo
    assert "<script>" not in doc.titulo and "alert(1)" not in doc.titulo
    assert doc.resumen == "Resumen claro."
    assert doc.url == "https://medio.test/n1?id=10"
    assert doc.url_segura is True
    assert "iframe" not in (doc.texto or "")
    assert "malo" not in (doc.texto or "")
    # 18:00 UTC -> 15:00 en Buenos Aires
    assert doc.publicado is not None
    assert doc.publicado.tzinfo == ZONA
    assert doc.publicado.hour == 15
    assert avisos == []


def test_rss_10_rdf_y_atom_con_fechas_bordes():
    rdf = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" '
        'xmlns="http://purl.org/rss/1.0/" xmlns:dc="http://purl.org/dc/elements/1.1/">'
        "<channel><title>Fuente oficial RDF</title></channel>"
        '<item rdf:about="https://oficial.test/a">'
        "<title>ejemplo inventado de comunicado</title>"
        "<link>https://oficial.test/comunicado.pdf</link>"
        "<description>Texto breve</description>"
        "<dc:date>2026-12-08T10:30:00-03:00</dc:date>"
        "</item>"
        "</rdf:RDF>"
    ).encode("utf-8")
    docs_rdf, _ = feeds.parsear_feed(rdf, fuente_id="of_rdf", oficial=True, idioma="es", ambito="nacional", ahora=AHORA)
    assert len(docs_rdf) == 1
    assert "pdf" in docs_rdf[0].marcas
    assert docs_rdf[0].publicado is not None and docs_rdf[0].publicado.hour == 10

    atom = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<feed xmlns="http://www.w3.org/2005/Atom">'
        "<title>Feed Atom inventado</title>"
        "<entry>"
        "<title>ejemplo inventado sin fecha</title>"
        '<link rel="alternate" href="http://oficial.test/nota"/>'
        "<summary>Resumen Atom</summary>"
        "</entry>"
        "<entry>"
        "<title>Nota con fecha futura inválida</title>"
        '<link href="https://oficial.test/futuro"/>'
        "<updated>2026-12-20T12:00:00Z</updated>"
        "</entry>"
        "</feed>"
    ).encode("utf-8")
    docs_atom, avisos_atom = feeds.parsear_feed(
        atom, fuente_id="of_atom", oficial=True, idioma="en", ambito="internacional", ahora=AHORA
    )
    # inversor7 A3: el ítem con fecha posterior a ahora + 1 h se descarta (antes se guardaba sin fecha).
    assert len(docs_atom) == 1
    assert docs_atom[0].publicado is None and "sin_fecha" in docs_atom[0].marcas
    assert docs_atom[0].url_segura is False and "inseguro" in docs_atom[0].marcas
    assert any("fecha futura" in a.lower() for a in avisos_atom)


def test_feed_con_muchos_items_corta_en_max_items_y_rechaza_xml_desconocido():
    items = "".join(
        f"<item><title>ejemplo inventado {i}</title><link>https://ejemplo.test/{i}</link></item>" for i in range(400)
    )
    rss = f'<?xml version="1.0"?><rss version="2.0"><channel>{items}</channel></rss>'.encode("utf-8")
    docs, avisos = feeds.parsear_feed(
        rss,
        fuente_id="grande",
        oficial=True,
        idioma="es",
        ambito="nacional",
        ahora=AHORA,
        max_items=200,
    )
    assert len(docs) == 200
    assert any("200" in a for a in avisos)

    with pytest.raises(XmlRechazado):
        feeds.parsear_feed(
            b"<desconocido><cosa/></desconocido>",
            fuente_id="malo",
            oficial=False,
            idioma="es",
            ambito="nacional",
            ahora=AHORA,
        )


def _rss_con_fechas(*fechas: str) -> bytes:
    items = "".join(
        f"<item><title>Nota {i}</title><link>https://medio.test/n{i}</link><pubDate>{f}</pubDate></item>"
        for i, f in enumerate(fechas)
    )
    return f'<?xml version="1.0"?><rss version="2.0"><channel><title>x</title>{items}</channel></rss>'.encode()


def test_items_con_fecha_posterior_a_ahora_mas_una_hora_se_descartan_y_se_avisa():
    # AHORA = 09/12/2026 15:00 UTC. +30 min se tolera (relojes desfasados); +2 h y +1 día se descartan.
    rss = _rss_con_fechas(
        "Wed, 09 Dec 2026 15:30:00 +0000",
        "Wed, 09 Dec 2026 17:00:00 +0000",
        "Thu, 10 Dec 2026 15:00:00 +0000",
        "Wed, 09 Dec 2026 10:00:00 +0000",
    )
    docs, avisos = feeds.parsear_feed(rss, fuente_id="p12", oficial=False, idioma="es", ambito="nacional", ahora=AHORA)
    assert [d.titulo for d in docs] == ["Nota 0", "Nota 3"]
    assert sum("fecha futura" in a.lower() for a in avisos) == 2


def test_un_feed_grande_respeta_max_items_y_no_se_trunca_por_seguridad():
    relleno = "<p>" + ("texto de relleno " * 150) + "</p>"
    items = "".join(
        f"<item><title>Nota {i}</title><link>https://medio.test/n{i}</link>"
        f"<description><![CDATA[{relleno}]]></description></item>"
        for i in range(400)
    )
    rss = f'<?xml version="1.0"?><rss version="2.0"><channel><title>x</title>{items}</channel></rss>'.encode()
    assert len(rss) > 800_000
    docs, avisos = feeds.parsear_feed(
        rss, fuente_id="grande", oficial=False, idioma="es", ambito="nacional", ahora=AHORA, max_items=50
    )
    assert len(docs) == 50 and docs[0].titulo == "Nota 0"
    assert any("400 ítems" in a and "50" in a for a in avisos)
    assert not any("truncado" in a for a in avisos)
