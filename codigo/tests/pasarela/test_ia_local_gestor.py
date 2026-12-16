"""Pruebas offline de detección GPU/Ollama, catálogo Top 3 gratuito, descarga y rutas `/api/v1/ia/local/*`."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import httpx2
from fastapi.testclient import TestClient
from inversor.adaptadores.base import RepositorioSQLite
from inversor.adaptadores.ia import local_gestor
from inversor.adaptadores.ia.proveedores.local import AdaptadorLocal
from inversor.api.app import crear_app
from inversor.aplicacion.modelos_ia import Mensaje, PedidoLLM, TipoTarea
from inversor.config.modelos_ia import ProveedorConfig
from inversor.nucleo import rutas
from tests import base_de_prueba


def test_detectar_gpu_nvidia_parsea_nvidia_smi_y_fallback_sin_gpu():
    proc_ok = SimpleNamespace(
        returncode=0,
        stdout="NVIDIA GeForce RTX 4070 Ti SUPER, 16376, 610.88\n",
    )
    with (
        mock.patch.object(local_gestor.shutil, "which", return_value="C:\\Windows\\System32\\nvidia-smi.exe"),
        mock.patch.object(local_gestor.subprocess, "run", return_value=proc_ok),
    ):
        gpu = local_gestor.detectar_gpu_nvidia()
    assert gpu["tiene_nvidia"] is True
    assert gpu["nombre"] == "NVIDIA GeForce RTX 4070 Ti SUPER"
    assert gpu["vram_mb"] == 16376
    assert gpu["driver"] == "610.88"
    assert gpu["usar_gpu_recomendado"] is True

    with mock.patch.object(local_gestor.shutil, "which", return_value=None):
        sin = local_gestor.detectar_gpu_nvidia()
    assert sin["tiene_nvidia"] is False
    assert sin["usar_gpu_recomendado"] is False


def test_listar_modelos_en_disco_detecta_manifests_sin_servidor(tmp_path: Path):
    base_dir = tmp_path / ".ollama" / "models"
    (base_dir / "manifests" / "registry.ollama.ai" / "library" / "qwen3").mkdir(parents=True)
    (base_dir / "manifests" / "registry.ollama.ai" / "library" / "qwen3" / "14b").write_text("{}", encoding="utf-8")
    (base_dir / "manifests" / "registry.ollama.ai" / "library" / "gemma3").mkdir(parents=True)
    (base_dir / "manifests" / "registry.ollama.ai" / "library" / "gemma3" / "12b").write_text("{}", encoding="utf-8")

    modelos = local_gestor.listar_modelos_en_disco(base_dir)
    assert modelos == ["gemma3:12b", "qwen3:14b"]


def test_evaluar_actualizacion_local_distingue_top3_y_modelos_viejos():
    # Top 3 ya instalado y seleccionado -> no sugiere cambiar
    sin_upd = local_gestor.evaluar_actualizacion_local("qwen3:14b", ["qwen3:14b"], 16376)
    assert sin_upd["disponible"] is False

    # Modelo viejo instalado -> sugiere actualizar gratis al Top 3 que entra en VRAM
    con_upd = local_gestor.evaluar_actualizacion_local("llama3:8b", ["llama3:8b"], 16376)
    assert con_upd["disponible"] is True
    assert con_upd["modelo_sugerido"] == "qwen3:14b"
    assert "llama3:8b" in (con_upd["motivo"] or "")

    # Si no hay modelos aún -> recomienda pero no marca actualización pendiente
    vacio = local_gestor.evaluar_actualizacion_local(None, [], 16376)
    assert vacio["disponible"] is False
    assert vacio["modelo_sugerido"] == "qwen3:14b"


def test_adaptador_local_pasa_gpu_num_ctx_esquema_y_fallback_400():
    llamadas: list[dict] = []

    class _FakeCompletions:
        def create(self, **kwargs):
            llamadas.append(kwargs)
            if len(llamadas) == 1:
                err = RuntimeError("400 invalid response_format json_schema")
                err.status_code = 400  # type: ignore[attr-defined]
                raise err
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content='{"eje": "AR-MON"}'))],
                usage=SimpleNamespace(prompt_tokens=20, completion_tokens=10),
            )

    cliente_fake = SimpleNamespace(chat=SimpleNamespace(completions=_FakeCompletions()))
    ad_gpu = AdaptadorLocal(usar_gpu=True, contexto_tokens=16384, cliente_fabrica=lambda **_: cliente_fake)
    pedido = PedidoLLM(
        tarea=TipoTarea.LECTOR_NOTICIAS,
        mensajes=[Mensaje(rol="sistema", texto="Lector"), Mensaje(rol="usuario", texto="Texto")],
        esquema={"type": "object", "properties": {"eje": {"type": "string"}}, "required": ["eje"]},
        herramienta="entregar_hechos",
        max_tokens_salida=1500,
    )

    resp = ad_gpu.generar("qwen3:14b", pedido, 20.0)
    assert resp.datos == {"eje": "AR-MON"}
    assert len(llamadas) == 2
    assert llamadas[0]["max_tokens"] >= 8192
    assert llamadas[0]["extra_body"]["options"] == {"num_ctx": 16384, "num_gpu": -1}
    assert llamadas[0]["response_format"]["type"] == "json_schema"
    assert llamadas[1]["response_format"] == {"type": "json_object"}
    assert "Devuelve UNICAMENTE un objeto JSON valido" in llamadas[0]["messages"][0]["content"]

    ad_cpu = AdaptadorLocal(usar_gpu=False, contexto_tokens=8192, cliente_fabrica=lambda **_: cliente_fake)
    params_cpu = ad_cpu._preparar_parametros("gemma3:12b", pedido, usar_json_schema=False)
    assert params_cpu["extra_body"]["options"] == {"num_ctx": 8192, "num_gpu": 0}


def test_gestor_local_preparar_activa_existente_y_descarga_faltante(tmp_path: Path):
    gestor = local_gestor.GestorLocalIA()
    guardados: list[dict] = []
    audits: list[tuple[str, dict]] = []

    cfg = ProveedorConfig(activo=False, nivel="local", url_base="http://127.0.0.1:11434/v1")

    def responder_tags_y_pull(req: httpx2.Request) -> httpx2.Response:
        if req.url.path == "/api/tags":
            return httpx2.Response(200, json={"models": [{"name": "llama3:8b"}]})
        if req.url.path == "/api/pull":
            lineas = [
                json.dumps({"status": "pulling manifest"}),
                json.dumps({"status": "downloading", "completed": 50, "total": 100}),
                json.dumps({"status": "success", "completed": 100, "total": 100}),
            ]
            return httpx2.Response(200, text="\n".join(lineas) + "\n")
        return httpx2.Response(404)

    transport = httpx2.MockTransport(responder_tags_y_pull)
    with (
        mock.patch.object(
            local_gestor,
            "detectar_gpu_nvidia",
            return_value={
                "tiene_nvidia": True,
                "nombre": "RTX 4070",
                "vram_mb": 16376,
                "driver": "610.88",
                "usar_gpu_recomendado": True,
            },
        ),
        mock.patch.object(local_gestor, "buscar_binario_ollama", return_value="C:\\Ollama\\ollama.exe"),
        mock.patch.object(local_gestor, "carpeta_modelos_ollama", return_value=tmp_path / "models"),
    ):
        est = gestor.estado(cfg, transport=transport)
        assert est["ollama_instalado"] is True
        assert est["ollama_corriendo"] is True
        assert len(est["recomendados"]) == 3
        assert est["actualizacion"]["disponible"] is True
        assert est["actualizacion"]["modelo_sugerido"] == "qwen3:14b"

        res_pull = gestor.preparar(
            "qwen3:14b",
            cfg_local=cfg,
            usar_gpu=True,
            contexto_tokens=16384,
            guardar_cb=guardados.append,
            auditar_cb=lambda ev, det: audits.append((ev, det)),
            transport=transport,
            sincrono_para_test=True,
        )
        assert res_pull["descarga"]["estado"] == "listo"
        assert res_pull["descarga"]["porcentaje"] == 100
        assert guardados[-1]["modelo_principal"] == "qwen3:14b"
        assert guardados[-1]["usar_gpu"] is True
        assert guardados[-1]["contexto_tokens"] == 16384
        assert audits[-1][0] == "ia.local_modelo_preparado"


def test_rutas_api_ia_local_estado_y_error_sin_ollama(tmp_path: Path):
    datos_dir = tmp_path / "datos"
    datos_dir.mkdir(parents=True, exist_ok=True)
    bd = datos_dir / "inversor.db"
    base_de_prueba.crear(bd).close()

    ant_datos = rutas.DATOS
    rutas.DATOS = datos_dir
    try:
        app = crear_app(puerto=8765, abrir_repo=lambda: RepositorioSQLite.abrir(bd))
        cliente = TestClient(app, base_url="http://127.0.0.1:8765")
        cab = {
            "Host": "127.0.0.1:8765",
            "Origin": "http://127.0.0.1:8765",
            "Sec-Fetch-Site": "same-origin",
            "X-Inversor": "1",
        }
        assert (
            cliente.post(
                "/api/v1/sesion", json={"k": app.state.inversor.sesion.secreto_inicial}, headers=cab
            ).status_code
            == 204
        )

        with (
            mock.patch.object(
                local_gestor,
                "detectar_gpu_nvidia",
                return_value={
                    "tiene_nvidia": False,
                    "nombre": None,
                    "vram_mb": None,
                    "driver": None,
                    "usar_gpu_recomendado": False,
                },
            ),
            mock.patch.object(local_gestor, "buscar_binario_ollama", return_value=None),
            mock.patch.object(local_gestor, "carpeta_modelos_ollama", return_value=tmp_path / "no_models"),
            mock.patch.object(local_gestor, "consultar_ollama_tags", return_value=(False, [])),
        ):
            r_est = cliente.get("/api/v1/ia/local/estado", headers=cab)
            assert r_est.status_code == 200
            cuerpo = r_est.json()
            assert cuerpo["ollama_instalado"] is False
            assert [m["id"] for m in cuerpo["recomendados"]] == ["qwen3:14b", "gemma3:12b", "deepseek-r1:14b"]

            r_prep = cliente.post(
                "/api/v1/ia/local/preparar",
                json={"modelo": "qwen3:14b", "usar_gpu": True, "contexto_tokens": 16384},
                headers=cab,
            )
            assert r_prep.status_code == 409
            assert r_prep.json()["codigo"] == "proveedor_no_instalado"
            assert "Ollama" in r_prep.json()["title"]
    finally:
        rutas.DATOS = ant_datos
