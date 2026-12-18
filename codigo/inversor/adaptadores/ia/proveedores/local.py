"""Adaptador para servidor local OpenAI-compatible (Ollama, LM Studio, etc.) (`15` §2, `S-10`, `S-17`)."""

from __future__ import annotations

import json
import logging
import time
from typing import Any, Callable, Iterator

import httpx2

from inversor.adaptadores.ia.proveedores import ollama_nativo
from inversor.adaptadores.ia.proveedores.comun import (
    ExcepcionLLM,
    adaptar_mensajes,
    clasificar_excepcion_http_generica,
    extraer_json_texto,
    latencia_desde_ms,
    validar_url_local,
)
from inversor.aplicacion.modelos_ia import (
    Capacidades,
    ErrorLLM,
    Fragmento,
    LimitesInformados,
    ModeloDisponible,
    Nivel,
    PedidoLLM,
    RespuestaLLM,
    ResultadoPrueba,
    TipoError,
    TipoTarea,
    Uso,
)

log = logging.getLogger("inversor.ia")


class AdaptadorLocal:
    """Adaptador local restringido a loopback (`127.0.0.1`, `::1`, `localhost`) con timeout de 2 s."""

    id = "local"

    def __init__(
        self,
        *,
        url_base: str = "http://127.0.0.1:11434/v1",
        clave: str | None = None,
        timeout_conexion_s: float = 2.0,
        usar_gpu: bool | None = None,
        contexto_tokens: int | None = None,
        cliente_fabrica: Callable[..., Any] | None = None,
        transporte: httpx2.BaseTransport | None = None,
    ) -> None:
        self._url_base = validar_url_local(url_base)
        self._clave = clave
        self._timeout_conexion_s = float(timeout_conexion_s)
        self._usar_gpu = usar_gpu
        self._contexto_tokens = int(contexto_tokens) if contexto_tokens is not None else 16384
        self._cliente_fabrica = cliente_fabrica
        self._transporte = transporte
        self._ollama: bool | None = None

    def _crear_cliente(self, timeout_s: float) -> Any:
        url_segura = validar_url_local(self._url_base)
        if self._cliente_fabrica is not None:
            return self._cliente_fabrica(
                clave=self._clave or "local",
                limite_s=timeout_s,
                base_url=url_segura,
            )
        import openai

        return openai.OpenAI(
            api_key=self._clave or "local",
            base_url=url_segura,
            max_retries=0,
            timeout=float(timeout_s),
        )

    def _es_ollama(self) -> bool:
        if self._ollama is None:
            detectado = ollama_nativo.es_ollama(
                self._url_base, timeout_s=self._timeout_conexion_s, transporte=self._transporte
            )
            if not detectado:
                return False  # puede estar apagado: se vuelve a probar en el próximo pedido
            self._ollama = True
        return self._ollama

    def _cliente_para_chat(self, timeout_s: float) -> Any:
        """Ollama va por su API nativa (respeta `num_ctx`); el resto, por la compatible con OpenAI."""
        if self._cliente_fabrica is None and self._es_ollama():
            url_segura = validar_url_local(self._url_base)
            return ollama_nativo.ClienteOllama(url_segura, timeout_s=timeout_s, transporte=self._transporte)
        return self._crear_cliente(timeout_s)

    def _preparar_parametros(
        self,
        modelo: str,
        pedido: PedidoLLM,
        *,
        usar_json_schema: bool = True,
        modo_formato: str | None = None,
        usar_think_off: bool = True,
    ) -> dict[str, Any]:
        sistema, dialogo = adaptar_mensajes(pedido)
        sistema_final = sistema
        if pedido.esquema is not None:
            instruccion_json = (
                "\n\nDevuelve UNICAMENTE un objeto JSON valido (sin texto adicional ni bloques markdown) "
                f"que cumpla exactamente con este esquema JSON:\n{json.dumps(pedido.esquema, ensure_ascii=False)}"
            )
            sistema_final = f"{sistema_final or ''}{instruccion_json}".strip()
        mensajes = ([{"role": "system", "content": sistema_final}] if sistema_final else []) + dialogo

        max_tokens = int(pedido.max_tokens_salida)
        mod_low = str(modelo or "").lower()
        if pedido.tarea != TipoTarea.PRUEBA and mod_low.startswith(("qwen3", "deepseek-r1")):
            max_tokens = max(max_tokens, 8192)

        opciones: dict[str, Any] = {"num_ctx": max(2048, int(self._contexto_tokens))}
        if self._usar_gpu is True:
            opciones["num_gpu"] = -1
        elif self._usar_gpu is False:
            opciones["num_gpu"] = 0

        extra_body: dict[str, Any] = {"options": opciones, "keep_alive": "10m"}
        if usar_think_off and mod_low.startswith("qwen3"):
            extra_body["think"] = False

        kwargs: dict[str, Any] = {
            "model": modelo,
            "messages": mensajes,
            "max_tokens": max_tokens,
            "temperature": 0.3,
            "extra_body": extra_body,
        }
        formato_ef = modo_formato or ("json_schema" if usar_json_schema else "json_object")
        if pedido.esquema is not None and formato_ef != "ninguno":
            if formato_ef == "json_schema":
                kwargs["response_format"] = {
                    "type": "json_schema",
                    "json_schema": {
                        "name": pedido.herramienta or "salida",
                        "schema": pedido.esquema,
                    },
                }
            else:
                kwargs["response_format"] = {"type": "json_object"}
        return kwargs

    @staticmethod
    def _es_error_compatibilidad_ollama(exc: Exception) -> bool:
        status = getattr(exc, "status_code", None) or getattr(exc, "code", None)
        low = str(exc).lower()
        if status in (400, 422, 500):
            if any(tok in low for tok in ("response_format", "json_schema", "schema", "think", "grammar")):
                return True
            if status == 400:
                return True
        return False

    @staticmethod
    def _es_error_think(exc: Exception) -> bool:
        return "think" in str(exc).lower()

    def generar(self, modelo: str, pedido: PedidoLLM, limite_s: float) -> RespuestaLLM:
        t0 = time.monotonic()
        cliente = self._cliente_para_chat(limite_s)
        modos = ("json_schema", "json_object", "ninguno") if pedido.esquema is not None else ("ninguno",)
        usar_think_off = True
        resp = None
        ultima_exc: Exception | None = None

        for idx_modo, modo in enumerate(modos):
            kwargs = self._preparar_parametros(
                modelo,
                pedido,
                modo_formato=modo,
                usar_think_off=usar_think_off,
            )
            try:
                resp = cliente.chat.completions.create(**kwargs)
                break
            except Exception as exc:
                ultima_exc = exc
                if usar_think_off and self._es_error_think(exc):
                    usar_think_off = False
                    log.warning("IA local %s no aceptó think=false (%s); reintentando sin flag.", modelo, exc)
                    kwargs = self._preparar_parametros(
                        modelo,
                        pedido,
                        modo_formato=modo,
                        usar_think_off=False,
                    )
                    try:
                        resp = cliente.chat.completions.create(**kwargs)
                        break
                    except Exception as exc2:
                        ultima_exc = exc2
                        exc = exc2
                if idx_modo + 1 < len(modos) and self._es_error_compatibilidad_ollama(exc):
                    log.warning(
                        "IA local %s falló con formato %s (%s); reintentando con %s.",
                        modelo,
                        modo,
                        exc,
                        modos[idx_modo + 1],
                    )
                    continue
                raise

        if resp is None:
            assert ultima_exc is not None
            raise ultima_exc

        eleccion = (getattr(resp, "choices", None) or [None])[0]
        if eleccion is None:
            raise ExcepcionLLM(
                ErrorLLM(tipo=TipoError.SALIDA_INVALIDA, mensaje_publico="El modelo local devolvió respuesta vacía.")
            )
        msg = getattr(eleccion, "message", None)
        finish_reason = getattr(eleccion, "finish_reason", None)
        texto_bruto = str(getattr(msg, "content", None) or "")
        razonamiento = str(getattr(msg, "reasoning", None) or getattr(msg, "reasoning_content", None) or "")
        usage = getattr(resp, "usage", None)
        uso = Uso(
            entrada=int(getattr(usage, "prompt_tokens", 0) or 0),
            salida=int(getattr(usage, "completion_tokens", 0) or 0),
        )
        if pedido.esquema is not None:
            try:
                datos: dict[str, Any] | None = extraer_json_texto(texto_bruto)
            except ValueError as err:
                if razonamiento.strip():
                    try:
                        datos = extraer_json_texto(razonamiento)
                    except ValueError:
                        datos = None
                else:
                    datos = None
                if datos is None:
                    log.warning(
                        "IA local %s devolvió JSON inválido (finish=%s, len_content=%d, len_reasoning=%d): %s",
                        modelo,
                        finish_reason,
                        len(texto_bruto),
                        len(razonamiento),
                        texto_bruto[:220],
                    )
                    raise ExcepcionLLM(ErrorLLM(tipo=TipoError.SALIDA_INVALIDA, mensaje_publico=str(err))) from err
            texto_out: str | None = None
        else:
            datos = None
            texto_out = texto_bruto or razonamiento
        return RespuestaLLM(
            datos=datos,
            texto=texto_out,
            uso=uso,
            fuentes={},
            proveedor=self.id,
            modelo=modelo,
            nivel=Nivel.LOCAL,
            latencia_ms=latencia_desde_ms(t0),
            primer_token_ms=None,
            intentos=1,
            desde_cache=False,
        )

    def transmitir(self, modelo: str, pedido: PedidoLLM, limite_s: float) -> Iterator[Fragmento | RespuestaLLM]:
        t0 = time.monotonic()
        cliente = self._cliente_para_chat(limite_s)
        kwargs = self._preparar_parametros(modelo, pedido)
        kwargs["stream"] = True
        partes: list[str] = []
        primer_ms: int | None = None
        for chunk in cliente.chat.completions.create(**kwargs):
            cands = getattr(chunk, "choices", None) or ()
            if not cands:
                continue
            delta = getattr(cands[0], "delta", None)
            txt = str(getattr(delta, "content", None) or "")
            if txt:
                if primer_ms is None:
                    primer_ms = latencia_desde_ms(t0)
                partes.append(txt)
                yield Fragmento(
                    tipo="texto",
                    texto=txt,
                    tokens_salida=max(1, len(txt) // 4),
                    transcurrido_ms=latencia_desde_ms(t0),
                )
        texto_total = "".join(partes)
        if pedido.esquema is not None:
            try:
                datos: dict[str, Any] | None = extraer_json_texto(texto_total)
            except ValueError as err:
                raise ExcepcionLLM(ErrorLLM(tipo=TipoError.SALIDA_INVALIDA, mensaje_publico=str(err))) from err
            texto_out: str | None = None
        else:
            datos = None
            texto_out = texto_total
        yield RespuestaLLM(
            datos=datos,
            texto=texto_out,
            uso=Uso(),
            fuentes={},
            proveedor=self.id,
            modelo=modelo,
            nivel=Nivel.LOCAL,
            latencia_ms=latencia_desde_ms(t0),
            primer_token_ms=primer_ms,
            intentos=1,
            desde_cache=False,
        )

    def listar_modelos(self) -> list[ModeloDisponible]:
        cliente = self._crear_cliente(self._timeout_conexion_s)
        res = cliente.models.list()
        items = getattr(res, "data", None) or res
        salida: list[ModeloDisponible] = []
        for m in items:
            mid = getattr(m, "id", None)
            if mid:
                salida.append(
                    ModeloDisponible(
                        id=str(mid),
                        nombre=str(mid),
                        contexto_max_tokens=None,
                        capacidades=self.capacidades(str(mid)),
                        gratuito=True,
                    )
                )
        return salida

    def probar_conexion(self) -> ResultadoPrueba:
        t0 = time.monotonic()
        modelos = self.listar_modelos()
        return ResultadoPrueba(
            proveedor="local",
            ok=True,
            estado="listo",
            modelos_texto=[m.id for m in modelos[:10]],
            faltan=[],
            aviso=None,
            latencia_ms=latencia_desde_ms(t0),
            genero=False,
            uso=None,
        )

    def capacidades(self, modelo: str) -> Capacidades:
        return Capacidades(
            busqueda_web=False,
            salida_estructurada=True,
            transmision=True,
            cache_prompt=False,
            razonamiento=True,
            contexto_max_tokens=self._contexto_tokens,
        )

    def clasificar_error(self, error: Exception) -> ErrorLLM:
        return clasificar_excepcion_http_generica(error, secretos=(self._clave,))

    def limites_informados(self, respuesta_cruda: Any) -> LimitesInformados | None:
        return None
