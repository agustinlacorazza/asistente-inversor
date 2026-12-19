"""Pruebas de integración de `/api/v1/observatorio/*` (E29, `15/06` §5)."""

from __future__ import annotations

import hashlib
import socket
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import httpx2
import pytest
from fastapi.testclient import TestClient
from inversor.adaptadores.base import RepositorioSQLite, observatorio_repo
from inversor.adaptadores.fuentes.http import ClienteHttp
from inversor.adaptadores.fuentes.noticias import sondeo
from inversor.api import dependencias as deps
from inversor.api.app import crear_app
from inversor.dominio.observatorio.documento import DocumentoNormalizado, construir_huella_contenido
from inversor.nucleo import rutas
from inversor.nucleo.fechas import ZONA


@pytest.fixture()
def entorno_api(tmp_path: Path):
    datos_dir = tmp_path / "datos"
    datos_dir.mkdir(parents=True, exist_ok=True)
    bd = datos_dir / "inversor.db"
    RepositorioSQLite.abrir(bd).cerrar()

    ant_datos = rutas.DATOS
    rutas.DATOS = datos_dir
    try:
        app = crear_app(puerto=8765, abrir_repo=lambda: RepositorioSQLite.abrir(bd))
        cliente = TestClient(app, base_url="http://127.0.0.1:8765")
        cab = {
            "Host": "127.0.0.1:8765",
            "Origin": "http://127.0.0.1:8765",
            "Sec-Fetch-Site": "same-origin",
            "X-Inversor": "1",
        }
        res_ses = cliente.post("/api/v1/sesion", json={"k": app.state.inversor.sesion.secreto_inicial}, headers=cab)
        assert res_ses.status_code == 204
        yield {"cliente": cliente, "cab": cab, "bd": bd}
    finally:
        rutas.DATOS = ant_datos


def _doc(url: str, *, titulo: str) -> DocumentoNormalizado:
    h_url = hashlib.sha256(url.encode("utf-8")).hexdigest()
    return DocumentoNormalizado(
        fuente="bcra_prensa",
        origen="feed",
        url=url,
        url_segura=True,
        huella_url=h_url,
        titulo=titulo,
        resumen="resumen de prueba",
        texto="texto de prueba",
        idioma="es",
        ambito="nacional",
        oficial=True,
        publicado=datetime(2026, 12, 1, 12, 0, tzinfo=ZONA),
        marcas=(),
        huella_contenido=construir_huella_contenido(titulo, "resumen de prueba", "texto de prueba"),
    )


def test_estado_vacio(entorno_api):
    c, cab = entorno_api["cliente"], entorno_api["cab"]
    r = c.get("/api/v1/observatorio/estado", headers=cab)
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["ultima_ingesta"] is None
    assert cuerpo["ingesta_en_curso"] is False
    assert cuerpo["documentos_del_periodo"] == 0


def test_documentos_lista_y_detalle(entorno_api):
    c, cab, bd = entorno_api["cliente"], entorno_api["cab"], entorno_api["bd"]
    repo = RepositorioSQLite.abrir(bd)
    try:
        resultado = observatorio_repo.guardar_lote_fuente(
            repo.conexion, [(_doc("https://bcra.test/1", titulo="un comunicado"), {})], version_clasificador="v1"
        )
    finally:
        repo.cerrar()
    doc_id = resultado["ids"][0]

    r_lista = c.get("/api/v1/observatorio/documentos", headers=cab)
    assert r_lista.status_code == 200
    items = r_lista.json()["items"]
    assert len(items) == 1
    assert items[0]["titulo"] == "un comunicado"

    r_detalle = c.get(f"/api/v1/observatorio/documentos/{doc_id}", headers=cab)
    assert r_detalle.status_code == 200
    assert r_detalle.json()["extracto"] == "texto de prueba"

    r_404 = c.get("/api/v1/observatorio/documentos/999999", headers=cab)
    assert r_404.status_code == 404
    assert r_404.json()["codigo"] == "observatorio_documento_no_encontrado"


def test_dossier_404_si_no_existe(entorno_api):
    c, cab = entorno_api["cliente"], entorno_api["cab"]
    r = c.get("/api/v1/observatorio/dossier?corrida=1", headers=cab)
    assert r.status_code == 404
    assert r.json()["codigo"] == "observatorio_sin_dossier"


def test_tesis_404_si_no_existe(entorno_api):
    c, cab = entorno_api["cliente"], entorno_api["cab"]
    r = c.get("/api/v1/observatorio/tesis", headers=cab)
    assert r.status_code == 404
    assert r.json()["codigo"] == "observatorio_sin_tesis"


