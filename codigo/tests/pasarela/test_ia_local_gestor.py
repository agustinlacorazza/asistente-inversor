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


def test_clasificar_perfil_hardware_gpu_y_notebook_cpu():
    p_alta, _etq1, ctx1, cat1 = local_gestor.clasificar_perfil_hardware(
        {"tiene_nvidia": True, "vram_mb": 16376},
        {"ram_total_gb": 32.0, "cpu_nucleos": 16},
    )
    assert p_alta == "gpu_alta"
    assert ctx1 == 16384
    assert [m.id for m in cat1] == ["qwen3:14b", "gemma3:12b", "deepseek-r1:14b"]

    p_med, _etq2, ctx2, cat2 = local_gestor.clasificar_perfil_hardware(
        {"tiene_nvidia": True, "vram_mb": 8192},
        {"ram_total_gb": 16.0, "cpu_nucleos": 12},
    )
    assert p_med == "gpu_media"
    assert ctx2 == 12288
    assert [m.id for m in cat2] == ["qwen3:8b", "gemma3:4b", "deepseek-r1:8b"]

    # Notebook i7 + 16 GB RAM sin GPU dedicada -> modo CPU liviano automático
    p_cpu, etq3, ctx3, cat3 = local_gestor.clasificar_perfil_hardware(
        {"tiene_nvidia": False, "vram_mb": None},
        {"ram_total_gb": 16.0, "cpu_nucleos": 12},
    )
    assert p_cpu == "cpu_estandar"
    assert "CPU" in etq3 and "16 GB RAM" in etq3
    assert ctx3 == 8192
    assert [m.id for m in cat3] == ["qwen3:8b", "gemma3:4b", "qwen3:4b"]


def test_gestor_local_autoinstala_ollama_y_descarga_en_notebook_cpu(tmp_path: Path):
    gestor = local_gestor.GestorLocalIA()
    guardados: list[dict] = []
    audits: list[tuple[str, dict]] = []
    instalado = {"listo": False}
    cfg = ProveedorConfig(activo=False, nivel="local", url_base="http://127.0.0.1:11434/v1")

    def responder_ollama(req: httpx2.Request) -> httpx2.Response:
        if not instalado["listo"]:
            raise httpx2.ConnectError("not running")
        if req.url.path == "/api/tags":
            return httpx2.Response(200, json={"models": []})
        if req.url.path == "/api/pull":
            lineas = [
                json.dumps({"status": "pulling manifest"}),
                json.dumps({"status": "downloading", "completed": 50, "total": 100}),
                json.dumps({"status": "success", "completed": 100, "total": 100}),
            ]
            return httpx2.Response(200, text="\n".join(lineas) + "\n")
        return httpx2.Response(404)

    def responder_setup(_req: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(
            200,
            content=b"MZ\x90\x00instalador-simulado",
            headers={"content-length": "22"},
        )

    transport = httpx2.MockTransport(responder_ollama)
    transport_setup = httpx2.MockTransport(responder_setup)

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
        mock.patch.object(
            local_gestor,
            "detectar_equipo",
            return_value={"ram_total_gb": 16.0, "cpu_nucleos": 12},
        ),
        mock.patch.object(
            local_gestor,
            "buscar_binario_ollama",
            side_effect=lambda: "C:\\Ollama\\ollama.exe" if instalado["listo"] else None,
        ),
        mock.patch.object(local_gestor, "carpeta_modelos_ollama", return_value=tmp_path / "models"),
        mock.patch.object(
            local_gestor,
            "asegurar_servidor_ollama",
            return_value=(True, "C:\\Ollama\\ollama.exe"),
        ),
    ):
        res = gestor.preparar(
            "qwen3:8b",
            cfg_local=cfg,
            usar_gpu=True,
            contexto_tokens=None,
            instalar_ollama_auto=True,
            guardar_cb=guardados.append,
            auditar_cb=lambda ev, det: audits.append((ev, det)),
            transport=transport,
            transport_descarga=transport_setup,
            instalador_fn=lambda ruta: instalado.__setitem__("listo", ruta.read_bytes().startswith(b"MZ")),
            sincrono_para_test=True,
        )
        assert instalado["listo"] is True
        assert res["perfil_hardware"] == "cpu_estandar"
        assert res["descarga"]["estado"] == "listo"
        assert res["descarga"]["etapa"] == "listo"
        assert res["descarga"]["paso_actual"] == 4
        assert res["descarga"]["pasos_totales"] == 4
        assert res["descarga"]["porcentaje"] == 100
        assert guardados[-1]["modelo_principal"] == "qwen3:8b"
        assert guardados[-1]["usar_gpu"] is False
        assert guardados[-1]["contexto_tokens"] == 8192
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
            mock.patch.object(
                local_gestor,
                "detectar_equipo",
                return_value={"ram_total_gb": 16.0, "cpu_nucleos": 8},
            ),
            mock.patch.object(local_gestor, "buscar_binario_ollama", return_value=None),
            mock.patch.object(local_gestor, "carpeta_modelos_ollama", return_value=tmp_path / "no_models"),
            mock.patch.object(local_gestor, "consultar_ollama_tags", return_value=(False, [])),
        ):
            r_est = cliente.get("/api/v1/ia/local/estado", headers=cab)
            assert r_est.status_code == 200
            cuerpo = r_est.json()
            assert cuerpo["ollama_instalado"] is False
            assert cuerpo["perfil_hardware"] == "cpu_estandar"
            assert cuerpo["contexto_recomendado"] == 8192
            assert [m["id"] for m in cuerpo["recomendados"]] == ["qwen3:8b", "gemma3:4b", "qwen3:4b"]
            assert len(cuerpo["catalogo_completo"]) >= 6

            r_prep = cliente.post(
                "/api/v1/ia/local/preparar",
                json={"modelo": "qwen3:8b", "usar_gpu": False, "contexto_tokens": 8192, "instalar_ollama_auto": False},
                headers=cab,
            )
            assert r_prep.status_code == 409
            assert r_prep.json()["codigo"] == "proveedor_no_instalado"
            assert "Ollama" in r_prep.json()["title"]
    finally:
        rutas.DATOS = ant_datos


