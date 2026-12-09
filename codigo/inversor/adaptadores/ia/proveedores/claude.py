"""Adaptador oficial para Anthropic Claude mediante `anthropic` (`15` §2, `16` D-28 y D-29)."""

from __future__ import annotations

import json
import time
from typing import Any, Callable, Iterator, Literal

from inversor.adaptadores.ia.proveedores.comun import (
    ExcepcionLLM,
    adaptar_mensajes,
    clasificar_excepcion_http_generica,
    extraer_json_texto,
    latencia_desde_ms,
    parsear_limites_cabeceras,
    sin_seguimiento,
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
    Uso,
)


class AdaptadorClaude:
    """Adaptador Claude (`anthropic.Anthropic`) con `max_retries=0`, sin `BETA_RESPALDO` (`D-28`)."""

    id = "claude"

    def __init__(
        self,
        clave: str | None = None,
        *,
        origen: Literal["almacen", "entorno", "sesion_ant"] = "almacen",
        nivel: Nivel = Nivel.PAGO,
        base_url: str | None = None,
        cliente_fabrica: Callable[..., Any] | None = None,
    ) -> None:
        self._clave = clave
        self._origen = origen
        self._nivel = nivel
        self._base_url = base_url
        self._cliente_fabrica = cliente_fabrica

    def _crear_cliente(self, limite_s: float) -> Any:
        if self._cliente_fabrica is not None:
            return self._cliente_fabrica(
                clave=self._clave,
                origen=self._origen,
                limite_s=limite_s,
                base_url=self._base_url,
            )
        import anthropic

        kwargs: dict[str, Any] = {"max_retries": 0, "timeout": float(limite_s)}
        if self._base_url:
            kwargs["base_url"] = self._base_url
        if self._origen == "sesion_ant":
            if self._clave:
                kwargs["auth_token"] = self._clave
        elif self._clave:
            kwargs["api_key"] = self._clave
        return anthropic.Anthropic(**kwargs)

    def _preparar_parametros(self, modelo: str, pedido: PedidoLLM) -> dict[str, Any]:
        sistema, dialogo = adaptar_mensajes(pedido)
        kwargs: dict[str, Any] = {
            "model": modelo,
            "max_tokens": int(pedido.max_tokens_salida),
            "messages": dialogo,
        }
        if sistema:
            if pedido.prefijo_comun > 0:
                kwargs["system"] = [{"type": "text", "text": sistema, "cache_control": {"type": "ephemeral"}}]
            else:
                kwargs["system"] = sistema

        tools: list[dict[str, Any]] = []
        if pedido.buscar:
            web_tool: dict[str, Any] = {"type": "web_search_20250305", "name": "web_search"}
            if pedido.max_busquedas > 0:
                web_tool["max_uses"] = int(pedido.max_busquedas)
            if pedido.dominios:
                web_tool["allowed_domains"] = list(pedido.dominios)
            tools.append(web_tool)
        if pedido.esquema is not None:
            nombre_herr = pedido.herramienta or "entregar_resultado"
            tools.append(
                {
                    "name": nombre_herr,
                    "description": "Entrega el resultado estructurado siguiendo exactamente el esquema.",
                    "input_schema": pedido.esquema,
                }
            )
            if not pedido.buscar:
                kwargs["tool_choice"] = {"type": "tool", "name": nombre_herr}
        if tools:
            kwargs["tools"] = tools
        return kwargs

    @staticmethod
    def _extraer_respuesta(
        resp: Any, pedido: PedidoLLM
    ) -> tuple[dict[str, Any] | None, str | None, Uso, dict[str, str]]:
        stop = getattr(resp, "stop_reason", None)
        if stop == "refusal":
            raise ExcepcionLLM(ErrorLLM(tipo=TipoError.RECHAZO, mensaje_publico="Claude rechazó el pedido."))
        if stop == "max_tokens":
            raise ExcepcionLLM(
                ErrorLLM(tipo=TipoError.SALIDA_INVALIDA, mensaje_publico="La respuesta de Claude se cortó por largo.")
            )

        usage = getattr(resp, "usage", None)
        srv_usage = getattr(usage, "server_tool_use", None) if usage else None
        uso = Uso(
            entrada=int(getattr(usage, "input_tokens", 0) or 0),
            salida=int(getattr(usage, "output_tokens", 0) or 0),
            entrada_cacheada=int(getattr(usage, "cache_read_input_tokens", 0) or 0),
            busquedas=int(getattr(srv_usage, "web_search_requests", 0) or 0),
        )

        textos: list[str] = []
        datos_tool: dict[str, Any] | None = None
        fuentes: dict[str, str] = {}
        nombre_herr = pedido.herramienta or "entregar_resultado"

        for bloque in getattr(resp, "content", None) or ():
            tipo = getattr(bloque, "type", None)
            if tipo == "text":
                txt = getattr(bloque, "text", None) or ""
                textos.append(txt)
                for cita in getattr(bloque, "citations", None) or ():
                    url_c = getattr(cita, "url", None)
                    if url_c:
                        limpia = sin_seguimiento(str(url_c))
                        if limpia:
                            fuentes[limpia] = str(getattr(cita, "title", None) or limpia)
            elif tipo == "tool_use" and getattr(bloque, "name", None) == nombre_herr:
                inp = getattr(bloque, "input", None)
                if isinstance(inp, dict):
                    datos_tool = inp
            elif tipo == "web_search_tool_result":
                for item in getattr(bloque, "content", None) or ():
                    url_r = getattr(item, "url", None)
                    if url_r:
                        limpia = sin_seguimiento(str(url_r))
                        if limpia:
                            fuentes[limpia] = str(getattr(item, "title", None) or limpia)

        texto_unido = "\n".join(t for t in textos if t).strip()
        if pedido.esquema is not None:
            if datos_tool is None:
                try:
                    datos_tool = extraer_json_texto(texto_unido)
                except ValueError as err:
                    raise ExcepcionLLM(ErrorLLM(tipo=TipoError.SALIDA_INVALIDA, mensaje_publico=str(err))) from err
            return datos_tool, None, uso, fuentes
        return None, texto_unido, uso, fuentes

    def generar(self, modelo: str, pedido: PedidoLLM, limite_s: float) -> RespuestaLLM:
        t0 = time.monotonic()
        cliente = self._crear_cliente(limite_s)
        kwargs = self._preparar_parametros(modelo, pedido)
        resp = cliente.messages.create(**kwargs)
        datos, texto, uso, fuentes = self._extraer_respuesta(resp, pedido)
        return RespuestaLLM(
            datos=datos,
            texto=texto,
            uso=uso,
            fuentes=fuentes,
            proveedor=self.id,
            modelo=modelo,
            nivel=self._nivel,
            latencia_ms=latencia_desde_ms(t0),
            primer_token_ms=None,
            intentos=1,
            desde_cache=False,
        )

    def transmitir(self, modelo: str, pedido: PedidoLLM, limite_s: float) -> Iterator[Fragmento | RespuestaLLM]:
        t0 = time.monotonic()
        cliente = self._crear_cliente(limite_s)
        kwargs = self._preparar_parametros(modelo, pedido)
        primer_ms: int | None = None
        if hasattr(cliente.messages, "stream"):
            with cliente.messages.stream(**kwargs) as stream:
                for txt in getattr(stream, "text_stream", ()):
                    if txt:
                        if primer_ms is None:
                            primer_ms = latencia_desde_ms(t0)
                        yield Fragmento(
                            tipo="texto",
                            texto=txt,
                            tokens_salida=max(1, len(txt) // 4),
                            transcurrido_ms=latencia_desde_ms(t0),
                        )
                final_msg = stream.get_final_message()
            datos, texto, uso, fuentes = self._extraer_respuesta(final_msg, pedido)
        else:
            resp = cliente.messages.create(**kwargs)
            datos, texto, uso, fuentes = self._extraer_respuesta(resp, pedido)
            if texto:
                primer_ms = latencia_desde_ms(t0)
                yield Fragmento(tipo="texto", texto=texto, tokens_salida=uso.salida, transcurrido_ms=primer_ms)
        if datos is not None and texto is None and primer_ms is None:
            _ = json.dumps(datos)
        yield RespuestaLLM(
            datos=datos,
            texto=texto,
            uso=uso,
            fuentes=fuentes,
            proveedor=self.id,
            modelo=modelo,
            nivel=self._nivel,
            latencia_ms=latencia_desde_ms(t0),
            primer_token_ms=primer_ms,
            intentos=1,
            desde_cache=False,
        )

    def listar_modelos(self) -> list[ModeloDisponible]:
        cliente = self._crear_cliente(10.0)
        res = cliente.models.list(limit=20)
        items = getattr(res, "data", None) or res
        salida: list[ModeloDisponible] = []
        for m in items:
            mid = getattr(m, "id", None)
            if mid:
                salida.append(
                    ModeloDisponible(
                        id=str(mid),
                        nombre=str(getattr(m, "display_name", None) or mid),
                        contexto_max_tokens=200_000,
                        capacidades=self.capacidades(str(mid)),
                        gratuito=False,
                    )
                )
        return salida

    def probar_conexion(self) -> ResultadoPrueba:
        t0 = time.monotonic()
        modelos = self.listar_modelos()
        return ResultadoPrueba(
            proveedor="claude",
            ok=True,
            estado="listo",
            modelos_texto=[m.id for m in modelos[:10]],
            faltan=[],
            aviso="Sesión de la herramienta ant" if self._origen == "sesion_ant" else None,
            latencia_ms=latencia_desde_ms(t0),
            genero=False,
            uso=None,
        )

    def capacidades(self, modelo: str) -> Capacidades:
        return Capacidades(
            busqueda_web=True,
            salida_estructurada=True,
            transmision=True,
            cache_prompt=True,
            razonamiento=True,
            contexto_max_tokens=200_000,
        )

    def clasificar_error(self, error: Exception) -> ErrorLLM:
        return clasificar_excepcion_http_generica(error, secretos=(self._clave,))

    def limites_informados(self, respuesta_cruda: Any) -> LimitesInformados | None:
        resp = getattr(respuesta_cruda, "response", respuesta_cruda)
        hdrs = getattr(resp, "headers", None)
        if not hdrs:
            return None
        return parsear_limites_cabeceras(dict(hdrs))
