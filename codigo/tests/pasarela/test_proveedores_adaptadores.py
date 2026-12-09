"""Pruebas unitarias y de contrato de los 5 adaptadores SDK de IA (`15` §2, §10, §15)."""

from __future__ import annotations

import socket
from types import SimpleNamespace
from unittest import mock

import pytest
from inversor.adaptadores.base import RepositorioSQLite
from inversor.adaptadores.ia.pasarela.pasarela import PasarelaUnificada
from inversor.adaptadores.ia.proveedores import (
    AdaptadorClaude,
    AdaptadorGemini,
    AdaptadorLocal,
    AdaptadorOpenAI,
    AdaptadorOpenRouter,
    crear_proveedores_disponibles,
)
from inversor.adaptadores.ia.proveedores.comun import validar_url_https_remota, validar_url_local
from inversor.adaptadores.secretos.almacen_windows import AlmacenCredenciales
from inversor.aplicacion.modelos_ia import (
    Fragmento,
    Mensaje,
    PedidoLLM,
    TipoError,
    TipoTarea,
)
from inversor.config.carga import config as cargar_config
from inversor.config.modelos_ia import ConfigIA


def _pedido(*, esquema: dict | None = None, buscar: bool = False) -> PedidoLLM:
    return PedidoLLM(
        tarea=TipoTarea.ANALISTA_ARGENTINA,
        mensajes=[
            Mensaje(rol="sistema", texto="Sos un analista macro financiero."),
            Mensaje(rol="usuario", texto="Analizá el riesgo país sin inventar cifras."),
        ],
        prefijo_comun=1,
        esquema=esquema,
        herramienta="entregar_informe",
        esfuerzo="alto",
        buscar=buscar,
        dominios=["bcra.gob.ar"],
        max_busquedas=3,
    )


