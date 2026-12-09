"""Pruebas unitarias de `ConfigIA`, contratos `modelos_ia`, `ia.json` y migración de `perfil.json`."""

from __future__ import annotations

import json
import tempfile
from decimal import Decimal
from pathlib import Path

import pytest
from inversor.aplicacion.modelos_ia import (
    Estimacion,
    Nivel,
    PedidoLLM,
    RespuestaLLM,
    TipoError,
    TipoTarea,
    Uso,
)
from inversor.config.carga import config as cargar_config
from inversor.config.carga import ia_config, migrar_perfil_ia_si_aplica
from inversor.config.modelos_ia import ConfigIA
from inversor.nucleo import rutas
from pydantic import ValidationError


def test_contratos_ia_rechazan_campos_extra():
    with pytest.raises(ValidationError):
        PedidoLLM(tarea=TipoTarea.REDACTOR, mensajes=[], extra_raro=True)  # type: ignore[call-arg]
    with pytest.raises(ValidationError):
        RespuestaLLM(
            datos=None,
            texto="ok",
            uso=Uso(),
            fuentes={},
            proveedor="claude",
            modelo="m",
            nivel=Nivel.PAGO,
            latencia_ms=10,
            clave_filtrada="nope",  # type: ignore[call-arg]
        )
    with pytest.raises(ValidationError):
        Estimacion(pedidos=1, costo_usd_min=Decimal("0"), segundos_min=1, otro=1)  # type: ignore[call-arg]
    assert TipoError.SOBRECARGA.value == "sobrecarga"


def test_archivo_ejemplo_ia_json_valida_y_sin_valores_inventados():
    crudo = cargar_config("ia")
    modelo = ConfigIA.model_validate(crudo)
    assert set(modelo.proveedores) == {"gemini", "claude", "openai", "openrouter", "local"}
    # Valores no verificados tienen fuente o límites None, nunca inventados
    assert modelo.proveedores["gemini"].modelo_economico is None
    assert modelo.tope_mensual_usd >= Decimal("0")


def test_config_ia_valida_urls_locales_openrouter_y_rutas():
    base = cargar_config("ia")

    mal_local = json.loads(json.dumps(base))
    mal_local["proveedores"]["local"]["url_base"] = "http://192.168.1.25:11434/v1"
    with pytest.raises(ValidationError, match="127.0.0.1"):
        ConfigIA.model_validate(mal_local)

    mal_openrouter = json.loads(json.dumps(base))
    mal_openrouter["proveedores"]["openrouter"]["url_base"] = "http://openrouter.ai/api/v1"
    with pytest.raises(ValidationError, match="https://"):
        ConfigIA.model_validate(mal_openrouter)

    mal_ruta = json.loads(json.dumps(base))
    mal_ruta["rutas"]["redactor"]["destinos"] = [{"proveedor": "openai", "modelo": "economico"}]
    # openai no tiene modelo_economico configurado por defecto
    with pytest.raises(ValidationError, match="modelo_economico"):
        ConfigIA.model_validate(mal_ruta)

    con_clave = json.loads(json.dumps(base))
    con_clave["proveedores"]["claude"]["clave"] = "sk-ant-no-va-aca"
    with pytest.raises(ValidationError):
        ConfigIA.model_validate(con_clave)


def test_migracion_perfil_ia_crea_ia_usuario_y_respaldo(monkeypatch):
    with tempfile.TemporaryDirectory() as tmp:
        datos = Path(tmp) / "datos"
        datos.mkdir()
        monkeypatch.setattr(rutas, "DATOS", datos)

        perfil_usr = {
            "ia": {
                "proveedor": "openai",
                "modelo": "claude-opus-5-5",
                "tope_mensual_usd": 3.5,
                "openai": {"modelo": "gpt-6.2-sol"},
                "gemini": {"modelo": "gemini-4-hydrogen"},
            }
        }
        ruta_perfil = datos / "perfil_usuario.json"
        ruta_perfil.write_text(json.dumps(perfil_usr), encoding="utf-8")

        migrado = migrar_perfil_ia_si_aplica()
        assert migrado is True
        assert (datos / "ia_usuario.json").is_file()
        assert list((datos / "copias").glob("perfil_usuario-antes-ia-*"))

        cfg = ia_config()
        assert cfg.tope_mensual_usd == Decimal("3.5")
        assert cfg.respaldo_general[0] == "openai"
        # Segunda ejecución es idempotente
        assert migrar_perfil_ia_si_aplica() is False
