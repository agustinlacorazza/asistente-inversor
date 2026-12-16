"""Utilidades compartidas de los adaptadores de proveedores LLM (`15` §2, `09` §11-§12)."""

from __future__ import annotations

import copy
import ipaddress
import json
import re
import socket
import time
import urllib.parse
import urllib.request
from typing import Any

from inversor.adaptadores.ia.pasarela.errores import clasificar_http, parsear_retry_after
from inversor.aplicacion.modelos_ia import ErrorLLM, LimitesInformados, PedidoLLM, TipoError

_PATRONES_CLAVE = re.compile(
    r"(?i)(?:sk-ant-[\w\-.*]+|sk-or-[\w\-.*]+|sk-[\w\-.*]{8,}|AIza[\w\-.*]{8,}|Bearer\s+[^\s,;\"']+)"
)
_LOCAL_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})


def sin_seguimiento(url: str) -> str:
    """Elimina parámetros de seguimiento (`utm_*`, `fbclid`, `gclid`, etc.) de una URL pública."""
    u = str(url or "").strip()
    if not u:
        return ""
    partes = urllib.parse.urlsplit(u)
    if partes.scheme not in ("http", "https") or not partes.netloc:
        return ""
    query = urllib.parse.parse_qsl(partes.query, keep_blank_values=False)
    filtrada = [
        (k, v)
        for k, v in query
        if not k.lower().startswith("utm_")
        and k.lower() not in {"fbclid", "gclid", "mc_cid", "mc_eid", "ref", "key", "api_key"}
    ]
    nueva_query = urllib.parse.urlencode(filtrada)
    return urllib.parse.urlunsplit((partes.scheme, partes.netloc, partes.path, nueva_query, ""))


def sanear_mensaje_error(texto: str, *secretos: str | None) -> str:
    """Elimina cualquier clave literal o patrón tipo token del mensaje de error (`S-11`, `S-12`)."""
    salida = str(texto or "")
    for sec in secretos:
        if sec and len(sec) >= 4:
            salida = salida.replace(sec, "[clave oculta]")
    salida = _PATRONES_CLAVE.sub("[clave oculta]", salida)
    return salida[:500]


def validar_url_local(url_base: str) -> str:
    """Valida que `url_base` apunte exclusivamente a loopback (`S-10`, `S-17`)."""
    bruta = str(url_base or "").strip()
    if not bruta:
        raise ValueError("La URL del servidor local no puede estar vacía.")
    partes = urllib.parse.urlsplit(bruta)
    if partes.scheme not in ("http", "https"):
        raise ValueError("El servidor local solo admite http o https.")
    if partes.username or partes.password:
        raise ValueError("La URL local no puede incluir usuario o contraseña.")
    host = (partes.hostname or "").strip().lower()
    if host not in _LOCAL_HOSTS:
        raise ValueError(f"Host local no permitido: '{host}'. Solo se admite 127.0.0.1, ::1 o localhost.")
    puerto = partes.port or (443 if partes.scheme == "https" else 80)
    try:
        direcciones = socket.getaddrinfo(host, puerto, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise ValueError(f"No se pudo resolver el host local '{host}': {exc}") from exc
    if not direcciones:
        raise ValueError(f"Host local '{host}' sin direcciones loopback.")
    for _, _, _, _, sockaddr in direcciones:
        ip_str = str(sockaddr[0]).split("%", 1)[0]
        ip_obj = ipaddress.ip_address(ip_str)
        if not ip_obj.is_loopback:
            raise ValueError(f"Resolución DNS insegura para '{host}': apunta a {ip_str} fuera de loopback.")
    return bruta.rstrip("/")


def validar_url_https_remota(url_base: str) -> str:
    """Valida que una URL de API remota use `https://` y no embeba credenciales."""
    bruta = str(url_base or "").strip()
    partes = urllib.parse.urlsplit(bruta)
    if partes.scheme != "https" or not partes.netloc:
        raise ValueError("La URL base remota debe comenzar con https://.")
    if partes.username or partes.password:
        raise ValueError("La URL remota no puede incluir credenciales embebidas.")
    return bruta.rstrip("/")


def adaptar_mensajes(pedido: PedidoLLM) -> tuple[str | None, list[dict[str, str]]]:
    """Separa instrucciones `sistema` (prefijo común primero) del diálogo `usuario`/`asistente`."""
    sistemas: list[str] = []
    dialogo: list[dict[str, str]] = []
    for m in pedido.mensajes:
        if m.rol == "sistema":
            if m.texto.strip():
                sistemas.append(m.texto)
        elif m.rol == "asistente":
            dialogo.append({"role": "assistant", "content": m.texto})
        else:
            dialogo.append({"role": "user", "content": m.texto})
    if not dialogo:
        dialogo.append({"role": "user", "content": "Completá la tarea solicitada."})
    sistema_unido = "\n\n".join(sistemas) if sistemas else None
    return sistema_unido, dialogo


_RE_BLOQUE_THINK = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)


