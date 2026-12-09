"""Controles de seguridad ASGI de la API local (`09` §4-§5, `16` D-36, D-37, S-01..S-03, S-15, S-16)."""

from __future__ import annotations

import secrets
import threading
import time
from http.cookies import SimpleCookie
from typing import Any, Awaitable, Callable
from urllib.parse import urlparse

from inversor.api.errores import ErrorAPI, respuesta_problema
from inversor.nucleo.registro import registrar_secreto

LIMITE_CUERPO_BYTES = 102_400  # 100 KB (`16` §2.2, `09` T17)
LIMITE_IMPORTACION_BYTES = 1_048_576  # 1 MB para /api/v1/cartera/importacion

POLITICA_CSP = (
    "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; font-src 'self'; connect-src 'self'; manifest-src 'self'; "
    "base-uri 'none'; form-action 'self'; frame-ancestors 'none'; object-src 'none'; "
    "require-trusted-types-for 'script'; trusted-types default"
)
PERMISSIONS_POLICY = "camera=(), microphone=(), geolocation=(), payment=(), usb=(), serial=(), bluetooth=()"

CABECERAS_SEGURIDAD_BASE: tuple[tuple[bytes, bytes], ...] = (
    (b"x-content-type-options", b"nosniff"),
    (b"referrer-policy", b"no-referrer"),
    (b"cross-origin-opener-policy", b"same-origin"),
    (b"cross-origin-resource-policy", b"same-origin"),
    (b"permissions-policy", PERMISSIONS_POLICY.encode("ascii")),
)

_RUTAS_SIN_COOKIE = frozenset(("/api/v1/salud",))
_RUTAS_CONTROL = frozenset(("/api/v1/app/mostrar", "/api/v1/app/cierre"))


def _parsear_cookies(cabecera_cookie: str) -> dict[str, str]:
    if not cabecera_cookie:
        return {}
    galleta = SimpleCookie()
    try:
        galleta.load(cabecera_cookie)
    except Exception:
        return {}
    return {k: m.value for k, m in galleta.items()}


class GestorSesion:
    """Administra el secreto de arranque de un solo uso (60 s), la cookie por puerto y el token de control."""

    def __init__(self, puerto: int, duracion_secreto_s: float = 60.0) -> None:
        self.puerto = int(puerto)
        self.duracion_secreto_s = duracion_secreto_s
        self.token_sesion = secrets.token_urlsafe(32)
        self.token_control = secrets.token_urlsafe(32)
        registrar_secreto(self.token_sesion)
        registrar_secreto(self.token_control)
        self._cerrojo = threading.Lock()
        self._secretos_arranque: dict[str, float] = {}
        self.secreto_inicial = self.nuevo_secreto_arranque()

    @property
    def nombre_cookie(self) -> str:
        return f"inversor_sesion_{self.puerto}"

    def nuevo_secreto_arranque(self) -> str:
        secreto = secrets.token_urlsafe(32)
        registrar_secreto(secreto)
        vence = time.monotonic() + self.duracion_secreto_s
        with self._cerrojo:
            ahora = time.monotonic()
            self._secretos_arranque = {k: exp for k, exp in self._secretos_arranque.items() if exp > ahora}
            self._secretos_arranque[secreto] = vence
        return secreto

    def canjear_secreto(self, k: str) -> str:
        """Valida en tiempo constante, consume el secreto de un solo uso y devuelve el valor de la cookie."""
        candidato = k.strip()
        if not candidato:
            raise ErrorAPI("origen_invalido", 403, "Secreto inválido", "El secreto de arranque es inválido o venció.")
        ahora = time.monotonic()
        with self._cerrojo:
            self._secretos_arranque = {s: exp for s, exp in self._secretos_arranque.items() if exp > ahora}
            encontrado: str | None = None
            for almacenado in list(self._secretos_arranque):
                if secrets.compare_digest(candidato.encode("utf-8", "replace"), almacenado.encode("ascii")):
                    encontrado = almacenado
            if encontrado is None:
                raise ErrorAPI(
                    "origen_invalido", 403, "Secreto inválido", "El secreto de arranque es inválido o venció."
                )
            del self._secretos_arranque[encontrado]
        return self.token_sesion

    def cookie_valida(self, cabecera_cookie: str) -> bool:
        cookies = _parsear_cookies(cabecera_cookie)
        valor = cookies.get(self.nombre_cookie, "")
        if not valor:
            return False
        return secrets.compare_digest(valor.encode("utf-8", "replace"), self.token_sesion.encode("ascii"))

    def control_valido(self, token: str) -> bool:
        if not token:
            return False
        return secrets.compare_digest(token.encode("utf-8", "replace"), self.token_control.encode("ascii"))