def test_tesis_historial_vacio(entorno_api):
    c, cab = entorno_api["cliente"], entorno_api["cab"]
    r = c.get("/api/v1/observatorio/tesis/historial", headers=cab)
    assert r.status_code == 200
    assert r.json() == []


def test_senales_y_aciertos_vacios(entorno_api):
    c, cab = entorno_api["cliente"], entorno_api["cab"]
    assert c.get("/api/v1/observatorio/senales", headers=cab).json() == []
    tablero = c.get("/api/v1/observatorio/aciertos", headers=cab).json()
    assert tablero["pocas_observaciones"] is True
    assert tablero["total_evaluadas"] == 0


def test_ejes_y_agenda(entorno_api):
    c, cab = entorno_api["cliente"], entorno_api["cab"]
    ejes = c.get("/api/v1/observatorio/ejes", headers=cab).json()
    assert any(e["id"] == "AR-ACT" for e in ejes)
    agenda = c.get("/api/v1/observatorio/agenda?desde=2026-12-10&hasta=2027-02-01", headers=cab)
    assert agenda.status_code == 200
    eventos = agenda.json()
    assert isinstance(eventos, list)
    assert any(ev["tipo"] == "pago_bono" and ev["eje"] == "AR-DEU" for ev in eventos)


_RSS_GRABADO = (
    '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Medio inventado</title>'
    "<item><title>Nota uno</title><link>https://medio.test/n1</link></item>"
    "<item><title>Nota dos</title><link>https://medio.test/n2</link></item></channel></rss>"
).encode("utf-8")

_HTML_INDICE_GRABADO = b"""<!DOCTYPE html><html><head><title>RSS</title></head><body>
<a href="/rss/pages/economia.xml">Economia</a><a href="/rss/pages/finanzas.xml">Finanzas</a>
<a href="https://otro.test/rss/x.xml">Ajeno</a><a href="/nota/1">nota</a></body></html>"""


class _red_simulada:
    """Reemplaza el sondeo real (`deps.sondear_feed`) por uno con respuestas grabadas y el DNS por una IP pública."""

    def __init__(self, cuerpo: bytes, *, content_type: str = "application/rss+xml", estado: int = 200) -> None:
        self._cuerpo, self._ct, self._estado = cuerpo, content_type, estado
        self.pedidos: list[str] = []
        self._parches: list = []

    def _handler(self, req: httpx2.Request) -> httpx2.Response:
        self.pedidos.append(str(req.url))
        if req.url.path == "/robots.txt":
            return httpx2.Response(404)
        return httpx2.Response(self._estado, headers={"Content-Type": self._ct}, content=self._cuerpo)

    def _sondear(self, url: str):
        with ClienteHttp(transport=httpx2.MockTransport(self._handler), espera_base=0.0) as cli:
            return sondeo.sondear_feed(url, cliente=cli)

    def _sondear_fuente(self, fuente):
        with ClienteHttp(transport=httpx2.MockTransport(self._handler), espera_base=0.0) as cli:
            return sondeo.sondear_fuente(fuente, cliente=cli)

    def __enter__(self):
        self._parches = [
            mock.patch.object(deps, "sondear_feed", self._sondear),
            mock.patch.object(deps, "sondear_fuente_noticias", self._sondear_fuente),
            mock.patch(
                "socket.getaddrinfo",
                return_value=[(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))],
            ),
        ]
        for parche in self._parches:
            parche.start()
        return self

    def __exit__(self, *_exc) -> None:
        for parche in reversed(self._parches):
            parche.stop()


def test_fuentes_lista_patch_y_post(entorno_api):
    c, cab = entorno_api["cliente"], entorno_api["cab"]
    fuentes = c.get("/api/v1/observatorio/fuentes", headers=cab).json()
    assert len(fuentes) >= 1
    con_url = next(f for f in fuentes if f["url"] is not None)
    sin_url = next((f for f in fuentes if f["url"] is None), None)

    r_patch = c.patch(f"/api/v1/observatorio/fuentes/{con_url['id']}", json={"activa": True}, headers=cab)
    assert r_patch.status_code == 200
    assert r_patch.json()["activa"] is True

    if sin_url is not None:
        r_409 = c.patch(f"/api/v1/observatorio/fuentes/{sin_url['id']}", json={"activa": True}, headers=cab)
        assert r_409.status_code == 409
        assert r_409.json()["codigo"] == "observatorio_fuente_sin_url"

    r_404 = c.patch("/api/v1/observatorio/fuentes/no_existe", json={"activa": True}, headers=cab)
    assert r_404.status_code == 404

    r_post_malo = c.post(
        "/api/v1/observatorio/fuentes",
        json={"nombre": "Medio malicioso", "url": "https://localhost/rss", "ambito": "nacional", "idioma": "es"},
        headers=cab,
    )
    assert r_post_malo.status_code == 422
    assert r_post_malo.json()["codigo"] == "observatorio_fuente_invalida"

    with _red_simulada(_RSS_GRABADO):
        r_post_ok = c.post(
            "/api/v1/observatorio/fuentes",
            json={"nombre": "Medio nuevo", "url": "https://medio-nuevo.test/rss", "ambito": "nacional", "idioma": "es"},
            headers=cab,
        )
    assert r_post_ok.status_code == 201
    creada = r_post_ok.json()
    assert creada["activa"] is False
    assert creada["propia"] is True