def test_aislamiento_estricto_local_no_deriva_a_gemini_si_ollama_falla(tmp_path: Path):
    import pytest
    from inversor.adaptadores.ia.proveedores.comun import ExcepcionLLM
    from inversor.api import dependencias as deps
    from inversor.aplicacion.modelos_ia import ErrorIA, ErrorLLM, TipoError
    from inversor.config.carga import config as cargar_cfg
    from inversor.config.modelos_ia import ConfigIA

    datos_dir = tmp_path / "datos"
    datos_dir.mkdir(parents=True, exist_ok=True)
    bd = datos_dir / "inversor.db"
    base_de_prueba.crear(bd).close()

    cfg_base = ConfigIA.model_validate(cargar_cfg("ia"))
    cfg_base.proveedores["gemini"].activo = True
    cfg_base.proveedores["local"].activo = True
    cfg_base.proveedores["local"].modelo_principal = "qwen3:8b"

    llamadas_prov: list[str] = []

    class _LocalRoto:
        id = "local"

        def generar(self, modelo, pedido, limite_s):
            llamadas_prov.append(f"local:{modelo}")
            raise ExcepcionLLM(
                ErrorLLM(
                    tipo=TipoError.TRANSITORIO, http_estado=None, mensaje_publico="Connection refused 127.0.0.1:11434"
                )
            )

        def capacidades(self, _modelo):
            return SimpleNamespace(busqueda_web=False, salida_estructurada=True, transmision=True)

        def clasificar_error(self, exc):
            return exc.error

        def limites_informados(self, _exc):
            return None

    class _GeminiEspia:
        id = "gemini"

        def generar(self, modelo, pedido, limite_s):
            llamadas_prov.append(f"gemini:{modelo}")
            raise AssertionError("NUNCA debe caer automáticamente a Gemini si la persona eligió Local")

        def capacidades(self, _modelo):
            return SimpleNamespace(busqueda_web=True, salida_estructurada=True, transmision=True)

        def clasificar_error(self, exc):
            return ErrorLLM(tipo=TipoError.PEDIDO, mensaje_publico=str(exc))

        def limites_informados(self, _exc):
            return None

    class _AlmacenFake:
        def resolver_clave_ia(self, prov):
            return ("AIzaFakeKeyParaProbarAislamiento", "almacen") if prov == "gemini" else (None, None)

    ant_datos = rutas.DATOS
    rutas.DATOS = datos_dir
    try:
        with (
            mock.patch.object(deps, "cargar_ia_config", return_value=cfg_base),
            mock.patch.object(deps, "almacen_credenciales", return_value=_AlmacenFake()),
            mock.patch.object(deps, "abrir_repositorio", side_effect=lambda: RepositorioSQLite.abrir(bd)),
            mock.patch.object(deps.GESTOR_LOCAL, "asegurar_modelo_para_corrida", return_value="qwen3:8b"),
            mock.patch(
                "inversor.adaptadores.ia.proveedores.fabrica.crear_proveedores_disponibles",
                return_value=(
                    {"local": _LocalRoto(), "gemini": _GeminiEspia()},
                    {"gemini": "AIzaFakeKeyParaProbarAislamiento"},
                    {"gemini": "almacen"},
                ),
            ),
        ):
            pas = deps.crear_pasarela_ia(proveedor="local")
            assert pas._config.respaldo_general == ["local"]
            assert pas._config.max_espera_turno_s >= 600.0
            for ruta in pas._config.rutas.values():
                assert [d.proveedor for d in ruta.destinos] == ["local"]
                assert "busqueda_web" not in ruta.requiere

            pedido_analista = PedidoLLM(
                tarea=TipoTarea.ANALISTA_ARGENTINA,
                mensajes=[Mensaje(rol="sistema", texto="Analista"), Mensaje(rol="usuario", texto="Macro")],
                esquema={
                    "type": "object",
                    "properties": {"ultimo_mes": {"type": "string"}},
                    "required": ["ultimo_mes"],
                },
                herramienta="entregar_informe",
                buscar=True,
                plazo_s=5.0,
            )
            with pytest.raises(ErrorIA):
                pas.generar(pedido_analista)

            assert all(x.startswith("local:") for x in llamadas_prov)
            assert not any(x.startswith("gemini:") for x in llamadas_prov)
    finally:
        rutas.DATOS = ant_datos


