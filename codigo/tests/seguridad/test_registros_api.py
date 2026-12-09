"""Pruebas de seguridad y filtrado de `GET /api/v1/sistema/registros`."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from unittest import mock

from inversor.api import servidor
from inversor.nucleo import registro, rutas

from tests import base_de_prueba
from tests.seguridad._helpers_api import canjear_sesion, pedir_http


def test_registros_requiere_sesion_filtra_y_redacta_secretos(tmp_path: Path) -> None:
    datos = tmp_path / "datos"
    inf = tmp_path / "informes"
    base_de_prueba.crear(datos / "inversor.db").close()

    reg_dir = datos / "registro"
    reg_dir.mkdir(parents=True, exist_ok=True)
    log_disco = reg_dir / "inversor.log"
    linea_disco = {
        "momento": "2026-12-09T09:00:00Z",
        "nivel": "WARNING",
        "modulo": "inversor.adaptadores.fuentes",
        "mensaje": "Fallo con clave AIzaSyD1234567890ABCDEFGHIJKLMN en C:\\Users\\agust\\inversor.db",
    }
    log_disco.write_text(json.dumps(linea_disco, ensure_ascii=False) + "\n", encoding="utf-8")

    registro.asegurar_manejador_memoria().limpiar()
    with mock.patch.object(rutas, "DATOS", datos), mock.patch.object(rutas, "INFORMES", inf):
        srv = servidor.servir(puerto=0, abrir_navegador=False)
        puerto = srv.server_address[1]
        try:
            st_anon, _, _ = pedir_http(puerto, "GET", "/api/v1/sistema/registros")
            assert st_anon == 401

            log_api = logging.getLogger("inversor.api.errores")
            log_api.error("Error inesperado usando sk-ant-secret1234567890 en C:\\Users\\juan\\clave.bin")
            log_api.info("Corrida normal completada")

            cookie = canjear_sesion(puerto, srv.secreto_arranque)
            st, _, body = pedir_http(puerto, "GET", "/api/v1/sistema/registros", cookie=cookie)
            assert st == 200
            texto = body.decode("utf-8")
            assert "AIza" not in texto
            assert "sk-ant-" not in texto
            assert "\\Users\\agust" not in texto
            assert "\\Users\\juan" not in texto
            assert "[oculto]" in texto
            assert "%USERPROFILE%" in texto

            data = json.loads(texto)
            assert len(data["items"]) >= 3
            assert data["archivo"] and "%USERPROFILE%" in data["archivo"] or "inversor.log" in data["archivo"]

            st_err, _, body_err = pedir_http(puerto, "GET", "/api/v1/sistema/registros?nivel=ERROR", cookie=cookie)
            assert st_err == 200
            items_err = json.loads(body_err)["items"]
            assert items_err and all(it["nivel"] == "ERROR" for it in items_err)

            st_bus, _, body_bus = pedir_http(puerto, "GET", "/api/v1/sistema/registros?buscar=fuentes", cookie=cookie)
            assert st_bus == 200
            items_bus = json.loads(body_bus)["items"]
            assert len(items_bus) == 1
            assert items_bus[0]["modulo"] == "inversor.adaptadores.fuentes"
        finally:
            srv.apagar()