def test_ingesta_lanza_trabajo_y_limita_reintentos(entorno_api):
    c, cab, bd = entorno_api["cliente"], entorno_api["cab"], entorno_api["bd"]
    r = c.post("/api/v1/observatorio/ingesta", json={}, headers=cab)
    assert r.status_code == 202
    assert r.json()["trabajo_id"]

    repo = RepositorioSQLite.abrir(bd)
    try:
        reciente = (datetime.now(timezone.utc)).isoformat(timespec="seconds")
        repo.conexion.execute(
            "INSERT INTO trabajos (id, tipo, estado, carril, opciones_json, creado, terminado) VALUES (?,?,?,?,?,?,?)",
            ("t-reciente", "ingesta_noticias", "terminado", "calculo", "{}", reciente, reciente),
        )
        repo.conexion.commit()
    finally:
        repo.cerrar()

    r2 = c.post("/api/v1/observatorio/ingesta", json={}, headers=cab)
    assert r2.status_code == 429
    assert r2.json()["codigo"] == "observatorio_ingesta_reciente"

    r3 = c.post("/api/v1/observatorio/ingesta", json={"completo": True}, headers=cab)
    assert r3.status_code == 202
    assert r3.json()["trabajo_id"]


def test_fuente_propia_activada_sigue_activa_en_la_proxima_lectura(entorno_api):
    """H1: POST 201 -> PATCH 200 (activa) -> GET tiene que listarla activa (antes volvía a inactiva)."""
    c, cab = entorno_api["cliente"], entorno_api["cab"]
    with _red_simulada(_RSS_GRABADO):
        r_post = c.post(
            "/api/v1/observatorio/fuentes",
            json={
                "nombre": "Medio propio",
                "url": "https://www.medio-h1.test/rss",
                "ambito": "nacional",
                "idioma": "es",
            },
            headers=cab,
        )
    assert r_post.status_code == 201
    fid = r_post.json()["id"]
    r_patch = c.patch(f"/api/v1/observatorio/fuentes/{fid}", json={"activa": True}, headers=cab)
    assert r_patch.status_code == 200
    assert r_patch.json()["activa"] is True
    lista = c.get("/api/v1/observatorio/fuentes", headers=cab).json()
    assert [(f["id"], f["activa"]) for f in lista if f["id"] == fid] == [(fid, True)]
    r_off = c.patch(f"/api/v1/observatorio/fuentes/{fid}", json={"activa": False}, headers=cab)
    assert r_off.status_code == 200
    lista = c.get("/api/v1/observatorio/fuentes", headers=cab).json()
    assert [(f["id"], f["activa"]) for f in lista if f["id"] == fid] == [(fid, False)]


def _post_fuente(c, cab, url, nombre="Medio"):
    return c.post(
        "/api/v1/observatorio/fuentes",
        json={"nombre": nombre, "url": url, "ambito": "nacional", "idioma": "es"},
        headers=cab,
    )


def test_agregar_una_pagina_html_da_422_con_candidatos_y_no_guarda(entorno_api):
    c, cab = entorno_api["cliente"], entorno_api["cab"]
    antes = len(c.get("/api/v1/observatorio/fuentes", headers=cab).json())
    with _red_simulada(_HTML_INDICE_GRABADO, content_type="text/html; charset=utf-8"):
        r = _post_fuente(c, cab, "https://www.medio-indice.test/contenidos/rss.html")
    assert r.status_code == 422
    cuerpo = r.json()
    assert cuerpo["codigo"] == "observatorio_fuente_no_es_feed"
    assert [x["url"] for x in cuerpo["candidatos"]] == [
        "https://www.medio-indice.test/rss/pages/economia.xml",
        "https://www.medio-indice.test/rss/pages/finanzas.xml",
    ]
    assert cuerpo["candidatos"][0]["titulo"] == "Economia"
    assert len(c.get("/api/v1/observatorio/fuentes", headers=cab).json()) == antes


