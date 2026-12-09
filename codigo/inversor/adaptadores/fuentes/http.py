"""Cliente HTTP común sobre httpx2 con reintentos, tope de tamaño, concurrencia y caché en SQLite."""

from __future__ import annotations

import hashlib
import json
import random
import sqlite3
import threading
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urljoin, urlsplit

import httpx2
from pydantic import ValidationError

from inversor.nucleo.errores import ErrorFuente, ErrorNoticias, HostNoPermitido, XmlRechazado
from inversor.nucleo.fechas import ZONA, Reloj, ahora_utc

USER_AGENT = "Inversor/3 (uso personal)"
MAX_BYTES_DEFECTO = 20 * 1024 * 1024
MAX_REDIRECCIONES = 3
MAX_CONCURRENCIA_GLOBAL = 8
MAX_CONCURRENCIA_HOST = 4


@dataclass(frozen=True, slots=True)
class ResultadoHttp:
    """Resultado completo de una solicitud HTTP JSON."""

    datos: Any
    estado_http: int
    desde_copia: bool
    obtenido: datetime | None
    bytes_descargados: int
    url: str
    etag: str | None = None
    ultima_modificacion: str | None = None
    duracion_ms: int = 0


@dataclass(frozen=True, slots=True)
class ResultadoBytes:
    """Resultado de una solicitud HTTP de bytes con control estricto de hosts, tamaño y cookies."""

    datos: bytes
    estado_http: int
    desde_copia: bool
    obtenido: datetime | None
    bytes_descargados: int
    url: str
    etag: str | None = None
    ultima_modificacion: str | None = None
    content_type: str = ""
    duracion_ms: int = 0


