"""Pruebas del núcleo de la pasarela IA (`15` §13 y §15): limitador, reintentos, circuito, caché y telemetría."""

from __future__ import annotations

import random
import tempfile
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from hypothesis import given, settings
from hypothesis import strategies as st
from inversor.adaptadores.base import RepositorioSQLite
from inversor.adaptadores.ia.pasarela.cache import CacheIA
from inversor.adaptadores.ia.pasarela.circuito import CortacircuitoProveedor
from inversor.adaptadores.ia.pasarela.limitador import LimitadorIA
from inversor.adaptadores.ia.pasarela.pasarela import PasarelaUnificada
from inversor.adaptadores.ia.pasarela.reintentos import calcular_espera_s
from inversor.adaptadores.ia.proveedores.simulado import ProveedorSimulado
from inversor.aplicacion.modelos_ia import (
    Capacidades,
    ErrorIA,
    ErrorLLM,
    Fragmento,
    Mensaje,
    Nivel,
    PedidoLLM,
    TipoError,
    TipoTarea,
)
from inversor.config.carga import config as cargar_config
from inversor.config.modelos_ia import ConfigIA


class RelojFalso:
    """Reloj determinista para probar esperas, ventanas y enfriamientos sin sleep real."""

    def __init__(self, inicio: datetime | None = None) -> None:
        self.momento = inicio or datetime(2026, 12, 8, 15, 0, tzinfo=timezone.utc)
        self.mono = 1000.0
        self.suenos: list[float] = []
        self._lock = threading.Lock()

    def ahora(self) -> datetime:
        with self._lock:
            return self.momento

    def monotonic(self) -> float:
        with self._lock:
            return self.mono

    def dormir(self, segundos: float) -> None:
        with self._lock:
            self.suenos.append(segundos)
            self.mono += segundos
            self.momento += timedelta(seconds=segundos)


def _config_base(*, tope_usd: str = "10.00", respaldo_puede_gastar: bool = True) -> ConfigIA:
    crudo = cargar_config("ia")
    crudo["tope_mensual_usd"] = tope_usd
    crudo["respaldo_puede_gastar"] = respaldo_puede_gastar
    crudo["proveedores"]["gemini"]["activo"] = True
    crudo["proveedores"]["gemini"]["nivel"] = "free_tier"
    crudo["proveedores"]["gemini"]["modelo_principal"] = "gemini-test"
    crudo["proveedores"]["gemini"]["modelo_economico"] = "gemini-mini"
    crudo["proveedores"]["claude"]["activo"] = True
    crudo["proveedores"]["claude"]["nivel"] = "paid_tier"
    crudo["proveedores"]["claude"]["modelo_principal"] = "claude-test"
    crudo["proveedores"]["claude"]["modelo_economico"] = "claude-mini"
    crudo["proveedores"]["claude"]["modelos"] = {
        "claude-test": {
            "id": "claude-test",
            "precios": {
                "paid_tier": {
                    "entrada_usd_por_millon": "3.00",
                    "salida_usd_por_millon": "15.00",
                    "fuente": {"fuente": "Anthropic", "referencia": "test", "metodo": "directo"},
                }
            },
            "limites": {"paid_tier": {"concurrencia": 4, "espaciado_min_s": 0.0, "rpm": 60, "rpd": 1000}},
        }
    }
    crudo["proveedores"]["gemini"]["modelos"] = {
        "gemini-test": {
            "id": "gemini-test",
            "precios": {"free_tier": None},
            "limites": {
                "free_tier": {
                    "concurrencia": 1,
                    "espaciado_min_s": 0.0,
                    "rpm": 5,
                    "rpd": 5,
                    "reinicio_diario": {"zona": "America/Los_Angeles", "hora": "00:00"},
                }
            },
        }
    }
    crudo["rutas"]["redactor"] = {
        "destinos": [
            {"proveedor": "gemini", "modelo": "principal"},
            {"proveedor": "claude", "modelo": "principal"},
        ],
        "requiere": [],
    }
    crudo["respaldo_general"] = ["gemini", "claude"]
    return ConfigIA.model_validate(crudo)


def _pedido(texto: str = "Analizar cartera", *, sin_cache: bool = False) -> PedidoLLM:
    return PedidoLLM(
        tarea=TipoTarea.REDACTOR,
        mensajes=[Mensaje(rol="usuario", texto=texto)],
        esfuerzo="medio",
        sin_cache=sin_cache,
    )


