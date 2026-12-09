"""Pruebas de tolerancia de `GET /api/v1/informes/ultimo` ante corridas incompletas o legadas."""

from __future__ import annotations

import json
import math
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

from inversor.api import servidor
from inversor.nucleo import rutas

from tests import base_de_prueba
from tests.seguridad._helpers_api import canjear_sesion, pedir_http


@contextmanager
def _servidor_con_corridas(tmp_path: Path, corridas: list[tuple[str, str, str, str | None]]):
    datos = tmp_path / "datos"
    inf = tmp_path / "informes"
    base = base_de_prueba.crear(datos / "inversor.db")
    try:
        for fecha, estado, raw_json, aprobada in corridas:
            base.execute(
                "INSERT INTO corridas (fecha, creado, estado, json, aprobada) VALUES (?, ?, ?, ?, ?)",
                (fecha, f"{fecha}T10:00:00Z", estado, raw_json, aprobada),
            )
        base.commit()
    finally:
        base.close()

    with mock.patch.object(rutas, "DATOS", datos), mock.patch.object(rutas, "INFORMES", inf):
        srv = servidor.servir(puerto=0, abrir_navegador=False)
        try:
            yield srv
        finally:
            srv.apagar()


def test_ultimo_informe_tolera_corrida_con_campos_nulos_nan_y_fechas_legadas(tmp_path: Path) -> None:
    payload_feo = {
        "fecha": "09/12/2026",
        "generado": "09/12/2026 14:35",
        "ccl": float("nan"),
        "criticos": None,
        "avisos": None,
        "fuentes": [{"id": "dolar", "ok": True}, "invalido"],
        "tablero": {"bonos": [{"tir": float("inf")}, "basura"], "raro": None},
        "series": {"merval": [1.0, float("nan"), float("-inf")]},
        "bonos": [{"ticker": "AL30", "tir": float("nan")}],
        "recomendacion": None,
        "resumen": None,
        "flujos": None,
        "estres": [{"nombre": "Suba", "impacto": float("nan")}],
    }
    corridas = [
        (
            "2026-12-09",
            "PARCIAL",
            json.dumps(payload_feo, allow_nan=True),
            "09/12/2026 15:00",
        ),
        # Fila posterior corrupta o vacia que debe saltearse en lugar de romper con 500
        ("2026-12-09", "ERROR", "{}", None),
    ]
    with _servidor_con_corridas(tmp_path, corridas) as srv:
        puerto = srv.server_address[1]
        cookie = canjear_sesion(puerto, srv.secreto_arranque)
        estado, _, body = pedir_http(puerto, "GET", "/api/v1/informes/ultimo", cookie=cookie)
        assert estado == 200, body.decode("utf-8", errors="replace")
        texto = body.decode("utf-8")
        assert not any(tok in texto for tok in ("NaN", "Infinity", "-Infinity"))
        data = json.loads(texto)
        assert data["corrida"] == 1
        assert data["estado"] == "PARCIAL"
        assert data["fecha"] == "2026-12-09"
        assert data["ccl"]["valor"] is None
        assert data["series"]["merval"] == [1.0, None, None]
        assert data["tablero"]["bonos"] == [{"tir": None}]
        assert data["tablero"]["raro"] == []
        assert data["recomendacion"]["filas"] == []
        assert math.isfinite(float(data["recomendacion"]["aporte"]))

        st_id, _, body_id = pedir_http(puerto, "GET", "/api/v1/informes/1", cookie=cookie)
        assert st_id == 200, body_id.decode("utf-8", errors="replace")


def test_ultimo_informe_devuelve_404_si_solo_hay_corridas_vacias(tmp_path: Path) -> None:
    corridas = [
        ("2026-12-09", "PENDIENTE", "{}", None),
        ("2026-12-09", "PENDIENTE", "   ", None),
    ]
    with _servidor_con_corridas(tmp_path, corridas) as srv:
        puerto = srv.server_address[1]
        cookie = canjear_sesion(puerto, srv.secreto_arranque)
        estado, _, _ = pedir_http(puerto, "GET", "/api/v1/informes/ultimo", cookie=cookie)
        assert estado == 404


def test_listar_informes_legado_planes_sin_huella_y_error_config_422(tmp_path: Path) -> None:
    datos = tmp_path / "datos"
    inf = tmp_path / "informes"
    base = base_de_prueba.crear(datos / "inversor.db")
    try:
        cur = base.execute(
            "INSERT INTO corridas (fecha, creado, estado, json, aprobada) VALUES (?, ?, ?, ?, ?)",
            ("09/12/2026", "2026-12-09T10:00:00Z", "ok", json.dumps({"fecha": "09/12/2026"}), None),
        )
        cid = cur.lastrowid
        base.execute(
            "INSERT INTO paquetes_plan (corrida_id, huella, version_motor, json, creado) VALUES (?, ?, ?, ?, ?)",
            (cid, "h1", "1.0", json.dumps({"estado": "ok", "planes": []}), "2026-12-09T10:00:00Z"),
        )
        base.commit()
    finally:
        base.close()

    (datos / "perfil_usuario.json").write_text("{json invalido", encoding="utf-8")

    with mock.patch.object(rutas, "DATOS", datos), mock.patch.object(rutas, "INFORMES", inf):
        srv = servidor.servir(puerto=0, abrir_navegador=False)
        puerto = srv.server_address[1]
        try:
            cookie = canjear_sesion(puerto, srv.secreto_arranque)

            st_inf, _, body_inf = pedir_http(puerto, "GET", "/api/v1/informes", cookie=cookie)
            assert st_inf == 200, body_inf.decode("utf-8", errors="replace")
            assert json.loads(body_inf)["items"][0]["fecha"] == "2026-12-09"

            st_paq, hdrs_paq, body_paq = pedir_http(puerto, "GET", "/api/v1/planes/paquete", cookie=cookie)
            assert st_paq == 200, body_paq.decode("utf-8", errors="replace")
            assert hdrs_paq.get("etag") == '"sin-huella"' or hdrs_paq.get("ETag") == '"sin-huella"'

            st_perf, _, body_perf = pedir_http(puerto, "GET", "/api/v1/perfil", cookie=cookie)
            assert st_perf == 422, body_perf.decode("utf-8", errors="replace")
            assert json.loads(body_perf)["codigo"] == "validacion"
        finally:
            srv.apagar()
