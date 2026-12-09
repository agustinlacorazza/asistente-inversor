"""Adaptador oficial para OpenAI mediante `openai` (`15` §2, `responses.create` con `store=False`)."""

from __future__ import annotations

import time
from typing import Any, Callable, Iterator

from inversor.adaptadores.ia.proveedores.comun import (
    ExcepcionLLM,
    adaptar_mensajes,
    asegurar_schema_estricto,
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

_ESFUERZO = {"bajo": "low", "medio": "medium", "alto": "high"}


class AdaptadorOpenAI:
    """Adaptador OpenAI usando `openai.OpenAI(..., max_retries=0)` y `store=False` obligatorio."""

    id = "openai"

    def __init__(
        self,
        clave: str,
        *,
        nivel: Nivel = Nivel.PAGO,
        base_url: str | None = None,
        cliente_fabrica: Callable[..., Any] | None = None,
    ) -> None:
        self._clave = str(clave)
        self._nivel = nivel
        self._base_url = base_url
        self._cliente_fabrica = cliente_fabrica

    def _crear_cliente(self, limite_s: float) -> Any:
        if self._cliente_fabrica is not None:
            return self._cliente_fabrica(clave=self._clave, limite_s=limite_s, base_url=self._base_url)
        import openai

        kwargs: dict[str, Any] = {
            "api_key": self._clave,
            "max_retries": 0,
            "timeout": float(limite_s),
        }
        if self._base_url:
            kwargs["base_url"] = self._base_url
        return openai.OpenAI(**kwargs)

    def _preparar_parametros(self, modelo: str, pedido: PedidoLLM) -> dict[str, Any]:
        sistema, dialogo = adaptar_mensajes(pedido)
        kwargs: dict[str, Any] = {
            "model": modelo,
            "input": dialogo,
            "max_output_tokens": int(pedido.max_tokens_salida),
            "store": False,
        }
        if sistema:
            kwargs["instructions"] = sistema
        if pedido.esfuerzo:
            kwargs["reasoning"] = {"effort": _ESFUERZO.get(pedido.esfuerzo, "medium")}
        if pedido.buscar:
            web_tool: dict[str, Any] = {"type": "web_search_preview"}
            if pedido.dominios:
                web_tool["filters"] = {"allowed_domains": list(pedido.dominios)}
            kwargs["tools"] = [web_tool]
            if pedido.max_busquedas > 0:
                kwargs["max_tool_calls"] = int(pedido.max_busquedas)
        if pedido.esquema is not None:
            kwargs["text"] = {
                "format": {
                    "type": "json_schema",
                    "name": pedido.herramienta or "respuesta",
                    "schema": asegurar_schema_estricto(pedido.esquema),
                    "strict": True,
                }
            }
        return kwargs

    @staticmethod
    def _extraer_uso_y_fuentes(resp: Any) -> tuple[Uso, dict[str, str]]:
        usage = getattr(resp, "usage", None)
        det = getattr(usage, "input_tokens_details", None) if usage else None
        entrada = int(getattr(usage, "input_tokens", 0) or 0)
        salida = int(getattr(usage, "output_tokens", 0) or 0)
        cacheada = int(getattr(det, "cached_tokens", 0) or 0)

        fuentes: dict[str, str] = {}
        busquedas = 0
        for item in getattr(resp, "output", None) or ():
            tipo = getattr(item, "type", None)
            if tipo == "web_search_call":
                busquedas += 1
                accion = getattr(item, "action", None)
                for src in getattr(accion, "sources", None) or ():
                    url_s = getattr(src, "url", None)
                    if url_s:
                        limpia = sin_seguimiento(str(url_s))
                        if limpia:
                            fuentes[limpia] = str(getattr(src, "title", None) or limpia)
            elif tipo == "message":
                for cont in getattr(item, "content", None) or ():
                    for an in getattr(cont, "annotations", None) or ():
                        url_a = getattr(an, "url", None)
                        if url_a:
                            limpia = sin_seguimiento(str(url_a))
                            if limpia:
                                fuentes[limpia] = str(getattr(an, "title", None) or limpia)
        return Uso(entrada=entrada, salida=salida, entrada_cacheada=cacheada, busquedas=busquedas), fuentes

    @staticmethod
    def _verificar_estado(resp: Any) -> None:
        st = getattr(resp, "status", None)
        if st == "incomplete":
            raise ExcepcionLLM(
                ErrorLLM(tipo=TipoError.SALIDA_INVALIDA, mensaje_publico="La respuesta de OpenAI se cortó por largo.")
            )
        if st == "failed":
            raise ExcepcionLLM(
                ErrorLLM(tipo=TipoError.TRANSITORIO, mensaje_publico="OpenAI reportó fallo al completar la respuesta.")
            )
        for item in getattr(resp, "output", None) or ():
            if getattr(item, "type", None) == "message":
                for cont in getattr(item, "content", None) or ():
                    if getattr(cont, "type", None) == "refusal":
                        raise ExcepcionLLM(
                            ErrorLLM(tipo=TipoError.RECHAZO, mensaje_publico="OpenAI rechazó el pedido.")
                        )

    def generar(self, modelo: str, pedido: PedidoLLM, limite_s: float) -> RespuestaLLM:
        t0 = time.monotonic()
        cliente = self._crear_cliente(limite_s)
        kwargs = self._preparar_parametros(modelo, pedido)
        resp = cliente.responses.create(**kwargs)
        self._verificar_estado(resp)
        uso, fuentes = self._extraer_uso_y_fuentes(resp)
        texto_bruto = str(getattr(resp, "output_text", None) or "")
        if pedido.esquema is not None:
            try:
                datos: dict[str, Any] | None = extraer_json_texto(texto_bruto)
            except ValueError as err:
                raise ExcepcionLLM(ErrorLLM(tipo=TipoError.SALIDA_INVALIDA, mensaje_publico=str(err))) from err
            texto_out: str | None = None
        else:
            datos = None
            texto_out = texto_bruto
        return RespuestaLLM(
            datos=datos,
            texto=texto_out,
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
        kwargs["stream"] = True
        partes: list[str] = []
        resp_final: Any = None
        primer_ms: int | None = None
        for ev in cliente.responses.create(**kwargs):
            tipo = getattr(ev, "type", None)
            if tipo == "response.output_text.delta":
                delta = str(getattr(ev, "delta", "") or "")
                if delta:
                    if primer_ms is None:
                        primer_ms = latencia_desde_ms(t0)
                    partes.append(delta)
                    yield Fragmento(
                        tipo="texto",
                        texto=delta,
                        tokens_salida=max(1, len(delta) // 4),
                        transcurrido_ms=latencia_desde_ms(t0),
                    )
            elif tipo == "response.completed":
                resp_final = getattr(ev, "response", None)

        if resp_final is not None:
            self._verificar_estado(resp_final)
            uso, fuentes = self._extraer_uso_y_fuentes(resp_final)
            texto_bruto = str(getattr(resp_final, "output_text", None) or "".join(partes))
        else:
            uso, fuentes = Uso(salida=max(0, sum(len(p) for p in partes) // 4)), {}
            texto_bruto = "".join(partes)

        if pedido.esquema is not None:
            try:
                datos: dict[str, Any] | None = extraer_json_texto(texto_bruto)
            except ValueError as err:
                raise ExcepcionLLM(ErrorLLM(tipo=TipoError.SALIDA_INVALIDA, mensaje_publico=str(err))) from err
            texto_out: str | None = None
        else:
            datos = None
            texto_out = texto_bruto
        yield RespuestaLLM(
            datos=datos,
            texto=texto_out,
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
                        gratuito=False,
                    )
                )
        return salida

    def probar_conexion(self) -> ResultadoPrueba:
        t0 = time.monotonic()
        modelos = self.listar_modelos()
        return ResultadoPrueba(
            proveedor="openai",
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
