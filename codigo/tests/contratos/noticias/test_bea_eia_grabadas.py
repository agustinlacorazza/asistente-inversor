"""BEA y EIA marcaban «Error» (`inversor7` H4/A4): respuestas grabadas que reproducen la causa real, sin red.

Causa comprobada el 19/12/2026 con pedidos reales de solo lectura y el agente honesto del cliente:
- BEA: el feed responde 200 y se lee bien, pero su `robots.txt` es `User-agent: *` + `Disallow: /` con una lista de
  `Allow` que no incluye `/rss/`; el cliente respeta robots.txt y no baja el feed.
- EIA: Akamai responde 403 al agente `Inversor/3` tanto en el feed como en `robots.txt`; sin poder comprobar robots.txt
  no se descarga.
Ninguno de los dos es un rechazo de `xml_seguro`. No se falsea el agente ni se saltea robots.txt.
"""

from __future__ import annotations

from datetime import datetime, timezone

import httpx2
import pytest
from inversor.adaptadores.fuentes.http import ClienteHttp
from inversor.adaptadores.fuentes.noticias.adaptador import DescargadorNoticias
from inversor.nucleo.errores import RobotsProhibe

AHORA = datetime(2026, 12, 19, 15, 0, tzinfo=timezone.utc)

ROBOTS_BEA = (
    "User-agent: *\nDisallow: /\nAllow: /scb/\nAllow: /eFile/\nAllow: /api/\nAllow: /iTable/\nAllow: /surveys/"
).encode()

FEED_BEA = (
    '<?xml version="1.0" encoding="us-ascii"?><rss version="2.0"><channel>'
    "<title>U.S. Bureau of Economic Analysis</title>"
    "<item><title>ejemplo inventado: GDP (Third Estimate)</title><link>https://www.bea.gov/news/2026/gdp</link>"
    "<pubDate>Fri, 18 Dec 2026 08:30:00 EST</pubDate></item></channel></rss>"
).encode()

FEED_EIA = (
    '<?xml version="1.0" encoding="ISO-8859-1"?>\n<?xml-stylesheet type="text/xsl" href="https://www.eia.gov/rss/rss.xsl"?>\n'
    '<rss version="2.0"><channel><title>Today in Energy</title>'
    "<item><title>ejemplo inventado: producción de petróleo</title><link>https://www.eia.gov/todayinenergy/detail.php?id=1</link>"
    "<pubDate>Fri, 18 Dec 2026 12:00:00 EST</pubDate></item></channel></rss>"
).encode("iso-8859-1")


def _fuente(fid: str, url: str, hosts: list[str]) -> dict:
    return {
        "id": fid,
        "nombre": fid.upper(),
        "tipo": "rss",
        "url": url,
        "host_permitidos": hosts,
        "oficial": True,
        "texto_completo": False,
        "idioma": "en",
        "ambito": "internacional",
        "max_items": 200,
    }


def _descargar(handler, fuente: dict) -> dict:
    cli = ClienteHttp(transport=httpx2.MockTransport(handler), espera_base=0.0)
    try:
        return DescargadorNoticias(cli).descargar_fuente(fuente, ahora_dt=AHORA)
    finally:
        cli.cerrar()


def test_bea_robots_txt_prohibe_la_ruta_del_feed_y_el_motivo_se_dice():
    def _h(req: httpx2.Request) -> httpx2.Response:
        if req.url.path == "/robots.txt":
            return httpx2.Response(200, headers={"Content-Type": "text/plain"}, content=ROBOTS_BEA)
        return httpx2.Response(200, headers={"Content-Type": "text/xml"}, content=FEED_BEA)

    with pytest.raises(
        RobotsProhibe, match=r"bea: El robots\.txt de apps\.bea\.gov no autoriza descargar /rss/rss\.xml"
    ):
        _descargar(_h, _fuente("bea", "https://apps.bea.gov/rss/rss.xml", ["apps.bea.gov", "www.bea.gov"]))


def test_eia_akamai_403_en_robots_txt_impide_descargar_y_el_motivo_se_dice():
    def _h(req: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(403, headers={"Content-Type": "text/html"}, text="Access Denied")

    with pytest.raises(RobotsProhibe, match=r"eia: No se pudo comprobar el robots\.txt de www\.eia\.gov \(HTTP 403\)"):
        _descargar(_h, _fuente("eia", "https://www.eia.gov/rss/todayinenergy.xml", ["www.eia.gov"]))


def test_el_feed_de_bea_y_el_de_eia_se_leen_bien_cuando_robots_txt_lo_permite():
    def _h(req: httpx2.Request) -> httpx2.Response:
        if req.url.path == "/robots.txt":
            return httpx2.Response(404)
        cuerpo = FEED_EIA if req.url.host == "www.eia.gov" else FEED_BEA
        return httpx2.Response(200, headers={"Content-Type": "text/xml"}, content=cuerpo)

    eia = _descargar(_h, _fuente("eia", "https://www.eia.gov/rss/todayinenergy.xml", ["www.eia.gov"]))
    bea = _descargar(_h, _fuente("bea", "https://apps.bea.gov/rss/rss.xml", ["apps.bea.gov", "www.bea.gov"]))
    assert [d.titulo for d in eia["documentos"]] == ["ejemplo inventado: producción de petróleo"]
    assert [d.titulo for d in bea["documentos"]] == ["ejemplo inventado: GDP (Third Estimate)"]