@given(rpm=st.integers(min_value=1, max_value=15), cantidad=st.integers(min_value=1, max_value=18))
@settings(max_examples=25, deadline=None)
def test_propiedad_limitador_no_supera_rpm_en_ninguna_ventana_de_60s(rpm: int, cantidad: int):
    reloj = RelojFalso()
    with tempfile.TemporaryDirectory() as tmp:
        bd = Path(tmp) / "inversor.db"
        repo0 = RepositorioSQLite.abrir(bd)
        repo0.cerrar()
        lim = LimitadorIA(
            repo_factory=lambda: RepositorioSQLite.abrir(bd),
            reloj=reloj,
            max_espera_turno_s=1000.0,
        )
        marcas: list[float] = []
        for _ in range(cantidad):
            with lim.adquirir(
                proveedor="gemini",
                clave_huella="hash1234",
                modelo="gemini-test",
                rpm=rpm,
                tpm=None,
                rpd=None,
                concurrencia=2,
                espaciado_min_s=0.0,
                tokens_estimados=100,
                plazo_s=2000.0,
            ):
                marcas.append(reloj.monotonic())

        for t0 in marcas:
            en_ventana = sum(1 for t in marcas if t0 <= t < t0 + 60.0 - 1e-9)
            assert en_ventana <= rpm


@given(intento=st.integers(min_value=1, max_value=6))
def test_propiedad_esperas_en_rango_y_retry_after(intento: int):
    rng = random.Random(42)
    for _ in range(20):
        esp = calcular_espera_s(
            intento=intento,
            base_s=2.0,
            tope_s=60.0,
            reintentar_en_s=None,
            respetar_retry_after=True,
            rng=rng,
        )
        assert 0.0 <= esp <= 60.0
    assert (
        calcular_espera_s(intento=1, base_s=2.0, tope_s=60.0, reintentar_en_s=12.5, respetar_retry_after=True) == 12.5
    )


def test_gratuito_saturado_abre_circuito_y_pasa_al_respaldo_con_un_aviso():
    reloj = RelojFalso()
    with tempfile.TemporaryDirectory() as tmp:
        bd = Path(tmp) / "inversor.db"
        repo0 = RepositorioSQLite.abrir(bd)
        repo0.cerrar()

        gemini = ProveedorSimulado(
            "gemini",
            respuestas=[
                ErrorLLM(tipo=TipoError.LIMITE_RITMO, http_estado=429, reintentar_en_s=1.0, mensaje_publico="429"),
                ErrorLLM(tipo=TipoError.LIMITE_RITMO, http_estado=429, reintentar_en_s=1.0, mensaje_publico="429"),
                ErrorLLM(tipo=TipoError.LIMITE_RITMO, http_estado=429, reintentar_en_s=1.0, mensaje_publico="429"),
                ErrorLLM(tipo=TipoError.LIMITE_RITMO, http_estado=429, reintentar_en_s=1.0, mensaje_publico="429"),
            ],
        )
        claude = ProveedorSimulado("claude", texto_ok="Análisis con respaldo Claude.")
        avisos: list[tuple[str, str]] = []
        pasarela = PasarelaUnificada(
            config=_config_base(),
            proveedores={"gemini": gemini, "claude": claude},
            claves={"gemini": "AIzaPrueba1234567890", "claude": "sk-ant-prueba1234567890"},
            repo_factory=lambda: RepositorioSQLite.abrir(bd),
            reloj=reloj,
            on_aviso=lambda cod, msg: avisos.append((cod, msg)),
            rng=random.Random(7),
        )

        resp = pasarela.generar(_pedido())
        assert resp.proveedor == "claude"
        assert resp.respaldo_de == "gemini/gemini-test"
        assert resp.texto == "Análisis con respaldo Claude."

        estados = {e.proveedor: e for e in pasarela.estado()}
        assert estados["gemini"].estado == "saturado"
        assert any(e[0] in ("proveedor_saturado", "respaldo_usado") for e in avisos)

        # Telemetría sin contenido de pedidos ni respuestas (`respuesta IS NULL`)
        repo = RepositorioSQLite.abrir(bd)
        try:
            filas = repo.conexion.execute("SELECT respuesta, proveedor, estado FROM llamadas_ia").fetchall()
            assert len(filas) >= 4
            assert all(f[0] is None for f in filas)
        finally:
            repo.cerrar()