def extraer_json_texto(texto: str) -> dict[str, Any]:
    """Extrae un objeto JSON desde texto plano, bloques ```json``` o respuestas con `<think>`."""
    bruto = str(texto or "").strip()
    limpio = _RE_BLOQUE_THINK.sub("", bruto).strip()
    if "<think>" in limpio.lower():
        idx_think = limpio.lower().find("<think>")
        if idx_think >= 0:
            # Si quedó un bloque <think> sin cerrar antes del JSON, recortar desde el primer '{' posterior válido
            post = limpio[idx_think:]
            llave = post.find("{")
            if llave != -1:
                limpio = f"{limpio[:idx_think]}\n{post[llave:]}".strip()

    if limpio.startswith("```"):
        lineas = limpio.splitlines()
        if len(lineas) >= 3:
            cuerpo = "\n".join(lineas[1:-1] if lineas[-1].strip().startswith("```") else lineas[1:])
            limpio = cuerpo.strip()
    try:
        obj = json.loads(limpio)
        if isinstance(obj, dict):
            return obj
    except json.JSONDecodeError:
        pass

    dec = json.JSONDecoder()
    mejor: dict[str, Any] | None = None
    mejor_largo = -1
    pos = 0
    n = len(limpio)
    while pos < n:
        idx = limpio.find("{", pos)
        if idx == -1:
            break
        try:
            candidato, fin = dec.raw_decode(limpio, idx)
            if isinstance(candidato, dict) and (fin - idx) > mejor_largo:
                mejor = candidato
                mejor_largo = fin - idx
            pos = max(idx + 1, fin)
        except json.JSONDecodeError:
            pos = idx + 1
    if mejor is not None:
        return mejor
    raise ValueError("El modelo no devolvió un objeto JSON válido.")


def asegurar_schema_estricto(esquema: dict[str, Any]) -> dict[str, Any]:
    """Normaliza una copia del JSON Schema agregando `additionalProperties: false` para strict mode."""
    copia = copy.deepcopy(esquema)

    def _visitar(nodo: Any) -> None:
        if isinstance(nodo, dict):
            if nodo.get("type") == "object" or "properties" in nodo:
                nodo.setdefault("additionalProperties", False)
                props = nodo.get("properties")
                if isinstance(props, dict) and "required" not in nodo:
                    nodo["required"] = list(props.keys())
            for v in nodo.values():
                _visitar(v)
        elif isinstance(nodo, list):
            for el in nodo:
                _visitar(el)

    _visitar(copia)
    return copia


def construir_error_salida(mensaje: str, *, tipo: TipoError = TipoError.SALIDA_INVALIDA) -> ErrorLLM:
    return ErrorLLM(tipo=tipo, http_estado=None, mensaje_publico=mensaje)


class ExcepcionLLM(Exception):
    """Envoltorio de `Exception` para poder lanzar un `ErrorLLM` tipado sin TypeError."""

    def __init__(self, error: ErrorLLM) -> None:
        super().__init__(error.mensaje_publico)
        self.error = error


def clasificar_excepcion_http_generica(
    error: Exception,
    *,
    secretos: tuple[str | None, ...] = (),
    es_openrouter: bool = False,
) -> ErrorLLM:
    """Clasifica excepciones de SDKs `openai` / `anthropic` / `httpx` sin filtrar claves."""
    if isinstance(error, ExcepcionLLM):
        return error.error
    if isinstance(error, ErrorLLM):
        return error
    status = getattr(error, "status_code", None) or getattr(error, "code", None)
    resp = getattr(error, "response", None)
    cabeceras: dict[str, str] = {}
    if resp is not None and getattr(resp, "headers", None):
        cabeceras = {str(k): str(v) for k, v in dict(resp.headers).items()}
    retry_after = parsear_retry_after(cabeceras) if cabeceras else None
    detalle = sanear_mensaje_error(str(error), *secretos)
    if isinstance(status, int):
        return clasificar_http(
            status,
            detalle,
            retry_after_s=retry_after,
            es_openrouter=es_openrouter,
        )
    nombre_cls = type(error).__name__.lower()
    if "timeout" in nombre_cls or "connection" in nombre_cls or isinstance(error, TimeoutError):
        return ErrorLLM(
            tipo=TipoError.TRANSITORIO,
            http_estado=None,
            mensaje_publico="Error de conexión o tiempo de espera agotado.",
        )
    return ErrorLLM(tipo=TipoError.TRANSITORIO, http_estado=None, mensaje_publico=detalle or "Error de proveedor.")


def parsear_limites_cabeceras(cabeceras: dict[str, str]) -> LimitesInformados | None:
    """Extrae límites remanentes desde cabeceras `x-ratelimit-*` o `anthropic-ratelimit-*`."""
    norm = {str(k).lower(): str(v) for k, v in cabeceras.items()}

    def _entero(*claves: str) -> int | None:
        for c in claves:
            if c in norm:
                try:
                    return int(float(norm[c]))
                except ValueError:
                    pass
        return None

    ped = _entero("x-ratelimit-remaining-requests", "anthropic-ratelimit-requests-remaining")
    tok = _entero("x-ratelimit-remaining-tokens", "anthropic-ratelimit-tokens-remaining")
    ra = parsear_retry_after(norm)
    if ped is None and tok is None and ra is None:
        return None
    return LimitesInformados(pedidos_restantes=ped, tokens_restantes=tok, reintentar_en_s=ra)


def latencia_desde_ms(t0: float) -> int:
    return max(1, int((time.monotonic() - t0) * 1000))