class _ErrorEstadoFake(Exception):
    def __init__(self, status_code: int, message: str, headers: dict[str, str] | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.response = SimpleNamespace(headers=headers or {})


def test_adaptador_gemini_usa_cabecera_sin_query_y_clasifica_cuota():
    llamadas: list[tuple[str, dict]] = []

    class _FakeModels:
        def generate_content(self, **kwargs):
            llamadas.append(("gen", kwargs))
            return SimpleNamespace(
                text='{"resumen": "Todo estable"}',
                parsed={"resumen": "Todo estable"},
                prompt_feedback=None,
                candidates=[
                    SimpleNamespace(
                        finish_reason="STOP",
                        grounding_metadata=SimpleNamespace(
                            web_search_queries=["riesgo pais argentina"],
                            grounding_chunks=[
                                SimpleNamespace(
                                    web=SimpleNamespace(
                                        uri="https://www.bcra.gob.ar/nota?utm_source=gemini&fbclid=1",
                                        title="bcra.gob.ar",
                                    )
                                )
                            ],
                        ),
                    )
                ],
                usage_metadata=SimpleNamespace(
                    prompt_token_count=120,
                    tool_use_prompt_token_count=30,
                    candidates_token_count=40,
                    thoughts_token_count=10,
                    cached_content_token_count=5,
                ),
            )

        def generate_content_stream(self, **kwargs):
            llamadas.append(("stream", kwargs))
            yield SimpleNamespace(text="Hola ", candidates=[], usage_metadata=None, prompt_feedback=None)
            yield SimpleNamespace(
                text="mundo",
                candidates=[SimpleNamespace(finish_reason="STOP", grounding_metadata=None)],
                usage_metadata=SimpleNamespace(prompt_token_count=10, candidates_token_count=5),
                prompt_feedback=None,
            )

        def list(self, **kwargs):
            llamadas.append(("list", kwargs))
            return [
                SimpleNamespace(name="models/gemini-4-hydrogen", display_name="Gemini 4", input_token_limit=1000000)
            ]

    adaptador = AdaptadorGemini(
        "AIzaClaveSecreta9999", cliente_fabrica=lambda **kw: SimpleNamespace(models=_FakeModels())
    )
    resp = adaptador.generar(
        "gemini-4-hydrogen",
        _pedido(esquema={"type": "object", "properties": {"resumen": {"type": "string"}}}, buscar=True),
        30.0,
    )
    assert resp.datos == {"resumen": "Todo estable"}
    assert resp.uso.entrada == 150
    assert resp.uso.salida == 50
    assert resp.uso.busquedas == 1
    assert resp.fuentes == {"https://www.bcra.gob.ar/nota": "bcra.gob.ar"}

    prueba = adaptador.probar_conexion()
    assert prueba.ok is True and prueba.genero is False
    assert prueba.modelos_texto == ["gemini-4-hydrogen"]

    ev = list(adaptador.transmitir("gemini-4-hydrogen", _pedido(), 30.0))
    assert isinstance(ev[0], Fragmento) and ev[-1].texto == "Hola mundo"

    # Error 429 con QuotaFailure -> CUOTA_AGOTADA; sin cuota -> LIMITE_RITMO; secreto oculto
    e_cuota_obj = Exception("Quota exceeded per day AIzaClaveSecreta9999")
    e_cuota_obj.code = 429  # type: ignore[attr-defined]
    e_cuota_obj.details = {"error": "QuotaFailure"}  # type: ignore[attr-defined]
    cl_cuota = adaptador.clasificar_error(e_cuota_obj)
    assert cl_cuota.tipo == TipoError.CUOTA_AGOTADA
    assert "AIzaClaveSecreta9999" not in cl_cuota.mensaje_publico

    e_ritmo = Exception("Resource temporarily rate limited")
    e_ritmo.code = 429  # type: ignore[attr-defined]
    assert adaptador.clasificar_error(e_ritmo).tipo == TipoError.LIMITE_RITMO

    # Verificamos cliente real sin red (`_build_request` usa cabecera x-goog-api-key y nunca ?key=)
    real_client = AdaptadorGemini("AIzaCabecera12345")._crear_cliente(15.0)
    req = real_client._api_client._build_request("get", "models", {})
    assert "key=" not in req.url
    assert req.headers.get("x-goog-api-key") == "AIzaCabecera12345"


def test_adaptador_claude_sin_beta_respaldo_soporta_sesion_ant_y_529():
    capturas: list[dict] = []

    class _FakeStream:
        text_stream = ["Parte A", "Parte B"]

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def get_final_message(self):
            return SimpleNamespace(
                stop_reason="end_turn",
                content=[SimpleNamespace(type="text", text="Parte AParte B", citations=[])],
                usage=SimpleNamespace(input_tokens=20, output_tokens=8, cache_read_input_tokens=0),
            )

    class _FakeMessages:
        def create(self, **kwargs):
            capturas.append(kwargs)
            return SimpleNamespace(
                stop_reason="end_turn",
                content=[
                    SimpleNamespace(type="tool_use", name="entregar_informe", input={"resumen": "OK"}),
                ],
                usage=SimpleNamespace(
                    input_tokens=200,
                    output_tokens=60,
                    cache_read_input_tokens=50,
                    server_tool_use=SimpleNamespace(web_search_requests=2),
                ),
            )

        def stream(self, **kwargs):
            capturas.append(kwargs)
            return _FakeStream()

    class _FakeModels:
        def list(self, **kwargs):
            return SimpleNamespace(data=[SimpleNamespace(id="claude-opus-5-5", display_name="Claude Opus 5.5")])

    adaptador = AdaptadorClaude(
        "tok-ant-sesion-9999",
        origen="sesion_ant",
        cliente_fabrica=lambda **kw: SimpleNamespace(messages=_FakeMessages(), models=_FakeModels()),
    )
    resp = adaptador.generar(
        "claude-opus-5-5",
        _pedido(esquema={"type": "object", "properties": {"resumen": {"type": "string"}}}, buscar=True),
        45.0,
    )
    assert resp.datos == {"resumen": "OK"}
    assert resp.uso.entrada_cacheada == 50
    assert resp.uso.busquedas == 2
    assert "betas" not in capturas[0]  # D-28: sin BETA_RESPALDO
    assert capturas[0]["system"][0]["cache_control"] == {"type": "ephemeral"}

    # Prueba sesión ant -> aviso específico y sin generación
    pr = adaptador.probar_conexion()
    assert pr.ok is True and pr.genero is False
    assert "ant" in (pr.aviso or "").lower()

    # Streaming
    evs = list(adaptador.transmitir("claude-opus-5-5", _pedido(), 45.0))
    assert len(evs) == 3 and evs[-1].texto == "Parte AParte B"

    # Error 529 -> SOBRECARGA + límites de cabeceras
    err_529 = _ErrorEstadoFake(
        529,
        "Overloaded tok-ant-sesion-9999",
        headers={"anthropic-ratelimit-requests-remaining": "0", "retry-after": "12"},
    )
    cl = adaptador.clasificar_error(err_529)
    assert cl.tipo == TipoError.SOBRECARGA
    assert "tok-ant-sesion-9999" not in cl.mensaje_publico
    lim = adaptador.limites_informados(err_529)
    assert lim is not None and lim.pedidos_restantes == 0 and lim.reintentar_en_s == 12.0

    # Cliente real SDK verifica max_retries=0 y auth_token para sesion_ant
    real_ant = AdaptadorClaude("tok-ant-sesion-9999", origen="sesion_ant")._crear_cliente(20.0)
    assert real_ant.max_retries == 0
    assert real_ant.auth_token == "tok-ant-sesion-9999"
    assert real_ant.api_key is None


def test_adaptador_openai_usa_responses_con_store_false_y_strict_schema():
    enviados: list[dict] = []

    class _FakeResponses:
        def create(self, **kwargs):
            enviados.append(kwargs)
            if kwargs.get("stream"):
                return iter(
                    [
                        SimpleNamespace(type="response.output_text.delta", delta="Hola "),
                        SimpleNamespace(
                            type="response.completed",
                            response=SimpleNamespace(
                                status="completed",
                                output=[],
                                output_text="Hola OpenAI",
                                usage=SimpleNamespace(input_tokens=40, output_tokens=15),
                            ),
                        ),
                    ]
                )
            return SimpleNamespace(
                status="completed",
                output=[
                    SimpleNamespace(
                        type="web_search_call",
                        action=SimpleNamespace(
                            sources=[SimpleNamespace(url="https://www.bcra.gob.ar/info?utm_medium=ai", title="BCRA")]
                        ),
                    )
                ],
                output_text='{"ok": true}',
                usage=SimpleNamespace(
                    input_tokens=300,
                    output_tokens=75,
                    input_tokens_details=SimpleNamespace(cached_tokens=100),
                ),
            )

    adaptador = AdaptadorOpenAI(
        "sk-openai-prueba-9999",
        cliente_fabrica=lambda **kw: SimpleNamespace(
            responses=_FakeResponses(),
            models=SimpleNamespace(list=lambda: SimpleNamespace(data=[SimpleNamespace(id="gpt-6.2-sol")])),
        ),
    )
    resp = adaptador.generar(
        "gpt-6.2-sol",
        _pedido(esquema={"type": "object", "properties": {"ok": {"type": "boolean"}}}, buscar=True),
        30.0,
    )
    assert enviados[0]["store"] is False
    assert enviados[0]["text"]["format"]["strict"] is True
    assert enviados[0]["text"]["format"]["schema"]["additionalProperties"] is False
    assert resp.datos == {"ok": True}
    assert resp.fuentes == {"https://www.bcra.gob.ar/info": "BCRA"}

    evs = list(adaptador.transmitir("gpt-6.2-sol", _pedido(), 30.0))
    assert evs[-1].texto == "Hola OpenAI"

    err_quota = _ErrorEstadoFake(429, "You exceeded your current quota (insufficient_quota) sk-openai-prueba-9999")
    assert adaptador.clasificar_error(err_quota).tipo == TipoError.CUOTA_AGOTADA
    assert "sk-openai-prueba-9999" not in adaptador.clasificar_error(err_quota).mensaje_publico

    real_cli = AdaptadorOpenAI("sk-openai-prueba-9999")._crear_cliente(20.0)
    assert real_cli.max_retries == 0


def test_adaptador_openrouter_y_local_seguridad_y_402():
    with pytest.raises(ValueError):
        validar_url_https_remota("http://openrouter.ai/api/v1")
    with pytest.raises(ValueError):
        validar_url_local("http://169.254.169.254/latest/meta-data")
    with pytest.raises(ValueError):
        validar_url_local("https://ejemplo.com/v1")
    with mock.patch(
        "socket.getaddrinfo", return_value=[(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 11434))]
    ):
        with pytest.raises(ValueError):
            validar_url_local("http://localhost:11434/v1")

    or_cli = AdaptadorOpenRouter(
        "sk-or-v1-secreta-9999",
        cliente_fabrica=lambda **kw: SimpleNamespace(
            chat=SimpleNamespace(
                completions=SimpleNamespace(
                    create=lambda **k: SimpleNamespace(
                        choices=[
                            SimpleNamespace(finish_reason="stop", message=SimpleNamespace(content="OK OpenRouter"))
                        ],
                        usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5),
                    )
                )
            ),
            models=SimpleNamespace(
                list=lambda: SimpleNamespace(
                    data=[SimpleNamespace(id="meta/llama-4:free", name="Llama 4", context_length=128000)]
                )
            ),
        ),
    )
    assert or_cli.generar("meta/llama-4:free", _pedido(), 10.0).texto == "OK OpenRouter"
    assert (
        or_cli.clasificar_error(_ErrorEstadoFake(402, "Payment required sk-or-v1-secreta-9999")).tipo
        == TipoError.CUOTA_AGOTADA
    )
    real_or = AdaptadorOpenRouter("sk-or-v1-secreta-9999")._crear_cliente(10.0)
    assert real_or.max_retries == 0
    assert real_or.default_headers.get("X-Title") == "Inversor"

    loc = AdaptadorLocal(
        url_base="http://127.0.0.1:11434/v1",
        cliente_fabrica=lambda **kw: SimpleNamespace(
            chat=SimpleNamespace(
                completions=SimpleNamespace(create=lambda **k: (_ for _ in ()).throw(TimeoutError("conn refused")))
            ),
            models=SimpleNamespace(list=lambda: SimpleNamespace(data=[SimpleNamespace(id="qwen3:8b")])),
        ),
    )
    assert loc.capacidades("qwen3:8b").busqueda_web is False
    assert loc.clasificar_error(TimeoutError("conn refused")).tipo == TipoError.TRANSITORIO
    assert loc._crear_cliente(2.0) is not None


def test_fabrica_reporta_no_instalado_si_falta_sdk(tmp_path):
    cfg = ConfigIA.model_validate(cargar_config("ia"))
    almacen = AlmacenCredenciales(
        backend=SimpleNamespace(
            get_password=lambda s, u: None, set_password=lambda *a: None, delete_password=lambda *a: None
        )
    )
    repo0 = RepositorioSQLite.abrir(tmp_path / "b.db")
    repo0.cerrar()

    with (
        mock.patch.dict("os.environ", {}, clear=True),
        mock.patch.object(almacen, "resolver_clave_ia", return_value=(None, None)),
        mock.patch("inversor.adaptadores.ia.proveedores.fabrica.sdk_instalado", side_effect=lambda p: p != "gemini"),
    ):
        provs, claves, origenes = crear_proveedores_disponibles(cfg, almacen)
    assert "gemini" not in provs
    assert "claude" in provs

    pas = PasarelaUnificada(
        config=cfg,
        proveedores=provs,
        claves=claves,
        origenes_claves=origenes,
        repo_factory=lambda: RepositorioSQLite.abrir(tmp_path / "b.db"),
    )
    estados = {e.proveedor: e for e in pas.estado()}
    assert estados["gemini"].estado == "no_instalado"