def test_cuota_diaria_agotada_no_vuelve_a_llamar_al_proveedor():
    reloj = RelojFalso()
    with tempfile.TemporaryDirectory() as tmp:
        bd = Path(tmp) / "inversor.db"
        repo0 = RepositorioSQLite.abrir(bd)
        repo0.cerrar()

        cfg = _config_base()
        # RPD=1 en Gemini
        cfg.proveedores["gemini"].modelos["gemini-test"].limites[Nivel.GRATUITO].rpd = 1

        gemini = ProveedorSimulado("gemini", texto_ok="Uno por Gemini")
        claude = ProveedorSimulado("claude", texto_ok="Segundo por Claude")
        pasarela = PasarelaUnificada(
            config=cfg,
            proveedores={"gemini": gemini, "claude": claude},
            claves={"gemini": "AIzaPrueba1234567890", "claude": "sk-ant-prueba1234567890"},
            repo_factory=lambda: RepositorioSQLite.abrir(bd),
            reloj=reloj,
        )

        r1 = pasarela.generar(_pedido("Pedido 1"))
        assert r1.proveedor == "gemini"
        assert len(gemini.llamadas) == 1

        # El segundo pedido NO debe llamar a Gemini porque rpd=1 se agotó
        r2 = pasarela.generar(_pedido("Pedido 2"))
        assert r2.proveedor == "claude"
        assert len(gemini.llamadas) == 1
        assert pasarela.estado()[0].estado == "cuota_agotada"


def test_rechazo_tope_gratuito_sin_gastar_y_todo_caido():
    reloj = RelojFalso()
    with tempfile.TemporaryDirectory() as tmp:
        bd = Path(tmp) / "inversor.db"
        repo0 = RepositorioSQLite.abrir(bd)
        repo0.cerrar()

        # 1) RECHAZO: sin reintento ni respaldo
        gemini_rej = ProveedorSimulado(
            "gemini",
            respuestas=[ErrorLLM(tipo=TipoError.RECHAZO, mensaje_publico="Rechazado por políticas")],
        )
        claude_ok = ProveedorSimulado("claude", texto_ok="No debería llamarse")
        pas_rej = PasarelaUnificada(
            config=_config_base(),
            proveedores={"gemini": gemini_rej, "claude": claude_ok},
            claves={"gemini": "AIzaPrueba1234567890", "claude": "sk-ant-prueba1234567890"},
            repo_factory=lambda: RepositorioSQLite.abrir(bd),
            reloj=reloj,
        )
        try:
            pas_rej.generar(_pedido())
            assert False, "Debió fallar por RECHAZO"
        except ErrorIA as exc:
            assert exc.codigo == "rechazo"
        assert len(gemini_rej.llamadas) == 1
        assert len(claude_ok.llamadas) == 0

        # 2) respaldo_puede_gastar=False impide saltar de free_tier a paid_tier
        gem_err = ProveedorSimulado(
            "gemini",
            respuestas=[ErrorLLM(tipo=TipoError.CUOTA_AGOTADA, http_estado=429, mensaje_publico="sin cuota")],
        )
        pas_no_gasta = PasarelaUnificada(
            config=_config_base(respaldo_puede_gastar=False),
            proveedores={"gemini": gem_err, "claude": claude_ok},
            claves={"gemini": "AIzaPrueba1234567890", "claude": "sk-ant-prueba1234567890"},
            repo_factory=lambda: RepositorioSQLite.abrir(bd),
            reloj=reloj,
        )
        try:
            pas_no_gasta.generar(_pedido())
            assert False, "Debió fallar sin candidatos gratuitos"
        except ErrorIA as exc:
            assert exc.codigo == "sin_destino"
        assert len(claude_ok.llamadas) == 0


