"""Registro JSON estructurado con filtro obligatorio de redacción (`03` §10, `09` §9, S-11/S-12)."""

from __future__ import annotations

import json
import logging
import os
import re
import threading
from collections import deque
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any, Final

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


def _construir_entrada(record: logging.LogRecord, formatter: logging.Formatter | None = None) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "momento": ahora_utc().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "nivel": record.levelname,
        "modulo": record.name,
        "mensaje": redactar_texto(record.getMessage()),
    }
    for campo in ("trabajo_id", "paso", "duracion_ms"):
        valor = getattr(record, campo, None)
        if valor is not None:
            payload[campo] = redactar_texto(valor) if isinstance(valor, str) else valor
    if record.exc_info and not record.exc_text and formatter is not None:
        record.exc_text = formatter.formatException(record.exc_info)
    if record.exc_text:
        payload["detalle"] = redactar_texto(record.exc_text)
    return payload


class ManejadorMemoria(logging.Handler):
    """Mantiene en memoria los últimos registros ya redactados para consulta en la app."""

    def __init__(self, capacidad: int = 500) -> None:
        super().__init__()
        self._cerrojo = threading.Lock()
        self._entradas: deque[dict[str, Any]] = deque(maxlen=capacidad)
        self._formateador = logging.Formatter()
        self.addFilter(FiltroRedaccion())

    def emit(self, record: logging.LogRecord) -> None:
        try:
            entrada = _construir_entrada(record, self._formateador)
            with self._cerrojo:
                self._entradas.append(entrada)
        except Exception:
            self.handleError(record)

    def recientes(self) -> list[dict[str, Any]]:
        with self._cerrojo:
            return list(self._entradas)

    def limpiar(self) -> None:
        with self._cerrojo:
            self._entradas.clear()


_MANEJADOR_MEMORIA = ManejadorMemoria(capacidad=500)


class FormateadorJSON(logging.Formatter):
    """Formatea un LogRecord como una línea JSON en UTC."""

    def format(self, record: logging.LogRecord) -> str:
        payload = _construir_entrada(record, self)
        return json.dumps(payload, ensure_ascii=False)


def silenciar_bibliotecas() -> None:
    """Deja en WARNING los registradores de clientes HTTP y SDKs de IA (S-11)."""
    for nombre in REGISTRADORES_BIBLIOTECAS_WARNING:
        logging.getLogger(nombre).setLevel(logging.WARNING)


def asegurar_manejador_memoria(nombre_logger: str = "inversor", nivel: int = logging.INFO) -> ManejadorMemoria:
    """Conecta el buffer en memoria redactado al logger principal (idempotente)."""
    silenciar_bibliotecas()
    logger = logging.getLogger(nombre_logger)
    if logger.level == logging.NOTSET or logger.level > nivel:
        logger.setLevel(nivel)
    if not any(isinstance(h, ManejadorMemoria) for h in logger.handlers):
        logger.addHandler(_MANEJADOR_MEMORIA)
    return _MANEJADOR_MEMORIA


def _adjuntar_archivo_rotativo(logger: logging.Logger, archivo: Path) -> None:
    """Agrega un RotatingFileHandler JSON con FiltroRedaccion si no está conectado aún."""
    archivo.parent.mkdir(parents=True, exist_ok=True)
    resuelto = archivo.resolve()
    ya_existe = any(
        isinstance(h, RotatingFileHandler) and Path(h.baseFilename).resolve() == resuelto for h in logger.handlers
    )
    if ya_existe:
        return
    manejador = RotatingFileHandler(archivo, maxBytes=2 * 1024 * 1024, backupCount=5, encoding="utf-8")
    manejador.addFilter(FiltroRedaccion())
    manejador.setFormatter(FormateadorJSON())
    logger.addHandler(manejador)


