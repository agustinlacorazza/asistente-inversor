"""Registro JSON estructurado con filtro obligatorio de redacción (`03` §10, `09` §9, S-11/S-12)."""

from __future__ import annotations

import json
import logging
import os
import re
import threading
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Final

from inversor.nucleo.fechas import ahora_utc

OCULTO: Final[str] = "[oculto]"

PATRONES_SECRETOS: Final[tuple[re.Pattern[str], ...]] = (
    re.compile(r"sk-ant-[A-Za-z0-9_\-]{10,}"),
    re.compile(r"sk-or-v1-[A-Za-z0-9]{10,}"),
    re.compile(r"sk-proj-[A-Za-z0-9_\-]{10,}"),
    re.compile(r"\bsk-[A-Za-z0-9_\-]{12,}"),
    re.compile(r"AIza[0-9A-Za-z_\-]{20,}"),
    re.compile(r"ya29\.[\w\-]+"),
    re.compile(r"(Bearer\s+)\S+", re.IGNORECASE),
    re.compile(r"(x-api-key:\s*)\S+", re.IGNORECASE),
    re.compile(r"(x-goog-api-key:\s*)\S+", re.IGNORECASE),
    re.compile(r"([?&]key=)[^&\s]+", re.IGNORECASE),
    re.compile(r'("(?:api_key|apiKey|token|clave|pin|contrasena|secreto)"\s*:\s*")[^"]+(")', re.IGNORECASE),
    re.compile(r"(inversor_sesion(?:_\d+)?=)[^\s;]+", re.IGNORECASE),
    re.compile(r"(#k=)[^\s&]+", re.IGNORECASE),
)

_PATRON_USUARIO_WIN: Final[re.Pattern[str]] = re.compile(r"([A-Za-z]:\\Users\\)[^\\/\s\"']+", re.IGNORECASE)
_PATRON_USUARIO_POSIX: Final[re.Pattern[str]] = re.compile(r"(/home/)[^/\s\"']+")

REGISTRADORES_BIBLIOTECAS_WARNING: Final[tuple[str, ...]] = (
    "httpx",
    "httpx._client",
    "httpx2",
    "httpcore",
    "anthropic",
    "openai",
    "google_genai",
    "google.genai",
    "urllib3",
    "uvicorn.access",
)

_CERROJO_SECRETOS = threading.Lock()
_SECRETOS_DINAMICOS: set[str] = set()


def registrar_secreto(valor: str | None) -> None:
    """Agrega un secreto conocido al conjunto de redacción en memoria."""
    if not valor:
        return
    limpio = valor.strip()
    if len(limpio) < 6:
        return
    with _CERROJO_SECRETOS:
        _SECRETOS_DINAMICOS.add(limpio)


def limpiar_secretos_dinamicos() -> None:
    """Limpia los secretos registrados (solo para pruebas)."""
    with _CERROJO_SECRETOS:
        _SECRETOS_DINAMICOS.clear()


def redactar_texto(texto: str) -> str:
    """Reemplaza claves, tokens, cookies y rutas con nombre de usuario de Windows."""
    if not texto:
        return texto
    salida = texto
    with _CERROJO_SECRETOS:
        dinamicos = sorted(_SECRETOS_DINAMICOS, key=len, reverse=True)
    for sec in dinamicos:
        if sec in salida:
            salida = salida.replace(sec, OCULTO)
    for patron in PATRONES_SECRETOS:
        if patron.groups == 2:
            salida = patron.sub(rf"\g<1>{OCULTO}\g<2>", salida)
        elif patron.groups == 1:
            salida = patron.sub(rf"\g<1>{OCULTO}", salida)
        else:
            salida = patron.sub(OCULTO, salida)
    salida = _PATRON_USUARIO_WIN.sub("%USERPROFILE%", salida)
    salida = _PATRON_USUARIO_POSIX.sub("%USERPROFILE%", salida)
    perfil_usuario = os.environ.get("USERPROFILE")
    if perfil_usuario and perfil_usuario in salida:
        salida = salida.replace(perfil_usuario, "%USERPROFILE%")
    return salida


class FiltroRedaccion(logging.Filter):
    """Filtro de logging que redacta secretos antes de emitir o serializar."""

    def filter(self, record: logging.LogRecord) -> bool:
        mensaje = record.getMessage()
        record.msg = redactar_texto(mensaje)
        record.args = ()
        if record.exc_text:
            record.exc_text = redactar_texto(record.exc_text)
        return True


class FormateadorJSON(logging.Formatter):
    """Formatea un LogRecord como una línea JSON en UTC."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "momento": ahora_utc().strftime("%Y-%m-%dT%H:%M:%SZ"),
            "nivel": record.levelname,
            "modulo": record.name,
            "mensaje": redactar_texto(record.getMessage()),
        }
        for campo in ("trabajo_id", "paso", "duracion_ms"):
            valor = getattr(record, campo, None)
            if valor is not None:
                payload[campo] = valor
        if record.exc_info and not record.exc_text:
            record.exc_text = self.formatException(record.exc_info)
        if record.exc_text:
            payload["detalle"] = redactar_texto(record.exc_text)
        return json.dumps(payload, ensure_ascii=False)


def silenciar_bibliotecas() -> None:
    """Deja en WARNING los registradores de clientes HTTP y SDKs de IA (S-11)."""
    for nombre in REGISTRADORES_BIBLIOTECAS_WARNING:
        logging.getLogger(nombre).setLevel(logging.WARNING)


def configurar_registro(carpeta_datos: Path, nombre_logger: str = "inversor", nivel: int = logging.INFO) -> Path:
    """Configura `registro/inversor.log` (5 archivos x 2 MB) con JSON y filtro de redacción."""
    silenciar_bibliotecas()
    carpeta_reg = Path(carpeta_datos) / "registro"
    carpeta_reg.mkdir(parents=True, exist_ok=True)
    archivo = carpeta_reg / "inversor.log"

    manejador = RotatingFileHandler(archivo, maxBytes=2 * 1024 * 1024, backupCount=5, encoding="utf-8")
    manejador.addFilter(FiltroRedaccion())
    manejador.setFormatter(FormateadorJSON())

    logger = logging.getLogger(nombre_logger)
    logger.setLevel(nivel)
    ya_existe = any(
        isinstance(h, RotatingFileHandler) and Path(h.baseFilename) == archivo.resolve() for h in logger.handlers
    )
    if not ya_existe:
        logger.addHandler(manejador)
    return archivo
