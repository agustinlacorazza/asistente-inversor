"""Pruebas de descarga, clasificación, deduplicación, calidad y purga de noticias (`15/01`, `15/05`)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx2
import pytest
from inversor.adaptadores.base import RepositorioSQLite, conexion, observatorio_repo
from inversor.adaptadores.fuentes.calidad import evaluar_calidad_noticias
from inversor.adaptadores.fuentes.http import ClienteHttp
from inversor.adaptadores.fuentes.noticias.adaptador import DescargadorNoticias
from inversor.aplicacion import observatorio as app_obs
from inversor.config.carga import cargar_ejes, cargar_observatorio, config
from inversor.config.modelos_observatorio import FuenteNoticias

RSS_OFICIAL = b"""<?xml version="1.0" encoding="utf-8"?>
<rss version="2.0">
  <channel>
    <title>Comunicados Oficiales Prueba</title>
    <item>
      <title>ejemplo inventado: el BCRA mantiene la tasa de politica monetaria</title>
      <link>https://oficial.test/comunicados/c1?utm_source=x</link>
      <description>Resumen inicial sobre inflacion, reservas y tasa de politica monetaria.</description>
      <pubDate>Tue, 08 Dec 2026 12:00:00 -0300</pubDate>
    </item>
    <item>
      <title>Comunicado sobre licitacion del Tesoro y bonos AL30</title>
      <link>https://oficial.test/comunicados/c2</link>
      <description>Detalle de vencimientos de deuda en pesos y dolar.</description>
      <pubDate>Tue, 08 Dec 2026 12:30:00 -0300</pubDate>
    </item>
  </channel>
</rss>
"""

HTML_COMUNICADO_1 = b"""<!doctype html>
<html><body>
  <nav>Menu que no debe entrar</nav>
  <article>
    <p>ejemplo inventado de comunicado completo del banco central.</p>
    <p>Las reservas internacionales subieron junto al mercado de cambios y la brecha cambiaria.</p>
  </article>
  <footer>Pie legal</footer>
</body></html>
"""

HTML_COMUNICADO_2 = b"""<!doctype html>
<html><body>
  <main><p>Texto completo sobre deuda y bono soberano AL30 en licitacion del Tesoro.</p></main>
