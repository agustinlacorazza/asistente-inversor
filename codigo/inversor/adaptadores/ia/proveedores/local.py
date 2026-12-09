"""Adaptador para servidor local OpenAI-compatible (Ollama, LM Studio, etc.) (`15` §2, `S-10`, `S-17`)."""

from __future__ import annotations

import time
from typing import Any, Callable, Iterator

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
    Uso,
)


class AdaptadorLocal:
    """Adaptador local restringido a loopback (`127.0.0.1`, `::1`, `localhost`) con timeout de 2 s."""

    id = "local"

    def __init__(
        self,
        *,
        url_base: str = "http://127.0.0.1:11434/v1",
        clave: str | None = None,
        timeout_conexion_s: float = 2.0,
        cliente_fabrica: Callable[..., Any] | None = None,
    ) -> None:
        self._url_base = validar_url_local(url_base)
        self._clave = clave
        self._timeout_conexion_s = float(timeout_conexion_s)
        self._cliente_fabrica = cliente_fabrica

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

    def _preparar_parametros(self, modelo: str, pedido: PedidoLLM) -> dict[str, Any]:
        sistema, dialogo = adaptar_mensajes(pedido)
        mensajes = ([{"role": "system", "content": sistema}] if sistema else []) + dialogo
        kwargs: dict[str, Any] = {
            "model": modelo,
            "messages": mensajes,
            "max_tokens": int(pedido.max_tokens_salida),
        }
        if pedido.esquema is not None:
            kwargs["response_format"] = {"type": "json_object"}
        return kwargs

    def generar(self, modelo: str, pedido: PedidoLLM, limite_s: float) -> RespuestaLLM:
        t0 = time.monotonic()
        cliente = self._crear_cliente(limite_s)
        kwargs = self._preparar_parametros(modelo, pedido)
        resp = cliente.chat.completions.create(**kwargs)
        eleccion = (getattr(resp, "choices", None) or [None])[0]
        if eleccion is None:
            raise ExcepcionLLM(
                ErrorLLM(tipo=TipoError.SALIDA_INVALIDA, mensaje_publico="El modelo local devolvió respuesta vacía.")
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
            nivel=Nivel.LOCAL,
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
            razonamiento=False,
            contexto_max_tokens=32_000,
        )

    def clasificar_error(self, error: Exception) -> ErrorLLM:
        return clasificar_excepcion_http_generica(error, secretos=(self._clave,))

    def limites_informados(self, respuesta_cruda: Any) -> LimitesInformados | None:
        return None
