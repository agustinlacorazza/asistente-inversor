"""Pruebas de redacción y formato JSON del registro (`09` §9 y `16` S-11, S-12, T8)."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from inversor.nucleo.registro import (
    REGISTRADORES_BIBLIOTECAS_WARNING,
    FiltroRedaccion,
    FormateadorJSON,
    configurar_registro,
    redactar_texto,
    registrar_secreto,
)


def test_redacta_todos_los_patrones_de_secretos_y_usuario():
    registrar_secreto("mi_clave_secreta_personal_12345")
    muestra = (
        "anthropic=sk-ant-api03-abcdefghijklmnop123456 "
        "openai=sk-proj-abcdefghijklmnop123456 "
        "openai2=sk-abcdefghij1234567890 "
        "openrouter=sk-or-v1-0123456789abcdef0123456789 "
        "gemini=AIzaSyAaBbCcDdEeFfGgHhIiJjKkLlMmNnOoPpQ "
        "oauth=ya29.a0AfB_byC123-xyz "
        "auth=Bearer miTokenJWT123 "
        "hdr1=x-api-key: secreto123 "
        "hdr2=x-goog-api-key: secreto456 "
        "url=https://generativelanguage.googleapis.com/v1beta/models?key=AIzaFakeQueryKey123 "
        'json={"api_key": "secreto_en_json", "token": "tok_en_json"} '
        "cookie=inversor_sesion_8765=abcDEF123456; otro=1 "
        "frag=http://127.0.0.1:8765/#k=secretoArranque999 "
        "dinamico=mi_clave_secreta_personal_12345 "
        r"ruta=C:\Users\PersonaReal\AppData\Roaming\Inversor\datos"
    )
    limpio = redactar_texto(muestra)

    for fugado in (
        "sk-ant-api03-abcdefghijklmnop123456",
        "sk-proj-abcdefghijklmnop123456",
        "sk-abcdefghij1234567890",
        "sk-or-v1-0123456789abcdef0123456789",
        "AIzaSyAaBbCcDdEeFfGgHhIiJjKkLlMmNnOoPpQ",
        "ya29.a0AfB_byC123-xyz",
        "miTokenJWT123",
        "secreto123",
        "secreto456",
        "AIzaFakeQueryKey123",
        "secreto_en_json",
        "tok_en_json",
        "abcDEF123456",
        "secretoArranque999",
        "mi_clave_secreta_personal_12345",
        "PersonaReal",
    ):
        assert fugado not in limpio, f"Se fugó '{fugado}' en: {limpio}"
    assert "[oculto]" in limpio
    assert "%USERPROFILE%" in limpio


def test_formateador_json_y_registradores_en_warning(tmp_path: Path):
    archivo = configurar_registro(tmp_path, nombre_logger="inversor.prueba_registro")
    try:
        logger = logging.getLogger("inversor.prueba_registro")
        logger.info(
            "Probando proveedor con sk-ant-api03-secreto1234567890",
            extra={"trabajo_id": "abc123", "paso": "descarga", "duracion_ms": 42},
        )
        for handler in logger.handlers:
            handler.flush()
    finally:
        for handler in list(logging.getLogger("inversor.prueba_registro").handlers):
            handler.close()
            logging.getLogger("inversor.prueba_registro").removeHandler(handler)

    assert archivo == tmp_path / "registro" / "inversor.log"
    lineas = [json.loads(linea) for linea in archivo.read_text(encoding="utf-8").splitlines() if linea.strip()]
    assert len(lineas) == 1
    ev = lineas[0]
    assert set(("momento", "nivel", "modulo", "mensaje")) <= set(ev)
    assert ev["trabajo_id"] == "abc123"
    assert ev["paso"] == "descarga"
    assert ev["duracion_ms"] == 42
    assert "sk-ant-api03-secreto1234567890" not in ev["mensaje"]
    assert "[oculto]" in ev["mensaje"]

    for nombre_bib in REGISTRADORES_BIBLIOTECAS_WARNING:
        assert logging.getLogger(nombre_bib).level >= logging.WARNING

    filtro = FiltroRedaccion()
    rec = logging.LogRecord("x", logging.INFO, __file__, 1, "Bearer %s", ("secretotoken",), None)
    assert filtro.filter(rec)
    linea_json = FormateadorJSON().format(rec)
    assert "secretotoken" not in linea_json
    assert "[oculto]" in json.loads(linea_json)["mensaje"]


def test_configurar_registro_espeja_en_carpeta_instalacion_y_tolera_solo_lectura(tmp_path: Path):
    datos_dir = tmp_path / "datos"
    espejo_dir = tmp_path / "app" / "logs"
    bloqueado = tmp_path / "archivo_no_directorio"
    bloqueado.write_text("x", encoding="utf-8")

    nombre_logger = "inversor.prueba_espejo"
    archivo = configurar_registro(datos_dir, nombre_logger=nombre_logger, carpeta_espejo=espejo_dir)
    # Si la carpeta espejo no se puede crear, no debe abortar ni romper el logger principal.
    configurar_registro(datos_dir, nombre_logger=nombre_logger, carpeta_espejo=bloqueado)
    try:
        logger = logging.getLogger(nombre_logger)
        logger.info("Probando espejo con AIzaSyAaBbCcDdEeFfGgHhIiJjKkLlMmNnOoPpQ")
        for handler in logger.handlers:
            handler.flush()
    finally:
        for handler in list(logging.getLogger(nombre_logger).handlers):
            handler.close()
            logging.getLogger(nombre_logger).removeHandler(handler)

    espejo_archivo = espejo_dir / "inversor.log"
    assert archivo.exists()
    assert espejo_archivo.exists()
    ev_principal = json.loads(archivo.read_text(encoding="utf-8").splitlines()[0])
    ev_espejo = json.loads(espejo_archivo.read_text(encoding="utf-8").splitlines()[0])
    assert ev_principal["mensaje"] == ev_espejo["mensaje"]
    assert "AIza" not in ev_espejo["mensaje"]
    assert "[oculto]" in ev_espejo["mensaje"]