def configurar_registro(
    carpeta_datos: Path,
    nombre_logger: str = "inversor",
    nivel: int = logging.INFO,
    *,
    carpeta_espejo: Path | None = None,
) -> Path:
    """Configura `registro/inversor.log` (5 x 2 MB) y un espejo opcional en `carpeta_espejo/inversor.log`."""
    asegurar_manejador_memoria(nombre_logger=nombre_logger, nivel=nivel)
    logger = logging.getLogger(nombre_logger)
    logger.setLevel(nivel)

    archivo = Path(carpeta_datos) / "registro" / "inversor.log"
    _adjuntar_archivo_rotativo(logger, archivo)

    if carpeta_espejo is not None:
        espejo = Path(carpeta_espejo) / "inversor.log"
        try:
            if espejo.resolve() != archivo.resolve():
                _adjuntar_archivo_rotativo(logger, espejo)
        except OSError:
            # Si la carpeta de instalación es de solo lectura, conservamos el registro principal.
            pass

    return archivo


def _normalizar_entrada_registro(raw: dict[str, Any]) -> dict[str, Any]:
    entrada: dict[str, Any] = {
        "momento": str(raw.get("momento") or ""),
        "nivel": str(raw.get("nivel") or "INFO").upper(),
        "modulo": str(raw.get("modulo") or "inversor"),
        "mensaje": redactar_texto(str(raw.get("mensaje") or "")),
    }
    if raw.get("trabajo_id") is not None:
        entrada["trabajo_id"] = str(raw["trabajo_id"])
    if raw.get("paso") is not None:
        entrada["paso"] = redactar_texto(str(raw["paso"]))
    if raw.get("duracion_ms") is not None:
        try:
            entrada["duracion_ms"] = int(raw["duracion_ms"])
        except (ValueError, TypeError):
            pass
    if raw.get("detalle"):
        entrada["detalle"] = redactar_texto(str(raw["detalle"]))
    return entrada


def leer_registros_recientes(
    carpeta_datos: Path | None,
    *,
    limite: int = 200,
    nivel: str | None = None,
    buscar: str | None = None,
) -> tuple[list[dict[str, Any]], str | None]:
    """Combina `registro/inversor.log` y la memoria, redacta secretos y devuelve lo más reciente primero."""
    tope = max(1, min(int(limite), 500))
    entradas: list[dict[str, Any]] = []
    archivo_ruta: str | None = None
    if carpeta_datos is not None:
        archivo = Path(carpeta_datos) / "registro" / "inversor.log"
        if archivo.exists():
            archivo_ruta = redactar_texto(str(archivo))
            try:
                lineas = archivo.read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                lineas = []
            for linea in lineas[-max(tope * 2, 500) :]:
                txt = linea.strip()
                if not txt:
                    continue
                try:
                    parsed = json.loads(txt)
                    if isinstance(parsed, dict):
                        entradas.append(_normalizar_entrada_registro(parsed))
                        continue
                except ValueError:
                    pass
                entradas.append(
                    _normalizar_entrada_registro({"momento": "", "nivel": "INFO", "modulo": "inversor", "mensaje": txt})
                )

    combinadas: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    for ent in entradas:
        clave = (
            str(ent.get("momento") or ""),
            str(ent.get("nivel") or ""),
            str(ent.get("modulo") or ""),
            str(ent.get("mensaje") or ""),
        )
        combinadas[clave] = ent

    for mem in _MANEJADOR_MEMORIA.recientes():
        norm = _normalizar_entrada_registro(mem)
        clave = (
            str(norm.get("momento") or ""),
            str(norm.get("nivel") or ""),
            str(norm.get("modulo") or ""),
            str(norm.get("mensaje") or ""),
        )
        combinadas.pop(clave, None)
        combinadas[clave] = norm

    entradas = sorted(combinadas.values(), key=lambda e: str(e.get("momento") or ""))

    nivel_norm = (nivel or "").strip().upper()
    if nivel_norm in ("ALL", "TODOS", ""):
        nivel_norm = ""
    filtro = (buscar or "").strip().lower()

    filtradas: list[dict[str, Any]] = []
    for item in reversed(entradas):
        if nivel_norm and item["nivel"] != nivel_norm:
            continue
        if filtro:
            hay = " ".join(
                str(item.get(c) or "") for c in ("mensaje", "modulo", "detalle", "paso", "trabajo_id")
            ).lower()
            if filtro not in hay:
                continue
        filtradas.append(item)
        if len(filtradas) >= tope:
            break
    return filtradas, archivo_ruta
