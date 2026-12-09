"""Pruebas de `AdaptadorGemini`, recuperación automática 404, logs y ajuste de modelo."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import pytest
from inversor.adaptadores.base import RepositorioSQLite
from inversor.adaptadores.ia.pasarela.pasarela import PasarelaUnificada
from inversor.adaptadores.ia.proveedores.gemini import AdaptadorGemini
from inversor.api import dependencias as deps
from inversor.api import servidor
from inversor.aplicacion.modelos_ia import (
    Capacidades,
    ErrorIA,
    ErrorLLM,
    Mensaje,
    ModeloDisponible,
    Nivel,
    PedidoLLM,
    ResultadoPrueba,
    TipoError,
    TipoTarea,
)
from inversor.config.carga import config as cargar_config
from inversor.config.modelos_ia import ConfigIA
from inversor.nucleo import rutas
from tests import base_de_prueba
from tests.pasarela.test_pasarela_nucleo import RelojFalso
from tests.seguridad._helpers_api import canjear_sesion, pedir_http


def _config_solo_gemini(modelo_principal: str = "gemini-4-hydrogen") -> ConfigIA:
    crudo = cargar_config("ia")
    for k, p in crudo["proveedores"].items():
        p["activo"] = k == "gemini"
    crudo["proveedores"]["gemini"]["nivel"] = "free_tier"
    crudo["proveedores"]["gemini"]["modelo_principal"] = modelo_principal
    return ConfigIA.model_validate(crudo)


def _pedido_analista(buscar: bool = True) -> PedidoLLM:
    return PedidoLLM(
        tarea=TipoTarea.ANALISTA_ARGENTINA,
        mensajes=[
            Mensaje(rol="sistema", texto="Sos analista financiero."),
            Mensaje(rol="usuario", texto="Analizá el mercado local."),
        ],
        esquema={"type": "object", "properties": {"ultimo_mes": {"type": "string"}}, "required": ["ultimo_mes"]},
        buscar=buscar,
        plazo_s=30.0,
    )


def test_gemini_config_evita_conflictos_busqueda_json_y_thinking_por_modelo() -> None:
    capturas: list[dict] = []

    class _FakeModels:
        def generate_content(self, **kwargs):
            capturas.append(kwargs)
            return SimpleNamespace(
                text='```json\n{"ultimo_mes": "Estable"}\n```',
                parsed=None,
                prompt_feedback=None,
                candidates=[SimpleNamespace(finish_reason="STOP", grounding_metadata=None)],
                usage_metadata=SimpleNamespace(prompt_token_count=10, candidates_token_count=5),
            )

        def list(self, **kwargs):
            return [
                SimpleNamespace(name="models/text-embedding-004", supported_actions=["embedContent"]),
                SimpleNamespace(
                    name="models/gemini-2.5-flash",
                    display_name="Gemini 2.5 Flash",
                    supported_actions=["generateContent"],
                ),
                SimpleNamespace(
                    name="models/imagen-3.0-generate",
                    display_name="Imagen",
                    supported_actions=["generateContent"],
                ),
            ]

    gem = AdaptadorGemini("AIzaTest123456", cliente_fabrica=lambda **kw: SimpleNamespace(models=_FakeModels()))

    resp = gem.generar("gemini-2.5-flash", _pedido_analista(buscar=True), 20.0)
    assert resp.datos == {"ultimo_mes": "Estable"}
    cfg_con_busq = capturas[0]["config"]
    assert getattr(cfg_con_busq, "tools", None)
    assert getattr(cfg_con_busq, "response_mime_type", None) is None
    assert getattr(cfg_con_busq, "response_json_schema", None) is None
    assert getattr(cfg_con_busq, "thinking_config", None) is None
    assert "Devuelve UNICAMENTE un objeto JSON valido" in str(getattr(cfg_con_busq, "system_instruction", ""))

    gem.generar("gemini-2.5-flash", _pedido_analista(buscar=False), 20.0)
    cfg_sin_busq = capturas[1]["config"]
    assert getattr(cfg_sin_busq, "response_mime_type", None) == "application/json"
    assert getattr(cfg_sin_busq, "response_json_schema", None) is not None

    gem.generar("gemini-4-hydrogen", _pedido_analista(buscar=False), 20.0)
    cfg_v4 = capturas[2]["config"]
    assert getattr(cfg_v4, "thinking_config", None) is not None

    modelos = [m.id for m in gem.listar_modelos()]
    assert modelos == ["gemini-2.5-flash"]


def test_pasarela_recupera_modelo_real_ante_404_y_registra_logs(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    base_de_prueba.crear(tmp_path / "inversor.db").close()
    reloj = RelojFalso()
    modelos_llamados: list[str] = []

    class _FakeProv:
        def capacidades(self, modelo: str) -> Capacidades:
            return Capacidades(
                busqueda_web=True,
                salida_estructurada=True,
                transmision=False,
                cache_prompt=True,
                razonamiento=True,
            )

        def listar_modelos(self) -> list[ModeloDisponible]:
            return [ModeloDisponible(id="gemini-2.5-flash", nombre="Gemini 2.5 Flash")]

        def generar(self, modelo: str, pedido: PedidoLLM, limite_s: float):
            modelos_llamados.append(modelo)
            if modelo == "gemini-4-hydrogen":
                err = Exception("404 NOT_FOUND: models/gemini-4-hydrogen is not found")
                err.code = 404  # type: ignore[attr-defined]
                raise err
            from inversor.aplicacion.modelos_ia import RespuestaLLM, Uso

            return RespuestaLLM(
                datos={"ultimo_mes": "OK real"},
                texto=None,
                uso=Uso(entrada=20, salida=10),
                fuentes={},
                proveedor="gemini",
                modelo=modelo,
                nivel=Nivel.GRATUITO,
                latencia_ms=50,
            )

        def clasificar_error(self, exc: Exception) -> ErrorLLM:
            return ErrorLLM(tipo=TipoError.PEDIDO, http_estado=404, mensaje_publico=f"404: {exc}")

        def limites_informados(self, resp: object):
            return None

    pasarela = PasarelaUnificada(
        config=_config_solo_gemini("gemini-4-hydrogen"),
        proveedores={"gemini": _FakeProv()},
        claves={"gemini": "AIzaClavePrueba123456"},
        origenes_claves={"gemini": "almacen"},
        repo_factory=lambda: RepositorioSQLite.abrir(tmp_path / "inversor.db"),
        reloj=reloj,
    )
    with caplog.at_level(logging.INFO, logger="inversor.ia"):
        resp = pasarela.generar(_pedido_analista(buscar=True))

    assert modelos_llamados == ["gemini-4-hydrogen", "gemini-2.5-flash"]
    assert resp.modelo == "gemini-2.5-flash"
    assert pasarela._config.proveedores["gemini"].modelo_principal == "gemini-2.5-flash"
    assert any("reintentando con gemini-2.5-flash" in rec.message for rec in caplog.records)

    # Cuando todos los intentos fallan, ErrorIA conserva el motivo real
    err_db = tmp_path / "err.db"
    base_de_prueba.crear(err_db).close()

    class _FallaSiempreProv(_FakeProv):
        def listar_modelos(self) -> list[ModeloDisponible]:
            return []

    pasarela_err = PasarelaUnificada(
        config=_config_solo_gemini("gemini-4-hydrogen"),
        proveedores={"gemini": _FallaSiempreProv()},
        claves={"gemini": "AIzaClavePrueba123456"},
        origenes_claves={"gemini": "almacen"},
        repo_factory=lambda: RepositorioSQLite.abrir(err_db),
        reloj=reloj,
    )
    with pytest.raises(ErrorIA) as exc_info:
        pasarela_err.generar(_pedido_analista(buscar=True))
    assert "404" in str(exc_info.value)


def test_guardar_clave_gemini_ajusta_modelo_principal_si_falta(tmp_path: Path) -> None:
    datos = tmp_path / "datos"
    inf = tmp_path / "informes"
    base_de_prueba.crear(datos / "inversor.db").close()

    class _FakeAlmacen:
        def __init__(self) -> None:
            self.guardadas: dict[str, str] = {}

        def guardar_clave_ia(self, prov: str, clave: str) -> None:
            self.guardadas[prov] = clave

        def resolver_clave_ia(self, prov: str):
            return self.guardadas.get(prov), ("almacen" if prov in self.guardadas else None)

    class _FakeAdaptador:
        def probar_conexion(self) -> ResultadoPrueba:
            return ResultadoPrueba(
                proveedor="gemini",
                ok=True,
                estado="listo",
                modelos_texto=["gemini-2.5-flash", "gemini-2.5-pro"],
                genero=False,
            )

    almacen = _FakeAlmacen()
    with (
        mock.patch.object(rutas, "DATOS", datos),
        mock.patch.object(rutas, "INFORMES", inf),
        mock.patch.object(deps, "almacen_credenciales", return_value=almacen),
        mock.patch.object(deps, "crear_adaptador_proveedor", return_value=_FakeAdaptador()),
    ):
        srv = servidor.servir(puerto=0, abrir_navegador=False)
        puerto = srv.server_address[1]
        try:
            cookie = canjear_sesion(puerto, srv.secreto_arranque)
            st, _, body = pedir_http(
                puerto,
                "PUT",
                "/api/v1/ia/claves/gemini",
                cuerpo={"clave": "AIzaNuevaClavePrueba999", "probar": True},
                cookie=cookie,
            )
            assert st == 200, body.decode("utf-8", errors="replace")
            resp = json.loads(body)
            assert "gemini-2.5-flash" in (resp.get("aviso") or "")

            ia_usuario = json.loads((datos / "ia_usuario.json").read_text(encoding="utf-8"))
            assert ia_usuario["proveedores"]["gemini"]["modelo_principal"] == "gemini-2.5-flash"
        finally:
            srv.apagar()


def test_gemini_paid_tier_usa_precios_citados_y_prioriza_flash_y_loguea_sin_candidatos(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    base_de_prueba.crear(tmp_path / "inversor.db").close()
    reloj = RelojFalso()

    # 1. Verifica que listar_modelos prioriza gemini-2.5-flash aunque haya > 10 modelos y pro-latest primero
    class _MuchosModelos:
        def list(self, **kwargs):
            return [
                SimpleNamespace(name="models/gemini-pro-latest", supported_actions=["generateContent"]),
                *[
                    SimpleNamespace(name=f"models/gemini-extra-{i}", supported_actions=["generateContent"])
                    for i in range(12)
                ],
                SimpleNamespace(name="models/gemini-2.5-pro", supported_actions=["generateContent"]),
                SimpleNamespace(name="models/gemini-2.5-flash", supported_actions=["generateContent"]),
            ]

    gem = AdaptadorGemini("AIzaTest123456", cliente_fabrica=lambda **kw: SimpleNamespace(models=_MuchosModelos()))
    prueba = gem.probar_conexion()
    assert prueba.modelos_texto[0] == "gemini-2.5-flash"
    assert prueba.modelos_texto[1] == "gemini-2.5-pro"
    assert "gemini-pro-latest" in prueba.modelos_texto

    # 2. En paid_tier con gemini-2.5-flash y gemini-pro-latest de ia.json sí corre y calcula costo > 0
    for modelo_pago in ("gemini-2.5-flash", "gemini-pro-latest"):
        crudo = cargar_config("ia")
        for k, p in crudo["proveedores"].items():
            p["activo"] = k == "gemini"
        crudo["proveedores"]["gemini"]["nivel"] = "paid_tier"
        crudo["proveedores"]["gemini"]["modelo_principal"] = modelo_pago
        cfg = ConfigIA.model_validate(crudo)

        class _OkProv:
            def capacidades(self, m: str) -> Capacidades:
                return Capacidades(
                    busqueda_web=True,
                    salida_estructurada=True,
                    transmision=False,
                    cache_prompt=True,
                    razonamiento=True,
                )

            def generar(self, modelo: str, pedido: PedidoLLM, limite_s: float):
                from inversor.aplicacion.modelos_ia import RespuestaLLM, Uso

                return RespuestaLLM(
                    datos={"ultimo_mes": "OK pago"},
                    texto=None,
                    uso=Uso(entrada=1000, salida=500),
                    fuentes={},
                    proveedor="gemini",
                    modelo=modelo,
                    nivel=Nivel.PAGO,
                    latencia_ms=20,
                )

        pasarela_pago = PasarelaUnificada(
            config=cfg,
            proveedores={"gemini": _OkProv()},
            claves={"gemini": "AIzaClavePago123456"},
            origenes_claves={"gemini": "almacen"},
            repo_factory=lambda: RepositorioSQLite.abrir(tmp_path / "inversor.db"),
            reloj=reloj,
        )
        pedido = _pedido_analista(buscar=False).model_copy(update={"sin_cache": True})
        resp = pasarela_pago.generar(pedido)
        assert resp.modelo == modelo_pago
        assert resp.costo_usd is not None and resp.costo_usd > 0

    # 3. Cuando un modelo en paid_tier no tiene precio en catalogo, loguea sin_precio y lo dice en ErrorIA
    crudo_sin = cargar_config("ia")
    for k, p in crudo_sin["proveedores"].items():
        p["activo"] = k == "gemini"
    crudo_sin["proveedores"]["gemini"]["nivel"] = "paid_tier"
    crudo_sin["proveedores"]["gemini"]["modelo_principal"] = "gemini-sin-precio-inventado"
    cfg_sin = ConfigIA.model_validate(crudo_sin)
    pasarela_sin = PasarelaUnificada(
        config=cfg_sin,
        proveedores={"gemini": _OkProv()},
        claves={"gemini": "AIzaClavePago123456"},
        origenes_claves={"gemini": "almacen"},
        repo_factory=lambda: RepositorioSQLite.abrir(tmp_path / "inversor.db"),
        reloj=reloj,
    )
    with caplog.at_level(logging.ERROR, logger="inversor.ia"):
        with pytest.raises(ErrorIA) as exc_sin:
            pasarela_sin.generar(_pedido_analista(buscar=False))
    assert "Falta el precio del modelo" in str(exc_sin.value)
    assert any("IA sin candidatos" in rec.message and "Falta el precio" in rec.message for rec in caplog.records)


def test_endpoint_modelos_gemini_devuelve_catalogo_sin_clave_y_combina_vivos(tmp_path: Path) -> None:
    datos = tmp_path / "datos"
    inf = tmp_path / "informes"
    base_de_prueba.crear(datos / "inversor.db").close()

    class _SinClaveAlmacen:
        def resolver_clave_ia(self, prov: str):
            return None, None

    with (
        mock.patch.object(rutas, "DATOS", datos),
        mock.patch.object(rutas, "INFORMES", inf),
        mock.patch.object(deps, "almacen_credenciales", return_value=_SinClaveAlmacen()),
    ):
        srv = servidor.servir(puerto=0, abrir_navegador=False)
        puerto = srv.server_address[1]
        try:
            cookie = canjear_sesion(puerto, srv.secreto_arranque)
            st, _, body = pedir_http(puerto, "GET", "/api/v1/ia/proveedores/gemini/modelos", cookie=cookie)
            assert st == 200, body.decode("utf-8", errors="replace")
            ids = [m["id"] for m in json.loads(body)["modelos"]]
            assert "gemini-2.5-flash" in ids
            assert "gemini-pro-latest" in ids
        finally:
            srv.apagar()