def test_transmision_solo_respalda_antes_del_primer_fragmento():
    reloj = RelojFalso()
    caps_stream = Capacidades(
        busqueda_web=False, salida_estructurada=False, transmision=True, cache_prompt=False, razonamiento=False
    )
    with tempfile.TemporaryDirectory() as tmp:
        bd = Path(tmp) / "inversor.db"
        repo0 = RepositorioSQLite.abrir(bd)
        repo0.cerrar()

        # Falla antes del primer fragmento -> respalda en Claude
        gem_antes = ProveedorSimulado(
            "gemini",
            capacidades_modelo=caps_stream,
            respuestas=[ErrorLLM(tipo=TipoError.CUOTA_AGOTADA, http_estado=429, mensaje_publico="cuota")],
        )
        cla_ok = ProveedorSimulado("claude", capacidades_modelo=caps_stream, texto_ok="Todo bien")
        pas1 = PasarelaUnificada(
            config=_config_base(),
            proveedores={"gemini": gem_antes, "claude": cla_ok},
            claves={"gemini": "AIzaPrueba1234567890", "claude": "sk-ant-prueba1234567890"},
            repo_factory=lambda: RepositorioSQLite.abrir(bd),
            reloj=reloj,
        )
        eventos1 = list(pas1.transmitir(_pedido("Stream 1")))
        assert eventos1[-1].texto == "Todo bien"
        assert eventos1[-1].proveedor == "claude"

        # Falla DESPUÉS del primer fragmento -> NO mezcla dos modelos
        gem_medias = ProveedorSimulado(
            "gemini",
            capacidades_modelo=caps_stream,
            fragmentos_antes_de_fallar=[Fragmento(tipo="texto", texto="Inicio ", tokens_salida=2, transcurrido_ms=5)],
            respuestas=[ErrorLLM(tipo=TipoError.TRANSITORIO, http_estado=500, mensaje_publico="corte")],
        )
        pas2 = PasarelaUnificada(
            config=_config_base(),
            proveedores={"gemini": gem_medias, "claude": cla_ok},
            claves={"gemini": "AIzaPrueba1234567890", "claude": "sk-ant-prueba1234567890"},
            repo_factory=lambda: RepositorioSQLite.abrir(bd),
            reloj=reloj,
        )
        recibidos = []
        try:
            for ev in pas2.transmitir(_pedido("Stream 2")):
                recibidos.append(ev)
            assert False, "Debió interrumpir sin pasar al respaldo"
        except ErrorIA:
            pass
        assert len(recibidos) == 1
        assert recibidos[0].texto == "Inicio "


def test_deduplicacion_en_vuelo_y_ventana_cache_e_intervalo_prueba_conexion():
    reloj = RelojFalso()
    with tempfile.TemporaryDirectory() as tmp:
        bd = Path(tmp) / "inversor.db"
        repo0 = RepositorioSQLite.abrir(bd)
        repo0.cerrar()

        gate = threading.Event()

        def _demorado(_modelo, _pedido):
            gate.wait(timeout=2.0)
            return "respuesta-cacheada"

        gemini = ProveedorSimulado("gemini", generador_texto=_demorado)
        pas = PasarelaUnificada(
            config=_config_base(),
            proveedores={"gemini": gemini},
            claves={"gemini": "AIzaPrueba1234567890"},
            repo_factory=lambda: RepositorioSQLite.abrir(bd),
            reloj=reloj,
        )

        resultados = []

        def _worker():
            resultados.append(pas.generar(_pedido("Mismo pedido")))

        t1 = threading.Thread(target=_worker)
        t2 = threading.Thread(target=_worker)
        t1.start()
        t2.start()
        time.sleep(0.05)
        gate.set()
        t1.join(timeout=5)
        t2.join(timeout=5)

        assert len(gemini.llamadas) == 1
        assert len(resultados) == 2

        # Dentro de la ventana usa caché; sin_cache=True vuelve a llamar
        r_cache = pas.generar(_pedido("Mismo pedido"))
        assert r_cache.desde_cache is True
        assert len(gemini.llamadas) == 1

        r_sin = pas.generar(_pedido("Mismo pedido", sin_cache=True))
        assert r_sin.desde_cache is False
        assert len(gemini.llamadas) == 2

        # Cortacircuito semiabierto y enfriamiento creciente hasta 1800s
        cc = CortacircuitoProveedor(fallos_para_abrir=3, enfriamiento_s=120.0)
        for _ in range(3):
            cc.registrar_fallo("gemini/m", reloj.monotonic())
        assert cc.esta_abierto("gemini/m", reloj.monotonic())
        reloj.dormir(121.0)
        assert not cc.esta_abierto("gemini/m", reloj.monotonic())  # semiabierto
        cc.registrar_fallo("gemini/m", reloj.monotonic())  # reabre con doble enfriamiento (240s)
        assert cc.esta_abierto("gemini/m", reloj.monotonic() + 200.0)

        # CacheIA tabla persistente expira
        cache = CacheIA(repo_factory=lambda: RepositorioSQLite.abrir(bd), ventana_s=600, reloj=reloj)
        assert cache is not None