def test_extraer_json_texto_limpia_think_con_marcas_doble_llave_y_fallback_local():
    from inversor.adaptadores.ia.proveedores.comun import extraer_json_texto

    crudo = (
        "<think>\nVoy a analizar {{ar.riesgo.valor}} y {{letra.S0001.tem}} paso a paso.\n"
        "Cuidado con no inventar cifras.\n</think>\n"
        "Aquí va el resultado:\n```json\n"
        '{"ultimo_mes": "Inflación en {{ar.inflacion_mensual.valor}}", "claves": ["Con {{letra.S0001.tem}}"]}\n'
        "```"
    )
    obj = extraer_json_texto(crudo)
    assert obj["ultimo_mes"] == "Inflación en {{ar.inflacion_mensual.valor}}"
    assert obj["claves"] == ["Con {{letra.S0001.tem}}"]

    intentos: list[dict] = []

    class _FakeOllamaCompat:
        def create(self, **kwargs):
            intentos.append(kwargs)
            if len(intentos) == 1:
                err = RuntimeError("500 internal error compiling json_schema grammar")
                err.status_code = 500  # type: ignore[attr-defined]
                raise err
            if len(intentos) == 2:
                err2 = RuntimeError("400 invalid response_format json_object")
                err2.status_code = 400  # type: ignore[attr-defined]
                raise err2
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        finish_reason="stop",
                        message=SimpleNamespace(content='{"eje": "AR-MON"}', reasoning=None),
                    )
                ],
                usage=SimpleNamespace(prompt_tokens=30, completion_tokens=15),
            )

    ad = AdaptadorLocal(
        usar_gpu=True,
        contexto_tokens=16384,
        cliente_fabrica=lambda **_: SimpleNamespace(chat=SimpleNamespace(completions=_FakeOllamaCompat())),
    )
    pedido = PedidoLLM(
        tarea=TipoTarea.ANALISTA_ARGENTINA,
        mensajes=[Mensaje(rol="sistema", texto="Analista"), Mensaje(rol="usuario", texto="Macro")],
        esquema={"type": "object", "properties": {"eje": {"type": "string"}}, "required": ["eje"]},
        herramienta="entregar_informe",
    )
    resp = ad.generar("qwen3:14b", pedido, 30.0)
    assert resp.datos == {"eje": "AR-MON"}
    assert len(intentos) == 3
    assert intentos[0]["temperature"] == 0.3
    assert intentos[0]["extra_body"]["keep_alive"] == "10m"
    assert intentos[0]["extra_body"]["think"] is False
    assert intentos[0]["response_format"]["type"] == "json_schema"
    assert intentos[1]["response_format"] == {"type": "json_object"}
    assert "response_format" not in intentos[2]


def test_protocolo_ia_cubre_riesgos_horizontes_e_inflacion():
    from inversor.aplicacion import ia as app_ia
    from inversor.aplicacion import protocolo_ia

    assert protocolo_ia.PROTOCOLO_VERSION == "2.0"
    assert app_ia.COMUN == protocolo_ia.COMUN
    comun_low = protocolo_ia.COMUN.lower()
    for termino in ("inflación", "riesgo bajo", "moderado", "corto plazo", "mediano plazo", "largo plazo"):
        assert termino in comun_low
    assert "analista_renta_fija" in protocolo_ia.ANALISTAS
    assert "inflación" in protocolo_ia.SISTEMA_ESTRATEGA_BASE.lower()
    assert "inflación" in protocolo_ia.SISTEMA_EXPLICAR_PLANES.lower()