class MiddlewareSeguridad:
    """Middleware ASGI estricto para Host, tamaño de cuerpo, CSRF, cookie por puerto y CSP."""

    def __init__(self, app: Any, estado: Any) -> None:
        self.app = app
        self.estado = estado

    async def __call__(
        self,
        scope: dict[str, Any],
        receive: Callable[[], Awaitable[dict[str, Any]]],
        send: Callable[[dict[str, Any]], Awaitable[None]],
    ) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        puerto = int(self.estado.puerto)
        host_esperado = f"127.0.0.1:{puerto}"
        ruta = str(scope.get("path") or "/")
        metodo = str(scope.get("method") or "GET").upper()
        cabeceras = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope.get("headers") or ()}

        async def enviar_con_seguridad(mensaje: dict[str, Any]) -> None:
            if mensaje["type"] == "http.response.start":
                raw = [
                    (k, v)
                    for k, v in (mensaje.get("headers") or ())
                    if not k.lower().startswith(b"access-control-allow-")
                ]
                existentes = {k.lower() for k, _ in raw}
                if b"content-security-policy" not in existentes:
                    raw.append((b"content-security-policy", POLITICA_CSP.encode("ascii")))
                for k, v in CABECERAS_SEGURIDAD_BASE:
                    if k not in existentes:
                        raw.append((k, v))
                if ruta.startswith("/api") and b"cache-control" not in existentes:
                    raw.append((b"cache-control", b"no-store"))
                mensaje["headers"] = raw
            await send(mensaje)

        async def responder_error(err: ErrorAPI) -> None:
            resp = respuesta_problema(err)
            await resp(scope, receive, enviar_con_seguridad)

        # 1. Host estricto (T2)
        if cabeceras.get("host", "") != host_esperado:
            await responder_error(ErrorAPI("host_invalido", 403, "Host no permitido", "Solo se acepta acceso local."))
            return

        # 2. Límite de tamaño de cuerpo (T17)
        if metodo in ("POST", "PUT", "PATCH"):
            tope = (
                LIMITE_IMPORTACION_BYTES
                if ruta == "/api/v1/cartera/importacion" or ruta.startswith("/api/v1/cartera/importar/")
                else LIMITE_CUERPO_BYTES
            )
            cl_raw = cabeceras.get("content-length")
            if cl_raw is not None:
                try:
                    cl_val = int(cl_raw)
                except ValueError:
                    await responder_error(ErrorAPI("validacion", 400, "Cabecera inválida", "Content-Length inválido."))
                    return
                if cl_val < 0 or cl_val > tope:
                    await responder_error(
                        ErrorAPI(
                            "cuerpo_demasiado_grande",
                            413,
                            "Pedido demasiado grande",
                            f"El cuerpo supera el máximo permitido de {tope} bytes.",
                        )
                    )
                    return

            cuerpo = bytearray()
            mas = True
            while mas:
                msg = await receive()
                if msg["type"] != "http.request":
                    break
                cuerpo.extend(msg.get("body", b""))
                if len(cuerpo) > tope:
                    await responder_error(
                        ErrorAPI(
                            "cuerpo_demasiado_grande",
                            413,
                            "Pedido demasiado grande",
                            f"El cuerpo supera el máximo permitido de {tope} bytes.",
                        )
                    )
                    return
                mas = bool(msg.get("more_body", False))
            datos_cuerpo = bytes(cuerpo)
            entregado = False

            async def recibir_bufferizado() -> dict[str, Any]:
                nonlocal entregado
                if not entregado:
                    entregado = True
                    return {"type": "http.request", "body": datos_cuerpo, "more_body": False}
                return {"type": "http.disconnect"}

            receive = recibir_bufferizado

        # 3. Controles CSRF (T1)
        origen = cabeceras.get("origin")
        if origen is not None and urlparse(origen).netloc != host_esperado:
            await responder_error(
                ErrorAPI("origen_invalido", 403, "Origen no permitido", "No se aceptan pedidos desde otro sitio.")
            )
            return

        sec_fetch = cabeceras.get("sec-fetch-site")
        if sec_fetch is not None and sec_fetch not in ("same-origin", "none"):
            await responder_error(
                ErrorAPI("origen_invalido", 403, "Sitio no permitido", "No se aceptan pedidos entre sitios.")
            )
            return

        if ruta.startswith("/api") and metodo != "GET":
            if cabeceras.get("x-inversor", "").strip() != "1":
                await responder_error(
                    ErrorAPI("origen_invalido", 403, "Falta cabecera de control", "Falta la cabecera X-Inversor: 1.")
                )
                return
            if metodo in ("POST", "PUT", "PATCH") and datos_cuerpo:
                ct = cabeceras.get("content-type", "").split(";", 1)[0].strip().lower()
                if ct != "application/json":
                    await responder_error(
                        ErrorAPI(
                            "origen_invalido",
                            403,
                            "Tipo de contenido no permitido",
                            "Los pedidos con cuerpo deben usar application/json.",
                        )
                    )
                    return

        # 4. Control entre instancias y sesión por cookie (T3, T4, S-01..S-03, S-16)
        if ruta in _RUTAS_CONTROL:
            if not self.estado.sesion.control_valido(cabeceras.get("x-inversor-control", "")):
                await responder_error(
                    ErrorAPI(
                        "token_control_invalido",
                        403,
                        "Token de control inválido",
                        "Solo el lanzador local autorizado puede controlar la instancia.",
                    )
                )
                return
        elif ruta.startswith("/api"):
            es_libre = (metodo == "GET" and ruta in _RUTAS_SIN_COOKIE) or (
                metodo == "POST" and ruta == "/api/v1/sesion"
            )
            if not es_libre and not self.estado.sesion.cookie_valida(cabeceras.get("cookie", "")):
                await responder_error(
                    ErrorAPI(
                        "sesion_requerida",
                        401,
                        "Sesión requerida",
                        "Abrí la aplicación desde su ventana para iniciar una sesión válida.",
                    )
                )
                return

        await self.app(scope, receive, enviar_con_seguridad)
