"""Pruebas de integración completas de `/api/v1/*`, SSE (`: ping`, `Last-Event-ID`), variantes y `problem+json`."""

from __future__ import annotations

import json
import socket
import threading
import time
from pathlib import Path
from unittest import mock

import pytest
from inversor.adaptadores.base import RepositorioSQLite
from inversor.api import dependencias as deps
from inversor.api import servidor
from inversor.nucleo import rutas
from tests import base_de_prueba
from tests.seguridad._helpers_api import canjear_sesion, pedir_http
from tests.unidad.test_agentes import ClienteFalso


@pytest.fixture()
def entorno_v1(tmp_path: Path):
    datos = tmp_path / "datos"
    informes = tmp_path / "informes"
    base = base_de_prueba.crear(datos / "inversor.db")
    base.close()

    with mock.patch.object(rutas, "DATOS", datos), mock.patch.object(rutas, "INFORMES", informes):
        repo = RepositorioSQLite.abrir(datos / "inversor.db")
        try:
            res = deps.correr_mensual(
                repo, ia=True, actualizar_datos=False, log=lambda _: None, cliente=ClienteFalso(), guardar=True
            )
            cid = res["corrida"]
        finally:
            repo.cerrar()

        srv = servidor.servir(puerto=0, abrir_navegador=False)
        try:
            puerto = srv.server_address[1]
            cookie = canjear_sesion(puerto, srv.secreto_arranque)
            yield puerto, cookie, cid, srv
        finally:
            srv.apagar()


def test_informes_analisis_variante_aprobacion_y_archivo(entorno_v1):
    puerto, cookie, cid, _ = entorno_v1

    st, _, body = pedir_http(puerto, "GET", "/api/v1/informes", cookie=cookie)
    assert st == 200
    lista = json.loads(body)
    assert lista["items"][0]["id"] == cid

    st, _, body = pedir_http(puerto, "GET", "/api/v1/informes/ultimo", cookie=cookie)
    assert st == 200
    inf = json.loads(body)
    assert inf["corrida"] == cid
    assert isinstance(inf["ccl"]["valor"], str)
    assert isinstance(inf["recomendacion"]["aporte"], str)
    assert 0 <= inf["recomendacion"]["filas"][0]["peso"] <= 1
    assert inf["analisis"]["version"] == 1
    assert inf["analisis"]["secciones_total"] == 8

    # Análisis detallado y 8 secciones
    st, _, body = pedir_http(puerto, "GET", f"/api/v1/informes/{cid}/analisis/1", cookie=cookie)
    assert st == 200
    an = json.loads(body)
    assert len(an["secciones"]) == 8
    assert an["variante"] is not None

    # Elegir variante con ajustes IA
    st, _, body = pedir_http(
        puerto,
        "POST",
        f"/api/v1/informes/{cid}/variante",
        cuerpo={"variante": "con_ajustes_ia", "analisis_version": 1},
        cookie=cookie,
    )
    assert st == 200
    assert json.loads(body)["variante"] == "con_ajustes_ia"

    # Aprobar una vez -> 200; segunda vez -> 409 ya_aprobada (D-08)
    st1, _, _ = pedir_http(puerto, "POST", f"/api/v1/informes/{cid}/aprobacion", cuerpo={}, cookie=cookie)
    assert st1 == 200
    st2, hdrs2, body2 = pedir_http(puerto, "POST", f"/api/v1/informes/{cid}/aprobacion", cuerpo={}, cookie=cookie)
    assert st2 == 409
    assert "application/problem+json" in hdrs2["content-type"]
    assert json.loads(body2)["codigo"] == "ya_aprobada"

    # Descarga MD
    st_md, hdrs_md, body_md = pedir_http(puerto, "GET", f"/api/v1/informes/{cid}/archivo.md", cookie=cookie)
    assert st_md == 200
    assert "attachment" in hdrs_md["content-disposition"].lower()
    assert b"#" in body_md


