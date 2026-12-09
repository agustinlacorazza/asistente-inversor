"""Adaptador para OpenRouter mediante SDK `openai` con base_url HTTPS y sin datos personales (`15` §2)."""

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
    validar_url_https_remota,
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


class AdaptadorOpenRouter:
    """Adaptador OpenRouter (`openai.OpenAI` contra OpenRouter API, `X-Title: Inversor`)."""

    id = "openrouter"

    def __init__(
        self,
        clave: str,
        *,
        nivel: Nivel = Nivel.GRATUITO,
        base_url: str = "https://openrouter.ai/api/v1",
        cliente_fabrica: Callable[..., Any] | None = None,
    ) -> None:
        self._clave = str(clave)
        self._nivel = nivel
        self._base_url = validar_url_https_remota(base_url)
        self._cliente_fabrica = cliente_fabrica

    def _crear_cliente(self, limite_s: float) -> Any:
        if self._cliente_fabrica is not None:
            return self._cliente_fabrica(clave=self._clave, limite_s=limite_s, base_url=self._base_url)
        import openai

        return openai.OpenAI(
            api_key=self._clave,
            base_url=self._base_url,
            max_retries=0,
            timeout=float(limite_s),
            default_headers={"X-Title": "Inversor"},
        )

    def _preparar_parametros(self, modelo: str, pedido: PedidoLLM) -> dict[str, Any]:
        sistema, dialogo = adaptar_mensajes(pedido)
        mensajes = ([{"role": "system", "content": sistema}] if sistema else []) + dialogo
        kwargs: dict[str, Any] = {
            "model": modelo,
            "messages": mensajes,
            "max_tokens": int(pedido.max_tokens_salida),
        }
        if pedido.esquema is not None:
            kwargs["response_format"] = {
                "type": "json_schema",
                "json_schema": {
                    "name": pedido.herramienta or "respuesta",
                    "schema": asegurar_schema_estricto(pedido.esquema),
                    "strict": True,
                },
            }
        return kwargs

    def generar(self, modelo: str, pedido: PedidoLLM, limite_s: float) -> RespuestaLLM:
        t0 = time.monotonic()
        cliente = self._crear_cliente(limite_s)
        kwargs = self._preparar_parametros(modelo, pedido)
        resp = cliente.chat.completions.create(**kwargs)
        eleccion = (getattr(resp, "choices", None) or [None])[0]
        if eleccion is None:
            raise ExcepcionLLM(
                ErrorLLM(tipo=TipoError.SALIDA_INVALIDA, mensaje_publico="OpenRouter devolvió respuesta vacía.")
            )
        if getattr(eleccion, "finish_reason", None) == "length":
            raise ExcepcionLLM(
                ErrorLLM(
                    tipo=TipoError.SALIDA_INVALIDA,
                    mensaje_publico="La respuesta de OpenRouter se cortó por largo.",
                )
            )
        msg = getattr(eleccion, "message", None)
        texto_bruto = str(getattr(msg, "content", None) or "")
        usage = getattr(resp, "usage", None)
        uso = Uso(
            entrada=int(getattr(usage, "prompt_tokens", 0) or 0),
            salida=int(getattr(usage, "completion_tokens", 0) or 0),
        )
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
            fuentes={},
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
        primer_ms: int | None = None
        uso = Uso()
        for chunk in cliente.chat.completions.create(**kwargs):
            um = getattr(chunk, "usage", None)
            if um is not None:
                uso = Uso(
                    entrada=int(getattr(um, "prompt_tokens", 0) or 0),
                    salida=int(getattr(um, "completion_tokens", 0) or 0),
                )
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
            uso=uso,
            fuentes={},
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
                        nombre=str(getattr(m, "name", None) or mid),
                        contexto_max_tokens=getattr(m, "context_length", None),
                        capacidades=self.capacidades(str(mid)),
                        gratuito=str(mid).endswith(":free"),
                    )
                )
        return salida

    def probar_conexion(self) -> ResultadoPrueba:
        t0 = time.monotonic()
        modelos = self.listar_modelos()
        return ResultadoPrueba(
            proveedor="openrouter",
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
            razonamiento=False,
            contexto_max_tokens=128_000,
        )

    def clasificar_error(self, error: Exception) -> ErrorLLM:
        return clasificar_excepcion_http_generica(error, secretos=(self._clave,), es_openrouter=True)

    def limites_informados(self, respuesta_cruda: Any) -> LimitesInformados | None:
        resp = getattr(respuesta_cruda, "response", respuesta_cruda)
        hdrs = getattr(resp, "headers", None)
        if not hdrs:
            return None
        return parsear_limites_cabeceras(dict(hdrs))