def test_agregar_una_direccion_que_no_se_pudo_leer_da_422_con_el_motivo_y_no_guarda(entorno_api):
    c, cab = entorno_api["cliente"], entorno_api["cab"]
    antes = len(c.get("/api/v1/observatorio/fuentes", headers=cab).json())
    with _red_simulada(b"no existe", content_type="text/html", estado=404):
        r = _post_fuente(c, cab, "https://www.medio-caido.test/rss.xml")
    assert r.status_code == 422
    cuerpo = r.json()
    assert cuerpo["codigo"] == "observatorio_fuente_no_legible"
    assert "404" in cuerpo["detail"]
    assert "candidatos" not in cuerpo
    assert len(c.get("/api/v1/observatorio/fuentes", headers=cab).json()) == antes


def test_agregar_un_feed_valido_guarda_verificada_hoy_y_permite_otra_del_mismo_sitio(entorno_api):
    c, cab = entorno_api["cliente"], entorno_api["cab"]
    with _red_simulada(_RSS_GRABADO):
        r1 = _post_fuente(c, cab, "https://www.medio-doble.test/rss/economia.xml", "Economía")
        r2 = _post_fuente(c, cab, "https://www.medio-doble.test/rss/finanzas.xml", "Finanzas")
        r3 = _post_fuente(c, cab, "https://www.medio-doble.test/rss/finanzas.xml", "Finanzas otra vez")
    assert r1.status_code == 201 and r2.status_code == 201
    assert r1.json()["id"] != r2.json()["id"]
    assert r3.status_code == 422 and r3.json()["codigo"] == "observatorio_fuente_invalida"
    assert "ya está" in r3.json()["detail"].lower()
    r_act = c.patch(f"/api/v1/observatorio/fuentes/{r1.json()['id']}", json={"activa": True}, headers=cab)
    assert r_act.status_code == 200 and r_act.json()["activa"] is True


def test_probar_ahora_una_fuente_propia_actualiza_la_salud(entorno_api):
    c, cab = entorno_api["cliente"], entorno_api["cab"]
    with _red_simulada(_RSS_GRABADO) as red:
        fid = _post_fuente(c, cab, "https://www.medio-probar.test/rss.xml").json()["id"]
        r = c.post(f"/api/v1/observatorio/fuentes/{fid}/probar", headers=cab)
        assert r.status_code == 200
        cuerpo = r.json()
        assert cuerpo["es_feed"] is True and cuerpo["items"] == 2 and cuerpo["motivo"] is None
        assert cuerpo["fuente"]["id"] == fid
        assert cuerpo["fuente"]["salud"]["ultimo_ok"] is not None
        assert cuerpo["fuente"]["salud"]["ultimo_error"] is None
    assert any(p.endswith("/rss.xml") for p in red.pedidos)
    lista = c.get("/api/v1/observatorio/fuentes", headers=cab).json()
    assert next(f for f in lista if f["id"] == fid)["salud"]["ultimo_ok"] is not None


def test_probar_ahora_con_error_registra_la_falla_con_su_motivo(entorno_api):
    c, cab = entorno_api["cliente"], entorno_api["cab"]
    with _red_simulada(_RSS_GRABADO):
        fid = _post_fuente(c, cab, "https://www.medio-falla.test/rss.xml").json()["id"]
    with _red_simulada(b"caido", content_type="text/html", estado=404):
        r = c.post(f"/api/v1/observatorio/fuentes/{fid}/probar", headers=cab)
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["es_feed"] is False and "404" in cuerpo["motivo"]
    salud = cuerpo["fuente"]["salud"]
    assert salud["ultimo_error"] is not None and "404" in salud["detalle"]


def test_probar_ahora_una_pagina_devuelve_candidatos_y_fuente_desconocida_es_404(entorno_api):
    c, cab = entorno_api["cliente"], entorno_api["cab"]
    with _red_simulada(_RSS_GRABADO):
        fid = _post_fuente(c, cab, "https://www.medio-pagina.test/rss.xml").json()["id"]
    with _red_simulada(_HTML_INDICE_GRABADO, content_type="text/html"):
        r = c.post(f"/api/v1/observatorio/fuentes/{fid}/probar", headers=cab)
    assert r.status_code == 200
    assert r.json()["es_feed"] is False and len(r.json()["candidatos"]) == 2
    assert c.post("/api/v1/observatorio/fuentes/no_existe/probar", headers=cab).status_code == 404