def test_planes_etag_costos_mercado_sistema_y_auditoria(entorno_v1):
    puerto, cookie, cid, _ = entorno_v1

    # ETag y 304 en paquete
    st, hdrs, _ = pedir_http(puerto, "GET", "/api/v1/planes/paquete", cookie=cookie)
    assert st == 200
    etag = hdrs["etag"]
    st304, _, _ = pedir_http(
        puerto,
        "GET",
        "/api/v1/planes/paquete",
        cabeceras={"If-None-Match": etag},
        cookie=cookie,
    )
    assert st304 == 304

    # Aporte y simulación
    st, _, body = pedir_http(puerto, "PUT", "/api/v1/aportes/2026-12", cuerpo={"monto": "750000"}, cookie=cookie)
    assert st == 200
    assert json.loads(body)["propio"] is True

    st, _, body = pedir_http(
        puerto,
        "POST",
        "/api/v1/simulaciones",
        cuerpo={"pesos": {"mercado_amplio": 1.0}, "aporte": "300", "anios": 3},
        cookie=cookie,
    )
    assert st == 200
    assert len(json.loads(body)["p50"]) == 37

    # Brokers, comisiones y cálculo de costos
    st, _, body = pedir_http(puerto, "GET", "/api/v1/brokers", cookie=cookie)
    assert st == 200
    assert len(json.loads(body)["brokers"]) >= 1
    st, _, body = pedir_http(
        puerto,
        "POST",
        "/api/v1/costos/calculo",
        cuerpo={"monto_ars": "100000", "clase": "cedear", "lado": "compra"},
        cookie=cookie,
    )
    assert st == 200
    assert len(json.loads(body)["desgloses"]) >= 1

    # Mercado y fuentes
    st, _, body = pedir_http(puerto, "GET", "/api/v1/mercado/series/dolar:ccl", cookie=cookie)
    assert st == 200
    assert json.loads(body)["puntos"]
    st, _, _ = pedir_http(puerto, "GET", "/api/v1/fuentes", cookie=cookie)
    assert st == 200

    # Preferencias: S-06 rechaza pin_fallos
    st_pin, _, body_pin = pedir_http(
        puerto, "PUT", "/api/v1/preferencias/pin_fallos", cuerpo={"valor": 0}, cookie=cookie
    )
    assert st_pin == 422
    assert json.loads(body_pin)["codigo"] == "validacion"

    # Diagnóstico, respaldo y auditoría
    st, _, body = pedir_http(puerto, "GET", "/api/v1/sistema/diagnostico", cookie=cookie)
    assert st == 200
    assert json.loads(body)["cadena_auditoria_ok"] is True
    st, _, _ = pedir_http(puerto, "POST", "/api/v1/sistema/respaldo", cuerpo={}, cookie=cookie)
    assert st == 201
    st, _, body = pedir_http(puerto, "GET", "/api/v1/auditoria", cookie=cookie)
    assert st == 200
    assert json.loads(body)["items"]


def test_sse_formato_ping_y_last_event_id(tmp_path: Path):
    datos = tmp_path / "datos"
    informes = tmp_path / "informes"
    base_de_prueba.crear(datos / "inversor.db").close()

    pausa = threading.Event()
    en_paso = threading.Event()

    def trabajo_pausado(repo, ctx):
        ctx.paso("planes", "empieza")
        ctx.detalle("planes", "Paso 1 completo", avance=0.5)
        en_paso.set()
        pausa.wait(timeout=3.0)
        ctx.paso("planes", "termina", duracion_ms=20)
        return {"corrida_id": 1}

    with (
        mock.patch.object(rutas, "DATOS", datos),
        mock.patch.object(rutas, "INFORMES", informes),
        mock.patch.object(servidor, "_ejecutor_planes_defecto", side_effect=trabajo_pausado),
    ):
        srv = servidor.servir(puerto=0, abrir_navegador=False)
        srv._estado.ping_sse_s = 0.05
        try:
            puerto = srv.server_address[1]
            cookie = canjear_sesion(puerto, srv.secreto_arranque)

            st, _, body = pedir_http(
                puerto,
                "POST",
                "/api/v1/trabajos",
                cuerpo={"tipo": "planes", "opciones": {"descargar": False}},
                cookie=cookie,
            )
            assert st == 202
            tid = json.loads(body)["trabajo_id"]
            assert en_paso.wait(timeout=2.0)

            with socket.create_connection(("127.0.0.1", puerto), timeout=5) as sock:
                sock.sendall(
                    (
                        f"GET /api/v1/trabajos/{tid}/eventos HTTP/1.1\r\n"
                        f"Host: 127.0.0.1:{puerto}\r\n"
                        f"Cookie: {cookie}\r\n\r\n"
                    ).encode("ascii")
                )
                acum = b""
                limite = time.monotonic() + 2.0
                while time.monotonic() < limite and b": ping" not in acum:
                    acum += sock.recv(4096)
                texto_sse = acum.decode("utf-8", "replace")
                assert "retry: 2000" in texto_sse
                assert ": ping" in texto_sse
                assert "event: paso" in texto_sse
                assert "id: 1" in texto_sse

            pausa.set()
            srv.gestor.esperar(tid, timeout=3.0)

            # Reanudar con Last-Event-ID: 1 -> solo recibe eventos posteriores a orden 1
            st_re, _, body_re = pedir_http(
                puerto,
                "GET",
                f"/api/v1/trabajos/{tid}/eventos",
                cabeceras={"Last-Event-ID": "1"},
                cookie=cookie,
            )
            assert st_re == 200
            re_txt = body_re.decode("utf-8")
            assert "id: 1\n" not in re_txt
            assert "id: 2" in re_txt
            assert "event: fin" in re_txt

            # Filtro ?tipos=fin
            st_f, _, body_f = pedir_http(
                puerto,
                "GET",
                f"/api/v1/trabajos/{tid}/eventos?tipos=fin",
                cookie=cookie,
            )
            assert st_f == 200
            assert "event: detalle" not in body_f.decode("utf-8")
            assert "event: fin" in body_f.decode("utf-8")

            # Actividad y exportación
            st_a, _, body_a = pedir_http(puerto, "GET", "/api/v1/actividad", cookie=cookie)
            assert st_a == 200
            assert any(x["id"] == tid for x in json.loads(body_a)["items"])
            st_e, _, body_e = pedir_http(puerto, "GET", f"/api/v1/trabajos/{tid}/exportacion", cookie=cookie)
            assert st_e == 200
            assert tid.encode("ascii") in body_e
        finally:
            pausa.set()
            srv.apagar()
