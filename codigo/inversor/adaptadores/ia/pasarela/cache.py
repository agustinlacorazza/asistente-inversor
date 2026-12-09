"""Caché persistente (`cache_ia`) y deduplicación en vuelo (`15` §8)."""

from __future__ import annotations

import hashlib
import json
import threading
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

from inversor.aplicacion.modelos_ia import PedidoLLM, RespuestaLLM


def clave_cache(pedido: PedidoLLM, *, version_textos: str = "1") -> str:
    """SHA-256 canónica de tarea + mensajes normalizados + esquema + herramienta + versión."""
    payload = {
        "tarea": pedido.tarea.value,
        "mensajes": [{"rol": m.rol, "texto": m.texto.strip()} for m in pedido.mensajes],
        "esquema": pedido.esquema,
        "herramienta": pedido.herramienta,
        "esfuerzo": pedido.esfuerzo,
        "buscar": pedido.buscar,
        "etiqueta": pedido.etiqueta.value if pedido.etiqueta else None,
        "version_textos": version_textos,
    }
    crudo = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(crudo.encode("utf-8")).hexdigest()


@dataclass
class _Vuelo:
    evento: threading.Event = field(default_factory=threading.Event)
    respuesta: RespuestaLLM | None = None
    error: BaseException | None = None


class CacheIA:
    """Memoria + `cache_ia` SQLite + deduplicación de pedidos idénticos en paralelo."""

    def __init__(
        self,
        *,
        repo_factory: Callable[[], Any],
        ventana_s: int = 600,
        reloj: Any | None = None,
    ) -> None:
        self._repo_factory = repo_factory
        self._ventana_s = max(0, int(ventana_s))
        self._reloj = reloj
        self._memoria: dict[str, tuple[datetime, dict[str, Any]]] = {}
        self._en_vuelo: dict[str, _Vuelo] = {}
        self._lock = threading.Lock()
        self._purgar_vencidas()

    def _ahora(self) -> datetime:
        if self._reloj is not None:
            return self._reloj.ahora()
        return datetime.now(timezone.utc)

    def _purgar_vencidas(self) -> None:
        if self._ventana_s <= 0:
            return
        ahora_iso = self._ahora().strftime("%Y-%m-%dT%H:%M:%SZ")
        try:
            repo = self._repo_factory()
            try:
                repo.purgar_cache_ia(ahora_iso)
            finally:
                repo.cerrar()
        except Exception:
            pass

    def consultar(self, clave: str) -> RespuestaLLM | None:
        if self._ventana_s <= 0:
            return None
        ahora = self._ahora()
        with self._lock:
            hit = self._memoria.get(clave)
            if hit is not None:
                expira, payload = hit
                if ahora < expira:
                    resp = RespuestaLLM.model_validate(payload)
                    return resp.model_copy(update={"desde_cache": True})
                self._memoria.pop(clave, None)

        ahora_iso = ahora.strftime("%Y-%m-%dT%H:%M:%SZ")
        repo = self._repo_factory()
        try:
            datos = repo.leer_cache_ia(clave, ahora_iso)
        finally:
            repo.cerrar()
        if not datos:
            return None
        resp = RespuestaLLM.model_validate(datos)
        expira_mem = ahora + timedelta(seconds=self._ventana_s)
        with self._lock:
            self._memoria[clave] = (expira_mem, datos)
        return resp.model_copy(update={"desde_cache": True})

    def guardar(self, clave: str, respuesta: RespuestaLLM) -> None:
        if self._ventana_s <= 0:
            return
        ahora = self._ahora()
        expira = ahora + timedelta(seconds=self._ventana_s)
        payload = respuesta.model_copy(update={"desde_cache": False}).model_dump(mode="json")
        with self._lock:
            self._memoria[clave] = (expira, payload)
        repo = self._repo_factory()
        try:
            repo.guardar_cache_ia(
                clave,
                payload,
                ahora.strftime("%Y-%m-%dT%H:%M:%SZ"),
                expira.strftime("%Y-%m-%dT%H:%M:%SZ"),
            )
        finally:
            repo.cerrar()

    def ejecutar_deduplicado(self, clave: str, fn: Callable[[], RespuestaLLM]) -> RespuestaLLM:
        soy_lider = False
        with self._lock:
            vuelo = self._en_vuelo.get(clave)
            if vuelo is None:
                vuelo = _Vuelo()
                self._en_vuelo[clave] = vuelo
                soy_lider = True

        if not soy_lider:
            vuelo.evento.wait(timeout=300.0)
            if vuelo.error is not None:
                raise vuelo.error
            assert vuelo.respuesta is not None
            return vuelo.respuesta.model_copy(update={"desde_cache": True})

        try:
            resp = fn()
            vuelo.respuesta = resp
            return resp
        except BaseException as exc:
            vuelo.error = exc
            raise
        finally:
            vuelo.evento.set()
            with self._lock:
                self._en_vuelo.pop(clave, None)