</body></html>
"""


def _fuentes_prueba() -> list[FuenteNoticias]:
    return [
        FuenteNoticias(
            id="bcra_test",
            nombre="BCRA Test",
            tipo="rss",
            url="https://oficial.test/rss.xml",
            url_verificada=datetime(2026, 12, 8).date(),
            host_permitidos=["oficial.test"],
            ambito="nacional",
            idioma="es",
            oficial=True,
            texto_completo=True,
            ejes_sugeridos=["AR-MON"],
            activa=True,
            nota_terminos="Sitio oficial de prueba",
            max_items=20,
        ),
        FuenteNoticias(
            id="fuente_rota",
            nombre="Fuente Rota",
            tipo="rss",
            url="https://caida.test/rss.xml",
            url_verificada=datetime(2026, 12, 8).date(),
            host_permitidos=["caida.test"],
            ambito="internacional",
            idioma="en",
            oficial=True,
            texto_completo=False,
            ejes_sugeridos=[],
            activa=True,
            nota_terminos="Sitio de prueba con falla",
            max_items=20,
        ),
        FuenteNoticias(
            id="inactiva_test",
            nombre="Sin Verificar",
            tipo="rss",
            url=None,
            url_verificada=None,
            host_permitidos=["sinverif.test"],
            ambito="nacional",
            idioma="es",
            oficial=False,
            texto_completo=False,
            ejes_sugeridos=[],
            activa=False,
            nota_terminos="s/d",
        ),
    ]


def _transporte_falso(
    rss_bytes: list[bytes],
    *,
    fallar_caida: bool = True,
) -> httpx2.MockTransport:
    def responder(request: httpx2.Request) -> httpx2.Response:
        url = str(request.url)
        if request.url.host == "caida.test" and fallar_caida:
            return httpx2.Response(503, text="Servicio caido")
        if url.endswith("/robots.txt"):
            return httpx2.Response(200, text="User-agent: *\nAllow: /\n", headers={"content-type": "text/plain"})
        if url == "https://oficial.test/rss.xml":
            return httpx2.Response(200, content=rss_bytes[0], headers={"content-type": "application/rss+xml"})
        if url == "https://oficial.test/comunicados/c1":
            return httpx2.Response(200, content=HTML_COMUNICADO_1, headers={"content-type": "text/html"})
        if url == "https://oficial.test/comunicados/c2":
            return httpx2.Response(200, content=HTML_COMUNICADO_2, headers={"content-type": "text/html"})
        if url == "https://caida.test/rss.xml":
            return httpx2.Response(
                200,
                content=b'<rss version="2.0"><channel></channel></rss>',
                headers={"content-type": "application/rss+xml"},
            )
        return httpx2.Response(404)

    return httpx2.MockTransport(responder)


def test_ingesta_completa_deduplicacion_correccion_enfriamiento_y_falla_aislada(tmp_path: Path):
    bd = tmp_path / "obs.db"
    base = conexion.abrir(bd)
    rss_estado = [RSS_OFICIAL]
    ejes = cargar_ejes()
    cfg_obs = cargar_observatorio()
    universo = config("universo")
    bonos = config("bonos")
    fuentes = _fuentes_prueba()

    repo_cli = RepositorioSQLite.abrir(bd)
    cliente = ClienteHttp(repo_cli, transport=_transporte_falso(rss_estado), espera_base=0.0)
    descargador = DescargadorNoticias(cliente)
    ahora_1 = datetime(2026, 12, 8, 16, 0, tzinfo=timezone.utc)

    try:
        res1 = app_obs.ingestar(
            base,
            repo_obs=observatorio_repo,
            descargador=descargador,
            ejes=ejes,
            fuentes=fuentes,
            observatorio_cfg=cfg_obs,
            universo=universo,
            bonos=bonos,
            evaluar_calidad_fn=evaluar_calidad_noticias,
            ahora_dt=ahora_1,
        )
        assert not res1["omitida_por_enfriamiento"]
        assert res1["fuentes_ok"] == 1
        assert res1["fuentes_fallidas"] == 1
        assert res1["nuevos"] == 2

        docs = observatorio_repo.listar_documentos_vigentes(base)
        assert len(docs) == 2
        titulos = {d["titulo"] for d in docs}
        assert any("ejemplo inventado" in t for t in titulos)
        doc_c1 = next(d for d in docs if "politica monetaria" in d["titulo"])
        assert "reservas internacionales" in (doc_c1["texto"] or "")
        assert "Menu que no debe entrar" not in (doc_c1["texto"] or "")
        assert "AR-MON" in [e["eje"] for e in doc_c1["ejes"]]
        doc_c2 = next(d for d in docs if "AL30" in d["titulo"])
        assert "AL30" in doc_c2["instrumentos"]

        # Salud registra 1 ok y 1 fallo; calidad emite aviso por fuente_rota pero no detiene la corrida
        assert any(h.serie == "noticias:fuente_rota" and h.severidad == "aviso" for h in res1["hallazgos"])

        # Segunda corrida a los 5 minutos: enfriamiento de 30 minutos la omite
        res_enf = app_obs.ingestar(
            base,
            repo_obs=observatorio_repo,
            descargador=descargador,
            ejes=ejes,
            fuentes=fuentes,
            observatorio_cfg=cfg_obs,
            universo=universo,
            bonos=bonos,
            ahora_dt=ahora_1 + timedelta(minutes=5),
        )
        assert res_enf["omitida_por_enfriamiento"] is True
        assert res_enf["nuevos"] == 0

        # Con completo=True dentro del enfriamiento sí corre, pero todo idéntico -> duplicados=2, nuevos=0
        res_dup = app_obs.ingestar(
            base,
            repo_obs=observatorio_repo,
            descargador=descargador,
            ejes=ejes,
            fuentes=fuentes,
            observatorio_cfg=cfg_obs,
            universo=universo,
            bonos=bonos,
            completo=True,
            ahora_dt=ahora_1 + timedelta(minutes=6),
        )
        assert res_dup["duplicados"] == 2
        assert res_dup["nuevos"] == 0

        # Corrección: misma URL c1 con nuevo resumen/título genera fila nueva que reemplaza a la anterior
        rss_estado[0] = RSS_OFICIAL.replace(
            b"Resumen inicial sobre inflacion, reservas y tasa de politica monetaria.",
            b"Fe de erratas: el comunicado ajusto la tasa de referencia en 100 pb.",
        )
        res_corr = app_obs.ingestar(
            base,
            repo_obs=observatorio_repo,
            descargador=descargador,
            ejes=ejes,
            fuentes=fuentes,
            observatorio_cfg=cfg_obs,
            universo=universo,
            bonos=bonos,
            ahora_dt=ahora_1 + timedelta(minutes=40),
        )
        assert res_corr["correcciones"] == 1
        assert res_corr["duplicados"] == 1
        vigentes = observatorio_repo.listar_documentos_vigentes(base)
        assert len(vigentes) == 2
        assert any("Fe de erratas" in (d["resumen"] or "") for d in vigentes)
    finally:
        cliente.cerrar()
        repo_cli.cerrar()
        base.close()


def test_ingesta_respeta_cancelacion_y_detecta_feeds_vacios_y_purga(tmp_path: Path):
    bd = tmp_path / "obs_vacios.db"
    base = conexion.abrir(bd)
    ejes = cargar_ejes()
    cfg_obs = cargar_observatorio()
    fuentes = [_fuentes_prueba()[0], _fuentes_prueba()[1]]

    repo_cli = RepositorioSQLite.abrir(bd)
    rss_vacio = [b'<rss version="2.0"><channel></channel></rss>']
    cliente = ClienteHttp(repo_cli, transport=_transporte_falso(rss_vacio, fallar_caida=False), espera_base=0.0)
    descargador = DescargadorNoticias(cliente)
    base_dt = datetime(2026, 12, 8, 10, 0, tzinfo=timezone.utc)

    try:
        # Cancelación antes de empezar la segunda fuente
        llamadas: list[int] = [0]

        def cancelar_despues_de_una() -> bool:
            return llamadas[0] >= 1

        def progreso(_paso: str, _texto: str, _avance: float | None, _met: dict[str, Any] | None) -> None:
            llamadas[0] += 1

        res_cancel = app_obs.ingestar(
            base,
            repo_obs=observatorio_repo,
            descargador=descargador,
            ejes=ejes,
            fuentes=fuentes,
            observatorio_cfg=cfg_obs,
            cancelar_cb=cancelar_despues_de_una,
            progreso_cb=progreso,
            ahora_dt=base_dt,
        )
        assert res_cancel["cancelada"] is True
        assert res_cancel["fuentes_procesadas"] == 1

        # Tres feeds vacíos consecutivos en caida.test disparan aviso en evaluar_calidad_noticias
        for i in range(3):
            observatorio_repo.registrar_salud_noticia(
                base,
                fuente_id="fuente_rota",
                ok=True,
                duracion_ms=10,
                detalle="sin ítems",
                momento=(base_dt + timedelta(hours=i + 1)).isoformat(timespec="seconds"),
            )
        hallazgos = evaluar_calidad_noticias(base, [fuentes[1]], ahora_dt=base_dt + timedelta(hours=5))
        assert any("vacío" in h.mensaje.lower() and h.severidad == "aviso" for h in hallazgos)
    finally:
        cliente.cerrar()
        repo_cli.cerrar()
        base.close()


def test_ingesta_fuente_inexistente_o_inactiva_lanza_error(tmp_path: Path):
    base = conexion.abrir(tmp_path / "err.db")
    cliente = ClienteHttp(transport=httpx2.MockTransport(lambda _: httpx2.Response(200)), espera_base=0.0)
    try:
        with pytest.raises(ValueError, match="no encontrada|desactivada"):
            app_obs.ingestar(
                base,
                repo_obs=observatorio_repo,
                descargador=DescargadorNoticias(cliente),
                ejes=cargar_ejes(),
                fuentes=_fuentes_prueba(),
                fuente_id="inactiva_test",
            )
    finally:
        cliente.cerrar()
        base.close()


def test_descargador_acota_enriquecimiento_sin_descartar_docs_del_feed():
    rss_muchos = (
        '<?xml version="1.0" encoding="utf-8"?><rss version="2.0"><channel>'
        + "".join(
            f"<item><title>Comunicado {i}</title>"
            f"<link>https://oficial.test/c{i}</link>"
            f"<description>Resumen {i}.</description>"
            f"<pubDate>Tue, 08 Dec 2026 {10 + (i % 10):02d}:00:00 -0300</pubDate></item>"
            for i in range(6)
        )
        + "</channel></rss>"
    ).encode("utf-8")

    html_llamadas: list[str] = []

    def responder(request: httpx2.Request) -> httpx2.Response:
        url = str(request.url)
        if url.endswith("/robots.txt"):
            return httpx2.Response(200, text="User-agent: *\nAllow: /\n", headers={"content-type": "text/plain"})
        if url == "https://oficial.test/rss.xml":
            return httpx2.Response(200, content=rss_muchos, headers={"content-type": "application/rss+xml"})
        html_llamadas.append(url)
        return httpx2.Response(200, content=HTML_COMUNICADO_1, headers={"content-type": "text/html"})

    cliente = ClienteHttp(transport=httpx2.MockTransport(responder), espera_base=0.0)
    descargador = DescargadorNoticias(cliente, max_enriquecer=2, presupuesto_enriquecimiento_s=10.0)
    try:
        res = descargador.descargar_fuente(
            _fuentes_prueba()[0], ahora_dt=datetime(2026, 12, 8, 22, 0, tzinfo=timezone.utc)
        )
        assert res["ok"] is True
        assert len(res["documentos"]) == 6
        assert len(html_llamadas) == 2
        con_texto = [d for d in res["documentos"] if d.texto]
        sin_texto = [d for d in res["documentos"] if not d.texto]
        assert len(con_texto) == 2
        assert len(sin_texto) == 4
        assert all(d.resumen for d in sin_texto)
        assert any("acotado a 2" in a for a in res["avisos"])
    finally:
        cliente.cerrar()
