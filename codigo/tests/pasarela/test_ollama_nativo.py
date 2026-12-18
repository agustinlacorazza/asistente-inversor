"""Camino nativo de Ollama (`/api/chat`): contexto real, tope de repetición y reintento local."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx2
import pytest
from inversor.adaptadores.base import RepositorioSQLite
from inversor.adaptadores.ia.pasarela.pasarela import PasarelaUnificada
from inversor.adaptadores.ia.proveedores.local import AdaptadorLocal
from inversor.adaptadores.ia.proveedores.simulado import ProveedorSimulado
from inversor.aplicacion.modelos_ia import ErrorIA, ErrorLLM, Mensaje, PedidoLLM, TipoError, TipoTarea
from inversor.config.carga import config as cargar_config
from inversor.config.modelos_ia import ConfigIA

ESQUEMA = {
    "type": "object",
    "properties": {"que_vigilar": {"type": "array", "items": {"type": "string"}}},
    "required": ["que_vigilar"],
}


def _pedido() -> PedidoLLM:
    return PedidoLLM(
        tarea=TipoTarea.REDACTOR,
        mensajes=[Mensaje(rol="sistema", texto="Redactor"), Mensaje(rol="usuario", texto="Datos")],
        esquema=ESQUEMA,
        herramienta="redactar_vigilar",
        max_tokens_salida=1500,
    )


def _ollama(pedidos: list[dict[str, Any]], *, es_ollama: bool = True, fallo: int | None = None) -> httpx2.MockTransport:
    def responder(req: httpx2.Request) -> httpx2.Response:
        if req.url.path == "/api/version":
            return httpx2.Response(200, json={"version": "0.40.0"}) if es_ollama else httpx2.Response(404)
        assert req.url.path == "/api/chat"
        cuerpo = json.loads(req.content)
        pedidos.append(cuerpo)
        if fallo is not None:
            return httpx2.Response(fallo, json={"error": "modelo inexistente"})
        return httpx2.Response(
            200,
            json={
                "message": {"role": "assistant", "content": '{"que_vigilar": ["inflación"]}'},
                "done_reason": "stop",
                "prompt_eval_count": 6000,
                "eval_count": 40,
            },
        )

    return httpx2.MockTransport(responder)


def test_ollama_usa_api_nativa_con_contexto_y_topes() -> None:
    pedidos: list[dict[str, Any]] = []
    ad = AdaptadorLocal(contexto_tokens=16384, usar_gpu=True, transporte=_ollama(pedidos))

    resp = ad.generar("qwen3:14b", _pedido(), 30.0)

    assert resp.datos == {"que_vigilar": ["inflación"]}
    assert (resp.uso.entrada, resp.uso.salida) == (6000, 40)
    cuerpo = pedidos[0]
    assert cuerpo["options"]["num_ctx"] == 16384
    assert cuerpo["options"]["num_gpu"] == -1
    assert cuerpo["options"]["num_predict"] == 8192
    assert cuerpo["options"]["repeat_penalty"] > 1.0
    assert cuerpo["think"] is False
    assert cuerpo["stream"] is False
    assert cuerpo["format"]["properties"]["que_vigilar"]["maxItems"] == 40
    assert "maxItems" not in ESQUEMA["properties"]["que_vigilar"]


def test_error_http_de_ollama_se_clasifica() -> None:
    ad = AdaptadorLocal(transporte=_ollama([], fallo=404))
    try:
        ad.generar("no-existe", _pedido(), 30.0)
    except Exception as exc:
        assert ad.clasificar_error(exc).tipo == TipoError.PEDIDO
    else:
        raise AssertionError("debía fallar")


def test_servidor_que_no_es_ollama_sigue_por_openai() -> None:
    ad = AdaptadorLocal(transporte=_ollama([], es_ollama=False))
    assert ad._es_ollama() is False
    assert type(ad._cliente_para_chat(5.0)).__name__ == "OpenAI"


def _pasarela_local(tmp_path: Path, respuestas: list[ErrorLLM]) -> tuple[PasarelaUnificada, ProveedorSimulado]:
    bd = tmp_path / "inversor.db"
    RepositorioSQLite.abrir(bd).cerrar()
    crudo = cargar_config("ia")
    crudo["proveedores"]["local"]["activo"] = True
    crudo["proveedores"]["local"]["modelo_principal"] = "qwen3:14b"
    crudo["respaldo_general"] = ["local"]
    for ruta in crudo["rutas"].values():
        ruta["destinos"] = [{"proveedor": "local", "modelo": "principal"}]
        ruta["requiere"] = []
    local = ProveedorSimulado("local", datos_ok={"que_vigilar": ["dólar"]}, respuestas=list(respuestas))
    pasarela = PasarelaUnificada(
        config=ConfigIA.model_validate(crudo),
        proveedores={"local": local},
        claves={},
        repo_factory=lambda: RepositorioSQLite.abrir(bd),
    )
    return pasarela, local


_INVALIDA = ErrorLLM(tipo=TipoError.SALIDA_INVALIDA, mensaje_publico="JSON inválido")
_CORTE = ErrorLLM(tipo=TipoError.TRANSITORIO, mensaje_publico="Error de conexión o tiempo de espera agotado.")


def test_corte_despues_de_respuesta_invalida_se_reintenta(tmp_path: Path) -> None:
    pasarela, local = _pasarela_local(tmp_path, [_INVALIDA, _CORTE])

    resp = pasarela.generar(_pedido())

    assert resp.datos == {"que_vigilar": ["dólar"]}
    assert len(local.llamadas) == 3


def test_ollama_apagado_falla_enseguida(tmp_path: Path) -> None:
    pasarela, local = _pasarela_local(tmp_path, [_CORTE, _CORTE])

    with pytest.raises(ErrorIA):
        pasarela.generar(_pedido())

    assert len(local.llamadas) == 1
