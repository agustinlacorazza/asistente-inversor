"""Adaptador oficial para Google Gemini mediante `google-genai` (`15` §2 y `09` §11)."""

from __future__ import annotations

import json
import time
from typing import Any, Callable, Iterator

from inversor.adaptadores.ia.pasarela.errores import clasificar_http
from inversor.adaptadores.ia.proveedores.comun import (
    adaptar_mensajes,
    extraer_json_texto,
    latencia_desde_ms,
    sanear_mensaje_error,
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

_ESFUERZO_A_NIVEL = {"bajo": "LOW", "medio": "MEDIUM", "alto": "HIGH"}


class AdaptadorGemini:
    """Adaptador Gemini usando `google.genai.Client` con cabecera `x-goog-api-key` y sin reintentos SDK."""

    id = "gemini"

    def __init__(
        self,
        clave: str,
        *,
        nivel: Nivel = Nivel.GRATUITO,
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
        from google import genai
        from google.genai import types

        http_opts = types.HttpOptions(
            headers={"x-goog-api-key": self._clave},
            timeout=max(1000, int(limite_s * 1000)),
            retry_options=types.HttpRetryOptions(attempts=1),
            base_url=self._base_url,
        )
        # Pasar clave solo en cabecera `x-goog-api-key`, nunca en URL `?key=` (S-11)
        return genai.Client(api_key=self._clave, http_options=http_opts)

    def _construir_config(self, modelo: str, pedido: PedidoLLM, sistema: str | None) -> Any:
        from google.genai import types

        tools: list[Any] = []
        if pedido.buscar:
            tools.append(types.Tool(google_search=types.GoogleSearch()))

        sistema_final = sistema
        kwargs: dict[str, Any] = {
            "max_output_tokens": int(pedido.max_tokens_salida),
        }
        if tools:
            kwargs["tools"] = tools
        if pedido.esquema is not None:
            if pedido.buscar:
                # GoogleSearch y response_mime_type JSON son mutuamente excluyentes en Gemini API (400).
                instruccion_json = (
                    "\n\nDevuelve UNICAMENTE un objeto JSON valido (sin texto adicional ni bloques markdown) "
                    f"que cumpla exactamente con este esquema JSON:\n{json.dumps(pedido.esquema, ensure_ascii=False)}"
                )
                sistema_final = f"{sistema_final or ''}{instruccion_json}".strip()
            else:
                kwargs["response_mime_type"] = "application/json"
                kwargs["response_json_schema"] = pedido.esquema
        if sistema_final is not None:
            kwargs["system_instruction"] = sistema_final
        mod_low = str(modelo or "").lower()
        if hasattr(types, "ThinkingConfig") and mod_low.startswith(("gemini-3", "gemini-4")):
            nivel_pens = _ESFUERZO_A_NIVEL.get(pedido.esfuerzo, "MEDIUM")
            try:
                kwargs["thinking_config"] = types.ThinkingConfig(thinking_level=nivel_pens)
            except Exception:
                pass
        return types.GenerateContentConfig(**kwargs)

    @staticmethod
    def _a_contenidos(dialogo: list[dict[str, str]]) -> list[dict[str, Any]]:
        contenidos: list[dict[str, Any]] = []
        for msg in dialogo:
            rol = "model" if msg["role"] == "assistant" else "user"
            contenidos.append({"role": rol, "parts": [{"text": msg["content"]}]})
        return contenidos

    @staticmethod
    def _extraer_uso_y_fuentes(resp: Any) -> tuple[Uso, dict[str, str]]:
        um = getattr(resp, "usage_metadata", None)
        entrada = int(getattr(um, "prompt_token_count", 0) or 0) + int(
            getattr(um, "tool_use_prompt_token_count", 0) or 0
        )
        salida = int(getattr(um, "candidates_token_count", 0) or 0) + int(getattr(um, "thoughts_token_count", 0) or 0)
        cacheada = int(getattr(um, "cached_content_token_count", 0) or 0)

        fuentes: dict[str, str] = {}
        busquedas = 0
        cands = getattr(resp, "candidates", None) or ()
        for cand in cands:
            gm = getattr(cand, "grounding_metadata", None)
            if not gm:
                continue
            qs = getattr(gm, "web_search_queries", None) or ()
            busquedas += len(qs)
            for chunk in getattr(gm, "grounding_chunks", None) or ():
                web = getattr(chunk, "web", None)
                if web and getattr(web, "uri", None):
                    url_limpia = sin_seguimiento(str(web.uri))
                    if url_limpia:
                        fuentes[url_limpia] = str(getattr(web, "title", "") or url_limpia)
        uso = Uso(entrada=entrada, salida=salida, entrada_cacheada=cacheada, busquedas=busquedas)
        return uso, fuentes

    @staticmethod
    def _verificar_motivo_corte(resp: Any) -> None:
        pf = getattr(resp, "prompt_feedback", None)
        if pf and getattr(pf, "block_reason", None):
            raise ErrorLLM(
                tipo=TipoError.RECHAZO,
                http_estado=None,
                mensaje_publico=f"Gemini bloqueó el pedido ({pf.block_reason}).",
            )
        for cand in getattr(resp, "candidates", None) or ():
            fr = str(getattr(cand, "finish_reason", "") or "").upper()
            if "SAFETY" in fr or "RECITATION" in fr:
                raise ErrorLLM(
                    tipo=TipoError.RECHAZO,
                    http_estado=None,
                    mensaje_publico=f"Gemini rechazó la respuesta ({fr}).",
                )
            if "MAX_TOKENS" in fr:
                raise ErrorLLM(
                    tipo=TipoError.SALIDA_INVALIDA,
                    http_estado=None,
                    mensaje_publico="La respuesta de Gemini se cortó por largo.",
                )

    def generar(self, modelo: str, pedido: PedidoLLM, limite_s: float) -> RespuestaLLM:
        t0 = time.monotonic()
        cliente = self._crear_cliente(limite_s)
        sistema, dialogo = adaptar_mensajes(pedido)
        cfg = self._construir_config(modelo, pedido, sistema)
        resp = cliente.models.generate_content(
            model=modelo,
            contents=self._a_contenidos(dialogo),
            config=cfg,
        )
        self._verificar_motivo_corte(resp)
        uso, fuentes = self._extraer_uso_y_fuentes(resp)
        texto_bruto = getattr(resp, "text", None) or ""
        if pedido.esquema is not None:
            parsed = getattr(resp, "parsed", None)
            if isinstance(parsed, dict):
                datos = parsed
            else:
                try:
                    datos = extraer_json_texto(texto_bruto)
                except ValueError as err:
                    raise ErrorLLM(tipo=TipoError.SALIDA_INVALIDA, mensaje_publico=str(err)) from err
            texto_out = None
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
        sistema, dialogo = adaptar_mensajes(pedido)
        cfg = self._construir_config(modelo, pedido, sistema)
        partes: list[str] = []
        ultimo_chunk: Any = None
        primer_ms: int | None = None
        for chunk in cliente.models.generate_content_stream(
            model=modelo,
            contents=self._a_contenidos(dialogo),
            config=cfg,
        ):
            ultimo_chunk = chunk
            txt = getattr(chunk, "text", None) or ""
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
        if ultimo_chunk is not None:
            self._verificar_motivo_corte(ultimo_chunk)
        texto_total = "".join(partes)
        uso, fuentes = self._extraer_uso_y_fuentes(ultimo_chunk) if ultimo_chunk else (Uso(), {})
        if pedido.esquema is not None:
            try:
                datos: dict[str, Any] | None = extraer_json_texto(texto_total)
            except ValueError as err:
                raise ErrorLLM(tipo=TipoError.SALIDA_INVALIDA, mensaje_publico=str(err)) from err
            texto_out: str | None = None
        else:
            datos = None
            texto_out = texto_total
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
        generativos: list[ModeloDisponible] = []
        todos: list[ModeloDisponible] = []
        for m in cliente.models.list(config={"page_size": 100}):
            nombre = str(getattr(m, "name", "") or "").removeprefix("models/")
            if not nombre:
                continue
            acciones = getattr(m, "supported_actions", None)
            if acciones is not None and "generateContent" not in acciones:
                continue
            item = ModeloDisponible(
                id=nombre,
                nombre=str(getattr(m, "display_name", None) or nombre),
                contexto_max_tokens=getattr(m, "input_token_limit", None),
                capacidades=self.capacidades(nombre),
                gratuito=self._nivel == Nivel.GRATUITO,
            )
            todos.append(item)
            low = nombre.lower()
            if not any(x in low for x in ("embedding", "imagen", "veo", "tts", "audio", "aqa")):
                generativos.append(item)
        elegibles = generativos or todos
        prioridad = ("gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash", "gemini-2.5-flash-lite")

        def _clave_orden(mod: ModeloDisponible) -> tuple[int, str]:
            low = mod.id.lower()
            for idx, pref in enumerate(prioridad):
                if low == pref:
                    return (idx, low)
            for idx, pref in enumerate(prioridad):
                if low.startswith(pref):
                    return (len(prioridad) + idx, low)
            return (len(prioridad) * 2 + (1 if low.endswith("-latest") else 0), low)

        return sorted(elegibles, key=_clave_orden)

    def probar_conexion(self) -> ResultadoPrueba:
        t0 = time.monotonic()
        modelos = self.listar_modelos()
        return ResultadoPrueba(
            proveedor="gemini",
            ok=True,
            estado="listo",
            modelos_texto=[m.id for m in modelos[:30]],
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
            contexto_max_tokens=1_000_000,
        )

    def clasificar_error(self, error: Exception) -> ErrorLLM:
        if isinstance(error, ErrorLLM):
            return error
        status = getattr(error, "code", None)
        msg = sanear_mensaje_error(str(error), self._clave)
        details = getattr(error, "details", None)
        retry_after_s: float | None = None
        es_cuota_diaria = False
        if isinstance(details, dict):
            texto_det = str(details).lower()
            if "quotafailure" in texto_det or "per_day" in texto_det or "per day" in texto_det:
                es_cuota_diaria = True
        low = msg.lower()
        if "quota" in low or "exhausted" in low or "per day" in low:
            es_cuota_diaria = True
        if isinstance(status, int):
            if status == 429 and es_cuota_diaria:
                return ErrorLLM(tipo=TipoError.CUOTA_AGOTADA, http_estado=429, mensaje_publico=msg)
            return clasificar_http(status, msg, retry_after_s=retry_after_s)
        return ErrorLLM(tipo=TipoError.TRANSITORIO, mensaje_publico=msg or "Error de Gemini.")

    def limites_informados(self, respuesta_cruda: Any) -> LimitesInformados | None:
        return None
