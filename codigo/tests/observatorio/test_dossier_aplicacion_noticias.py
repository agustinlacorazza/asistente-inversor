"""Pruebas de aplicación: `preparar_dossier`, descarte `sin_eje` y gancho en corrida mensual (E25)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx2
from inversor.adaptadores.base import RepositorioSQLite, observatorio_repo
from inversor.adaptadores.fuentes.http import ClienteHttp
from inversor.adaptadores.fuentes.noticias.adaptador import DescargadorNoticias
from inversor.aplicacion import observatorio as app_obs
from inversor.config.carga import cargar_agenda, cargar_ejes, cargar_observatorio, config
from inversor.config.modelos_observatorio import FuenteNoticias

RSS_MIXTO = b"""<?xml version="1.0" encoding="utf-8"?>
<rss version="2.0">
  <channel>
    <title>Medio Prueba</title>
    <item>
      <title>ejemplo inventado bcra tasa badlar y reservas internacionales</title>
      <link>https://medio.test/eco-1</link>
      <description>Analisis de politica monetaria, badlar y liquidez bancaria del BCRA.</description>
      <pubDate>Tue, 08 Dec 2026 11:00:00 -0300</pubDate>
    </item>
    <item>
      <title>ejemplo inventado concierto de rock este fin de semana</title>
      <link>https://medio.test/ocio-2</link>
      <description>Espectaculos musicales sin vinculacion economica o financiera.</description>
      <pubDate>Tue, 08 Dec 2026 12:00:00 -0300</pubDate>
    </item>
  </channel>
</rss>
"""


def test_ingestar_descarta_medios_sin_eje_y_prepara_dossier_en_base(tmp_path: Path):
    bd = tmp_path / "app_dossier.db"
    repo = RepositorioSQLite.abrir(bd)
    ejes = cargar_ejes()
    cfg_obs = cargar_observatorio()
    fuente_medio = FuenteNoticias(
        id="medio_test",
        nombre="Medio Prueba",
        tipo="rss",
        url="https://medio.test/rss.xml",
        url_verificada=datetime(2026, 12, 8).date(),
        host_permitidos=["medio.test"],
        ambito="nacional",
        idioma="es",
        oficial=False,
        texto_completo=False,
        ejes_sugeridos=[],
        activa=True,
        nota_terminos="Prueba sintética",
    )

    def responder(req: httpx2.Request) -> httpx2.Response:
        if str(req.url).endswith("/robots.txt"):
            return httpx2.Response(200, text="User-agent: *\nAllow: /\n", headers={"content-type": "text/plain"})
        if str(req.url) == "https://medio.test/rss.xml":
            return httpx2.Response(200, content=RSS_MIXTO, headers={"content-type": "application/rss+xml"})
        return httpx2.Response(404)

    cliente = ClienteHttp(repo, transport=httpx2.MockTransport(responder), espera_base=0.0)
    ahora_1 = datetime(2026, 12, 8, 16, 0, tzinfo=timezone.utc)
    try:
        res = app_obs.ingestar(
            repo.conexion,
            repo_obs=observatorio_repo,
            descargador=DescargadorNoticias(cliente),
            ejes=ejes,
            fuentes=[fuente_medio],
            observatorio_cfg=cfg_obs,
            universo=config("universo"),
            bonos=config("bonos"),
            ahora_dt=ahora_1,
        )
        assert res["nuevos"] == 1
        assert res["sin_eje"] == 1
        vigentes = observatorio_repo.listar_documentos_vigentes(repo.conexion)
        assert len(vigentes) == 1
        assert "bcra" in vigentes[0]["titulo"]

        d_norm = app_obs.preparar_dossier(
            repo.conexion,
            repo_obs=observatorio_repo,
            ejes=ejes,
            observatorio_cfg=cfg_obs,
            bonos_datos=config("bonos"),
            agenda_eventos=cargar_agenda().eventos,
            perfil="normal",
            desde_dt=ahora_1 - timedelta(days=7),
            hasta_dt=ahora_1,
            ahora_dt=ahora_1,
        )
        assert d_norm["documentos"] == 1
        leido = observatorio_repo.leer_dossier_por_huella(repo.conexion, d_norm["huella"], perfil="normal")
        assert leido is not None
        assert leido["contenido"]["ejes"]["AR-MON"]["historias"]
    finally:
        cliente.cerrar()
        repo.cerrar()