def _clave_cache(metodo: str, url: str, cuerpo: Any) -> str:
    cuerpo_canon = "" if cuerpo is None else json.dumps(cuerpo, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(f"{metodo}|{url}|{cuerpo_canon}".encode("utf-8")).hexdigest()


def _parsear_dt(texto: str | None) -> datetime | None:
    if not texto:
        return None
    try:
        dt = datetime.fromisoformat(texto.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        return None


def _ruta_sqlite(repo: Any) -> str | None:
    if repo is None or not hasattr(repo, "conexion"):
        return None
    try:
        filas = repo.conexion.execute("PRAGMA database_list").fetchall()
        for fila in filas:
            if fila[1] == "main":
                return str(fila[2] or "")
    except Exception:
        return None
    return None


class ClienteHttp:
    """Cliente HTTP único (httpx2) con semáforos, reintentos, condicionales y caché en SQLite."""

    def __init__(
        self,
        repo: Any = None,
        *,
        transport: httpx2.BaseTransport | None = None,
        espera_base: float = 1.0,
        reloj: Reloj | None = None,
        max_bytes: int = MAX_BYTES_DEFECTO,
    ) -> None:
        self._repo = repo
        self._hilo_repo = threading.get_ident()
        self._ruta_db = _ruta_sqlite(repo)
        self._espera_base = espera_base
        self._reloj = reloj
        self._max_bytes = max_bytes
        self._lock = threading.Lock()
        self._semaforo_global = threading.BoundedSemaphore(MAX_CONCURRENCIA_GLOBAL)
        self._semaforos_host: dict[str, threading.BoundedSemaphore] = {}
        self._cache_mem: dict[str, dict[str, Any]] = {}
        self.bytes_descargados: int = 0
        self.copias_usadas: list[dict[str, Any]] = []
        self._client = httpx2.Client(
            http2=False,
            verify=True,
            timeout=httpx2.Timeout(10.0, read=30.0),
            follow_redirects=True,
            max_redirects=MAX_REDIRECCIONES,
            headers={"User-Agent": USER_AGENT},
            transport=transport,
        )

    def __enter__(self) -> ClienteHttp:
        return self

    def __exit__(self, *_: object) -> None:
        self.cerrar()

    def cerrar(self) -> None:
        self._client.close()

    def _semaforo_de_host(self, url: str) -> threading.BoundedSemaphore:
        host = urlsplit(url).netloc or "local"
        with self._lock:
            sem = self._semaforos_host.get(host)
            if sem is None:
                sem = threading.BoundedSemaphore(MAX_CONCURRENCIA_HOST)
                self._semaforos_host[host] = sem
            return sem

    def _leer_cache(self, clave: str) -> dict[str, Any] | None:
        with self._lock:
            if self._repo is not None:
                if threading.get_ident() == self._hilo_repo:
                    return self._repo.leer_cache(clave)
                if self._ruta_db:
                    conn = sqlite3.connect(self._ruta_db, timeout=30)
                    try:
                        fila = conn.execute(
                            "SELECT clave, fuente, url, obtenido, estado_http, etag, "
                            "ultima_modificacion, cuerpo, bytes "
                            "FROM respuestas_fuente WHERE clave=?",
                            (clave,),
                        ).fetchone()
                        if not fila:
                            return None
                        cols = (
                            "clave",
                            "fuente",
                            "url",
                            "obtenido",
                            "estado_http",
                            "etag",
                            "ultima_modificacion",
                            "cuerpo",
                            "bytes",
                        )
                        return dict(zip(cols, fila))
                    finally:
                        conn.close()
            return self._cache_mem.get(clave)

    def _guardar_cache(
        self,
        clave: str,
        fuente: str,
        url: str,
        obtenido: str,
        estado_http: int,
        etag: str | None,
        ultima_modificacion: str | None,
        cuerpo: bytes,
    ) -> None:
        with self._lock:
            if self._repo is not None:
                if threading.get_ident() == self._hilo_repo:
                    self._repo.guardar_cache(
                        clave, fuente, url, obtenido, estado_http, etag, ultima_modificacion, cuerpo
                    )
                    return
                if self._ruta_db:
                    conn = sqlite3.connect(self._ruta_db, timeout=30)
                    try:
                        with conn:
                            conn.execute(
                                "INSERT OR REPLACE INTO respuestas_fuente "
                                "(clave, fuente, url, obtenido, estado_http, etag, ultima_modificacion, cuerpo, bytes) "
                                "VALUES (?,?,?,?,?,?,?,?,?)",
                                (
                                    clave,
                                    fuente,
                                    url,
                                    obtenido,
                                    estado_http,
                                    etag,
                                    ultima_modificacion,
                                    cuerpo,
                                    len(cuerpo),
                                ),
                            )
                    finally:
                        conn.close()
                    return
            self._cache_mem[clave] = {
                "clave": clave,
                "fuente": fuente,
                "url": url,
                "obtenido": obtenido,
                "estado_http": estado_http,
                "etag": etag,
                "ultima_modificacion": ultima_modificacion,
                "cuerpo": cuerpo,
                "bytes": len(cuerpo),
            }

    def _esperar(self, intento: int, retry_after: str | None = None) -> None:
        if self._espera_base <= 0:
            return
        demora: float | None = None
        if retry_after:
            try:
                demora = min(float(retry_after), 60.0)
            except ValueError:
                demora = None
        if demora is None:
            demora = self._espera_base * (2**intento) * random.uniform(0.7, 1.3)
        if demora > 0:
            time.sleep(demora)

    def solicitar_json(
        self,
        url: str,
        *,
        fuente: str,
        cuerpo: Any = None,
        usar_copia: bool = True,
        intentos: int = 3,
        validador: Callable[[Any], Any] | None = None,
        condicional: bool = True,
    ) -> ResultadoHttp:
        metodo = "GET" if cuerpo is None else "POST"
        clave = _clave_cache(metodo, url, cuerpo)
        previo = self._leer_cache(clave) if usar_copia else None
        req_headers: dict[str, str] = {}
        if cuerpo is not None:
            req_headers["Content-Type"] = "application/json"
        if previo and condicional:
            if previo.get("etag"):
                req_headers["If-None-Match"] = str(previo["etag"])
            if previo.get("ultima_modificacion"):
                req_headers["If-Modified-Since"] = str(previo["ultima_modificacion"])

        sem_host = self._semaforo_de_host(url)
        error: Exception | None = None
        t0 = time.monotonic()

        for intento in range(max(1, intentos)):
            try:
                with self._semaforo_global, sem_host:
                    resp = self._client.request(metodo, url, json=cuerpo, headers=req_headers)
                duracion_ms = int((time.monotonic() - t0) * 1000)

                if resp.status_code == 304 and previo is not None:
                    datos_copia = json.loads(bytes(previo["cuerpo"]).decode("utf-8"))
                    if validador is not None:
                        validador(datos_copia)
                    return ResultadoHttp(
                        datos=datos_copia,
                        estado_http=304,
                        desde_copia=False,
                        obtenido=_parsear_dt(previo.get("obtenido")),
                        bytes_descargados=0,
                        url=url,
                        etag=previo.get("etag"),
                        ultima_modificacion=previo.get("ultima_modificacion"),
                        duracion_ms=duracion_ms,
                    )

                if resp.status_code == 429 or resp.status_code >= 500:
                    error = ErrorFuente(f"HTTP {resp.status_code}")
                    if intento + 1 < intentos:
                        self._esperar(intento, resp.headers.get("retry-after"))
                        continue
                    break

                if resp.status_code >= 400:
                    error = ErrorFuente(f"HTTP {resp.status_code}")
                    break

                raw = resp.content
                if len(raw) > self._max_bytes:
                    error = ErrorFuente(f"La respuesta supera el máximo de {self._max_bytes} bytes.")
                    break

                with self._lock:
                    self.bytes_descargados += len(raw)

                datos = json.loads(raw.decode("utf-8"))
                if validador is not None:
                    validador(datos)

                obtenido_dt = ahora_utc(self._reloj)
                obtenido_iso = obtenido_dt.isoformat(timespec="seconds")
                etag = resp.headers.get("etag")
                last_mod = resp.headers.get("last-modified")
                if usar_copia:
                    self._guardar_cache(clave, fuente, url, obtenido_iso, resp.status_code, etag, last_mod, raw)
                return ResultadoHttp(
                    datos=datos,
                    estado_http=resp.status_code,
                    desde_copia=False,
                    obtenido=obtenido_dt,
                    bytes_descargados=len(raw),
                    url=url,
                    etag=etag,
                    ultima_modificacion=last_mod,
                    duracion_ms=duracion_ms,
                )
            except (httpx2.RequestError, ValueError, ValidationError, ErrorFuente) as exc:
                error = exc
                if isinstance(exc, httpx2.TooManyRedirects):
                    break
                if isinstance(exc, (ValueError, ValidationError)) and not isinstance(exc, httpx2.RequestError):
                    break
                if intento + 1 < intentos:
                    self._esperar(intento)
                    continue

        if usar_copia and previo is not None:
            try:
                datos_copia = json.loads(bytes(previo["cuerpo"]).decode("utf-8"))
                if validador is not None:
                    validador(datos_copia)
                obtenido_dt = _parsear_dt(previo.get("obtenido")) or ahora_utc(self._reloj)
                fecha_ba = obtenido_dt.astimezone(ZONA)
                mensaje = f"{fuente}: se usó la copia del {fecha_ba:%d/%m/%Y} (la fuente no respondió)."
                with self._lock:
                    self.copias_usadas.append(
                        {"fuente": fuente, "url": url, "obtenido": obtenido_dt, "mensaje": mensaje}
                    )
                return ResultadoHttp(
                    datos=datos_copia,
                    estado_http=int(previo.get("estado_http") or 200),
                    desde_copia=True,
                    obtenido=obtenido_dt,
                    bytes_descargados=0,
                    url=url,
                    etag=previo.get("etag"),
                    ultima_modificacion=previo.get("ultima_modificacion"),
                    duracion_ms=int((time.monotonic() - t0) * 1000),
                )
            except Exception:
                pass

        raise ErrorFuente(f"{fuente} ({url}): {error}") from error

    @staticmethod
    def _validar_destino_bytes(
        url: str,
        host_permitidos: Sequence[str] | None,
        validador_destino: Callable[[str], None] | None,
    ) -> None:
        try:
            partes = urlsplit(url.strip())
        except ValueError as exc:
            raise HostNoPermitido("Dirección URL mal formada.") from exc
        esquema = partes.scheme.lower()
        if esquema != "https":
            raise HostNoPermitido(f"Esquema no permitido ({esquema or 'vacío'}); solo se permite https.")
        if partes.username or partes.password:
            raise HostNoPermitido("La URL no puede incluir usuario ni contraseña.")
        try:
            puerto = partes.port
        except ValueError as exc:
            raise HostNoPermitido("Puerto inválido en la URL.") from exc
        if puerto not in (None, 443):
            raise HostNoPermitido(f"Puerto {puerto} no permitido; solo se admite 443.")
        host = (partes.hostname or "").lower()
        if not host:
            raise HostNoPermitido("Falta el host en la URL.")
        if host_permitidos is not None:
            permitidos = {h.lower() for h in host_permitidos}
            if host not in permitidos:
                raise HostNoPermitido(f"Host '{host}' fuera de host_permitidos.")
        if validador_destino is not None:
            validador_destino(url)

    def solicitar_bytes(
        self,
        url: str,
        *,
        fuente: str,
        host_permitidos: Sequence[str] | None = None,
        tipos_contenido: Sequence[str] | None = None,
        usar_copia: bool = True,
        intentos: int = 3,
        max_bytes: int = 2 * 1024 * 1024,
        validador: Callable[[bytes], Any] | None = None,
        condicional: bool = True,
        validador_destino: Callable[[str], None] | None = None,
    ) -> ResultadoBytes:
        """Descarga bytes (`GET` sin cookies, redirecciones manuales por host y tope por streaming)."""
        self._validar_destino_bytes(url, host_permitidos, validador_destino)
        clave = _clave_cache("GET", url, None)
        previo = self._leer_cache(clave) if usar_copia else None
        req_headers: dict[str, str] = {}
        if previo and condicional:
            if previo.get("etag"):
                req_headers["If-None-Match"] = str(previo["etag"])
            if previo.get("ultima_modificacion"):
                req_headers["If-Modified-Since"] = str(previo["ultima_modificacion"])

        tope_bytes = max(1, min(int(max_bytes), self._max_bytes))
        sem_host = self._semaforo_de_host(url)
        error: Exception | None = None
        t0 = time.monotonic()

        for intento in range(max(1, intentos)):
            try:
                url_actual = url
                for salto in range(MAX_REDIRECCIONES + 1):
                    self._validar_destino_bytes(url_actual, host_permitidos, validador_destino)
                    self._client.cookies.clear()
                    with (
                        self._semaforo_global,
                        sem_host,
                        self._client.stream(
                            "GET",
                            url_actual,
                            headers=req_headers,
                            follow_redirects=False,
                        ) as resp,
                    ):
                        duracion_ms = int((time.monotonic() - t0) * 1000)
                        if resp.status_code in (301, 302, 303, 307, 308):
                            loc = resp.headers.get("location")
                            if not loc:
                                raise ErrorNoticias(f"Redirección {resp.status_code} sin Location.")
                            if salto >= MAX_REDIRECCIONES:
                                raise ErrorNoticias("Se superó el máximo de redirecciones permitidas.")
                            url_actual = urljoin(url_actual, loc)
                            continue

                        if resp.status_code == 304 and previo is not None:
                            crudo_copia = bytes(previo["cuerpo"])
                            if validador is not None:
                                validador(crudo_copia)
                            return ResultadoBytes(
                                datos=crudo_copia,
                                estado_http=304,
                                desde_copia=False,
                                obtenido=_parsear_dt(previo.get("obtenido")),
                                bytes_descargados=0,
                                url=url_actual,
                                etag=previo.get("etag"),
                                ultima_modificacion=previo.get("ultima_modificacion"),
                                duracion_ms=duracion_ms,
                            )

                        if resp.status_code == 429 or resp.status_code >= 500:
                            error = ErrorNoticias(f"HTTP {resp.status_code}")
                            retry_after = resp.headers.get("retry-after")
                            break

                        if resp.status_code >= 400:
                            raise ErrorNoticias(f"HTTP {resp.status_code}")

                        ct_raw = resp.headers.get("content-type") or ""
                        ct_base = ct_raw.split(";", 1)[0].strip().lower()
                        if tipos_contenido is not None:
                            permitidos_ct = tuple(t.lower() for t in tipos_contenido)
                            if not ct_base or not any(t in ct_base for t in permitidos_ct):
                                raise ErrorNoticias(f"Content-Type no permitido ({ct_base or 'vacío'}).")

                        cl_hdr = resp.headers.get("content-length")
                        if cl_hdr and cl_hdr.strip().isdigit() and int(cl_hdr.strip()) > tope_bytes:
                            raise XmlRechazado(f"La respuesta supera el tamaño máximo ({tope_bytes} bytes).")

                        buf = bytearray()
                        for trozo in resp.iter_bytes():
                            buf.extend(trozo)
                            if len(buf) > tope_bytes:
                                raise XmlRechazado(f"La respuesta supera el tamaño máximo ({tope_bytes} bytes).")
                        raw = bytes(buf)

                        with self._lock:
                            self.bytes_descargados += len(raw)

                        if validador is not None:
                            validador(raw)

                        obtenido_dt = ahora_utc(self._reloj)
                        obtenido_iso = obtenido_dt.isoformat(timespec="seconds")
                        etag = resp.headers.get("etag")
                        last_mod = resp.headers.get("last-modified")
                        if usar_copia:
                            self._guardar_cache(clave, fuente, url, obtenido_iso, resp.status_code, etag, last_mod, raw)
                        return ResultadoBytes(
                            datos=raw,
                            estado_http=resp.status_code,
                            desde_copia=False,
                            obtenido=obtenido_dt,
                            bytes_descargados=len(raw),
                            url=url_actual,
                            etag=etag,
                            ultima_modificacion=last_mod,
                            content_type=ct_base,
                            duracion_ms=duracion_ms,
                        )
                else:
                    raise ErrorNoticias("Se superó el máximo de redirecciones permitidas.")

                if intento + 1 < intentos:
                    self._esperar(intento, retry_after)
                    continue
                break
            except (HostNoPermitido, XmlRechazado):
                raise
            except ErrorNoticias as exc:
                error = exc
                break
            except httpx2.RequestError as exc:
                error = exc
                if intento + 1 < intentos:
                    self._esperar(intento)
                    continue
                break
            finally:
                self._client.cookies.clear()

        if isinstance(error, ErrorNoticias):
            raise error
        raise ErrorNoticias(f"{fuente} ({url}): {error}") from error


def pedir(
    url: str,
    cuerpo: Any = None,
    intentos: int = 3,
    usar_copia: bool = True,
    viejos: list[str] | None = None,
    *,
    cliente: ClienteHttp | None = None,
    fuente: str = "Fuente externa",
    validador: Callable[[Any], Any] | None = None,
    condicional: bool = True,
) -> Any:
    """Atajo compatible para pedidos JSON usando ClienteHttp."""
    propio = cliente is None
    cli = cliente or ClienteHttp()
    try:
        res = cli.solicitar_json(
            url,
            fuente=fuente,
            cuerpo=cuerpo,
            usar_copia=usar_copia,
            intentos=intentos,
            validador=validador,
            condicional=condicional,
        )
        if res.desde_copia and viejos is not None:
            viejos.append(url)
        return res.datos
    finally:
        if propio:
            cli.cerrar()
