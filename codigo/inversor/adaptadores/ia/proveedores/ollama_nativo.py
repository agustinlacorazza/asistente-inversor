"""Cliente de la API nativa de Ollama (`/api/chat`) con la forma del SDK `openai`.

El endpoint compatible `/v1` de Ollama ignora `num_ctx` (https://docs.ollama.com/api/openai-compatibility), así que
los pedidos largos llegaban recortados al contexto por defecto. La API nativa sí respeta `options` y `think`.
"""

from __future__ import annotations

import copy
import json
from types import SimpleNamespace
from typing import Any, Iterator

import httpx2

# Tope de elementos por lista: corta los bucles de repetición sin recortar salidas reales.
MAX_ELEMENTOS_LISTA = 40
PENALIDAD_REPETICION = 1.1


class ErrorOllama(Exception):
    def __init__(self, status_code: int, detalle: str) -> None:
        super().__init__(f"{status_code} {detalle}")
        self.status_code = status_code


def raiz_de(url_base: str) -> str:
    """`http://127.0.0.1:11434/v1` -> `http://127.0.0.1:11434`."""
    return url_base.rstrip("/").removesuffix("/v1")


def es_ollama(url_base: str, *, timeout_s: float, transporte: httpx2.BaseTransport | None = None) -> bool:
    """Solo Ollama responde `/api/version` con la clave `version` (LM Studio y otros, no)."""
    try:
        with httpx2.Client(timeout=timeout_s, transport=transporte, trust_env=False) as cliente:
            resp = cliente.get(f"{raiz_de(url_base)}/api/version")
            return resp.status_code == 200 and "version" in resp.json()
    except (httpx2.HTTPError, ValueError, TypeError):
        return False


def acotar_listas(esquema: dict[str, Any]) -> dict[str, Any]:
    copia = copy.deepcopy(esquema)

    def _visitar(nodo: Any) -> None:
        if isinstance(nodo, dict):
            if nodo.get("type") == "array":
                nodo.setdefault("maxItems", MAX_ELEMENTOS_LISTA)
            for valor in nodo.values():
                _visitar(valor)
        elif isinstance(nodo, list):
            for valor in nodo:
                _visitar(valor)

    _visitar(copia)
    return copia


def _cuerpo(kwargs: dict[str, Any]) -> dict[str, Any]:
    extra = kwargs.get("extra_body") or {}
    opciones = dict(extra.get("options") or {})
    opciones["num_predict"] = kwargs.get("max_tokens")
    opciones["temperature"] = kwargs.get("temperature")
    opciones["repeat_penalty"] = PENALIDAD_REPETICION
    cuerpo: dict[str, Any] = {
        "model": kwargs["model"],
        "messages": kwargs["messages"],
        "options": opciones,
        "stream": bool(kwargs.get("stream")),
    }
    for clave in ("think", "keep_alive"):
        if clave in extra:
            cuerpo[clave] = extra[clave]
    formato = kwargs.get("response_format")
    if formato:
        if formato["type"] == "json_schema":
            cuerpo["format"] = acotar_listas(formato["json_schema"]["schema"])
        else:
            cuerpo["format"] = "json"
    return cuerpo


class ClienteOllama:
    """Expone `chat.completions.create(**kwargs)` sobre `/api/chat`."""

    def __init__(self, url_base: str, *, timeout_s: float, transporte: httpx2.BaseTransport | None = None) -> None:
        self._url = f"{raiz_de(url_base)}/api/chat"
        self._timeout_s = float(timeout_s)
        self._transporte = transporte
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._crear))

    def _cliente_http(self) -> httpx2.Client:
        return httpx2.Client(timeout=self._timeout_s, transport=self._transporte, trust_env=False)

    def _crear(self, **kwargs: Any) -> Any:
        cuerpo = _cuerpo(kwargs)
        if cuerpo["stream"]:
            return self._transmitir(cuerpo)
        try:
            with self._cliente_http() as cliente:
                resp = cliente.post(self._url, json=cuerpo)
        except httpx2.TimeoutException as exc:
            raise TimeoutError("Ollama no respondió a tiempo.") from exc
        except httpx2.TransportError as exc:
            raise ConnectionError(f"Se cortó la conexión con Ollama: {exc}") from exc
        if resp.status_code != 200:
            raise ErrorOllama(resp.status_code, resp.text[:300])
        datos = resp.json()
        mensaje = datos.get("message") or {}
        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    finish_reason=datos.get("done_reason"),
                    message=SimpleNamespace(content=mensaje.get("content"), reasoning=mensaje.get("thinking")),
                )
            ],
            usage=SimpleNamespace(
                prompt_tokens=datos.get("prompt_eval_count"), completion_tokens=datos.get("eval_count")
            ),
        )

    def _transmitir(self, cuerpo: dict[str, Any]) -> Iterator[Any]:
        try:
            with self._cliente_http() as cliente, cliente.stream("POST", self._url, json=cuerpo) as resp:
                if resp.status_code != 200:
                    resp.read()
                    raise ErrorOllama(resp.status_code, resp.text[:300])
                for linea in resp.iter_lines():
                    if not linea.strip():
                        continue
                    texto = (json.loads(linea).get("message") or {}).get("content")
                    yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=texto))])
        except httpx2.TimeoutException as exc:
            raise TimeoutError("Ollama no respondió a tiempo.") from exc
        except httpx2.TransportError as exc:
            raise ConnectionError(f"Se cortó la conexión con Ollama: {exc}") from exc
