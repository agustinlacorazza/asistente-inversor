"""Pruebas del grafo de análisis IA paralelo, reutilización por huella, costos y migración 9 (`14`, `16`)."""

from __future__ import annotations

import sqlite3
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest
from inversor.adaptadores.base import RepositorioSQLite
from inversor.adaptadores.base.migraciones import MIGRACIONES
from inversor.adaptadores.ia.pasarela.pasarela import PasarelaUnificada
from inversor.adaptadores.ia.proveedores.simulado import ProveedorSimulado
from inversor.api.esquemas.trabajos import evento_dict_a_api
from inversor.aplicacion import analisis_ia, evaluacion_ia
from inversor.aplicacion import ia as agentes
from inversor.aplicacion.modelos_ia import Capacidades, Nivel, PedidoLLM, RespuestaLLM, Uso
from inversor.config.carga import config as cargar_config
from inversor.config.carga import perfil as cargar_perfil
from inversor.config.modelos_ia import ConfigIA


def _caso_base() -> dict[str, Any]:
    return dict(evaluacion_ia.casos_evaluacion_fijos()[0])


class _RelojConAvance:
    def __init__(self) -> None:
        self.ahora_dt = datetime(2026, 12, 8, 15, 0, tzinfo=timezone.utc)
        self.mono = 1000.0
        self.suenos: list[float] = []
        self._lock = threading.Lock()

    def ahora(self) -> datetime:
        with self._lock:
            return self.ahora_dt

    def monotonic(self) -> float:
        with self._lock:
            return self.mono

    def dormir(self, segundos: float) -> None:
        with self._lock:
            self.suenos.append(segundos)
            self.mono += segundos
            self.ahora_dt += timedelta(seconds=segundos)


def _respuesta_para(pedido: PedidoLLM, *, texto_malicioso: bool = False) -> dict[str, Any]:
    h = pedido.herramienta or ""
    if h == "entregar_informe":
        return {
            "ultimo_mes": "El riesgo país está en {{ar.riesgo.valor}}.",
            "ultimo_anio": "Año con CCL en {{ar.ccl.valor}}.",
            "claves": ["Nivel estable."],
            "riesgos": ["Volatilidad externa."],
            "fuentes": [],
        }
    if h == "proponer":
        return {"ajustes": [], "razonamiento": ["Cartera estable."], "riesgos": ["Riesgo general."]}
    if h == "revisar":
        return {"veredicto": "aprobar", "objeciones": []}
    if h == "verificar":
        return {"correcto": True, "problemas": []}
    if h == "explicar":
        return {"parrafos": ["El plan moderado controla pérdidas con {{plan.moderado.3.tope}}."]}
    if h == "redactar_resumen":
        return {
            "resumen": [
                "El riesgo país marcó {{ar.riesgo.valor}}.",
                *(["Subirá 99,9% seguro."] if texto_malicioso else []),
            ],
            "por_que": ["Cartera equilibrada."],
        }
    if h == "redactar_region":
        return {
            "mes": "Evolución reciente medida con {{ar.ccl.valor}} y {{mundo.tesoro10.valor}}.",
            "anio": "Comportamiento anual sin sobresaltos.",
        }
    if h == "redactar_vigilar":
        return {"que_vigilar": ["Monitorear {{ar.riesgo.valor}}."]}
    if h == "redactar_costos":
        return {"parrafos": ["Los costos estimados de compra y venta se mantienen acotados."]}
    return {}


class _PasarelaParalelaMock:
    id = "gemini"
    proveedor_id = "gemini"

    def __init__(
        self,
        *,
        latencias: dict[str, float] | None = None,
        fallar_herramienta: str | None = None,
        texto_malicioso: bool = False,
    ) -> None:
        self.latencias = latencias or {}
        self.fallar_herramienta = fallar_herramienta
        self.texto_malicioso = texto_malicioso
        self.llamadas: list[tuple[str, float]] = []
        self._lock = threading.Lock()

    def generar(self, pedido: PedidoLLM) -> RespuestaLLM:
        h = pedido.herramienta or ""
        t_esp = self.latencias.get(h, 0.01)
        if t_esp > 0:
            time.sleep(t_esp)
        with self._lock:
            self.llamadas.append((h, time.monotonic()))
        if self.fallar_herramienta and h == self.fallar_herramienta:
            raise RuntimeError(f"Fallo simulado en {h}")
        return RespuestaLLM(
            datos=_respuesta_para(pedido, texto_malicioso=self.texto_malicioso),
            texto=None,
            uso=Uso(entrada=100, salida=40),
            fuentes={},
            proveedor="gemini",
            modelo="gemini-simulado",
            nivel=Nivel.GRATUITO,
            latencia_ms=int(t_esp * 1000) or 1,
        )


def test_migracion_9_sobre_v8_y_resultados_analistas_inmutables(tmp_path: Path):
    bd = tmp_path / "v8.db"
    conn = sqlite3.connect(bd)
    conn.execute("CREATE TABLE version_esquema (version INTEGER PRIMARY KEY, aplicada TEXT)")
    for ver, stmts in MIGRACIONES:
        if ver <= 8:
            for st in stmts:
                conn.execute(st)
            conn.execute("INSERT INTO version_esquema VALUES (?, '2026-12-08T00:00:00Z')", (ver,))
    conn.execute("INSERT INTO corridas VALUES (1, '2026-12-08', '2026-12-08T00:00:00Z', 'ok', '{}', NULL)")
    conn.commit()
    conn.close()

    repo = RepositorioSQLite.abrir(bd)
    try:
        assert repo.version_esquema() == MIGRACIONES[-1][0]
        cols = {f[1] for f in repo.conexion.execute("PRAGMA table_info(analisis_ia)")}
        assert {"huella_foto", "huella_config", "huella_textos", "analistas_de"}.issubset(cols)

        an = repo.crear_analisis(
            1, proveedor="gemini", modelo="m1", huella_foto="hf", huella_config="hc", huella_textos="ht"
        )
        repo.guardar_resultado_analista(an["id"], "analista_argentina", {"ultimo_mes": "ok"}, {"https://a.test": "A"})
        leido = repo.leer_resultados_analistas(an["id"])
        assert leido["analista_argentina"]["contenido"] == {"ultimo_mes": "ok"}

        with pytest.raises(sqlite3.DatabaseError):
            repo.conexion.execute("DELETE FROM resultados_analistas")
        with pytest.raises(sqlite3.DatabaseError):
            repo.conexion.execute("UPDATE resultados_analistas SET tarea='otra'")
    finally:
        repo.cerrar()


def test_grafo_paralelo_camino_critico_planes_en_t0_y_primera_senal_temprana(tmp_path: Path):
    bd = tmp_path / "grafo.db"
    repo = RepositorioSQLite.abrir(bd)
    try:
        caso = _caso_base()
        cid = repo.guardar_corrida({"fecha": caso["fecha"], "estado": "ok"}, [])
        perfil = cargar_perfil()
        eventos: list[tuple[float, str, dict]] = []
        t0 = time.monotonic()

        def avisar(*, tipo, paso, datos):
            eventos.append((time.monotonic() - t0, f"{tipo}:{paso}", dict(datos)))

        pas = _PasarelaParalelaMock(
            latencias={
                "explicar": 0.03,
                "entregar_informe": 0.25,
                "proponer": 0.03,
                "revisar": 0.03,
                "redactar_resumen": 0.15,
                "redactar_region": 0.15,
                "redactar_vigilar": 0.15,
                "redactar_costos": 0.15,
                "verificar": 0.01,
            }
        )
        res = analisis_ia.ejecutar(repo, cid, caso, perfil, pas, avisar=avisar, log=lambda _: None)
        dur_total = time.monotonic() - t0
    finally:
        repo.cerrar()

    assert res["estado"] == "completo"
    assert res["secciones_listas"] == 7

    # La suma secuencial sería > (4 * 0.25 + 5 * 0.15 + 0.09) ≈ 1.84 s; en paralelo tarda ≈ camino crítico (~0.5-0.9 s)
    assert dur_total < 1.35

    # Primera señal <= 2 s y `planes` queda lista ANTES de terminar los analistas/redactores
    assert eventos[0][0] <= 2.0
    orden_sec = [ev[1] for ev in eventos if ev[1].startswith("seccion_lista:")]
    assert orden_sec[0] == "seccion_lista:seccion:planes"
    assert orden_sec.index("seccion_lista:seccion:planes") < orden_sec.index("seccion_lista:seccion:resumen")


def test_fallo_aislado_no_frena_otras_secciones_y_reintento_completa(tmp_path: Path):
    bd = tmp_path / "parcial.db"
    repo = RepositorioSQLite.abrir(bd)
    try:
        caso = _caso_base()
        cid = repo.guardar_corrida({"fecha": caso["fecha"], "estado": "ok"}, [])
        perfil = cargar_perfil()

        pas_falla = _PasarelaParalelaMock(fallar_herramienta="redactar_costos")
        res = analisis_ia.ejecutar(repo, cid, caso, perfil, pas_falla, log=lambda _: None)
        assert res["estado"] == "parcial"
        por_sec = {s["seccion"]: s["estado"] for s in res["secciones"]}
        assert por_sec["costos"] == "fallida"
        for otras in ("planes", "resumen", "argentina", "mundo", "que_vigilar", "propuesta"):
            assert por_sec[otras] == "lista"

        pas_ok = _PasarelaParalelaMock()
        reintentado = analisis_ia.reintentar_seccion(repo, cid, res["version"], "costos", caso, perfil, pas_ok)
        assert reintentado["estado"] == "completo"
        por_sec_2 = {s["seccion"]: s["estado"] for s in reintentado["secciones"]}
        assert por_sec_2["costos"] == "lista"
    finally:
        repo.cerrar()


def test_reutilizacion_por_huella_y_reutilizar_analistas_y_foto_compacta_y_cifras(tmp_path: Path):
    bd = tmp_path / "reuso.db"
    repo = RepositorioSQLite.abrir(bd)
    try:
        caso = _caso_base()
        cid = repo.guardar_corrida({"fecha": caso["fecha"], "estado": "ok"}, [])
        perfil = cargar_perfil()

        # Foto compacta <= 8000 tokens y marcas sin nombres prohibidos
        disp = agentes.marcas(caso)
        foto = agentes.construir_foto_compacta(caso, disp)
        assert (len(foto) // 4) <= 8000

        # v1 con cifra maliciosa inyectada en resumen: verificador/regla la quita por sección
        pas1 = _PasarelaParalelaMock(texto_malicioso=True)
        v1 = analisis_ia.ejecutar(repo, cid, caso, perfil, pas1, log=lambda _: None)
        assert v1["estado"] == "completo"
        sec_res = next(s for s in v1["secciones"] if s["seccion"] == "resumen")
        assert sec_res["quitadas"] == 1
        assert "99,9%" not in str(sec_res["contenido"])

        # v2 sin cambios -> reutilización instantánea con 0 llamadas a IA
        pas2 = _PasarelaParalelaMock()
        v2 = analisis_ia.ejecutar(repo, cid, caso, perfil, pas2, log=lambda _: None)
        assert v2["estado"] == "reutilizado"
        assert v2["reutilizado_de"] == v1["id"]
        assert pas2.llamadas == []

        # v3 con reutilizar_analistas=True -> 0 llamadas a `entregar_informe` (analistas)
        pas3 = _PasarelaParalelaMock()
        v3 = analisis_ia.ejecutar(repo, cid, caso, perfil, pas3, reutilizar_analistas=True, log=lambda _: None)
        assert v3["estado"] == "completo"
        assert v3["analistas_de"] == v1["id"]
        assert not any(h == "entregar_informe" for h, _ in pas3.llamadas)
    finally:
        repo.cerrar()


def test_riesgo_r7_grafo_con_nivel_gratuito_sin_429_propio(tmp_path: Path):
    bd = tmp_path / "r7.db"
    RepositorioSQLite.abrir(bd).cerrar()
    reloj = _RelojConAvance()

    crudo = cargar_config("ia")
    crudo["proveedores"]["gemini"]["activo"] = True
    crudo["proveedores"]["gemini"]["nivel"] = "free_tier"
    crudo["proveedores"]["gemini"]["modelo_principal"] = "gem-free"
    crudo["proveedores"]["gemini"]["modelos"] = {
        "gem-free": {
            "id": "gem-free",
            "precios": {"free_tier": None},
            "limites": {"free_tier": {"concurrencia": 1, "espaciado_min_s": 0.0, "rpm": 5, "rpd": 100}},
        }
    }
    for t_cfg in crudo["rutas"].values():
        t_cfg["destinos"] = [{"proveedor": "gemini", "modelo": "principal"}]
        t_cfg["requiere"] = []
    crudo["respaldo_general"] = ["gemini"]
    cfg = ConfigIA.model_validate(crudo)

    class _ProveedorLibre(ProveedorSimulado):
        def generar(self, modelo: str, pedido: PedidoLLM, limite_s: float) -> RespuestaLLM:
            self.llamadas.append((modelo, pedido, limite_s))
            return RespuestaLLM(
                datos=_respuesta_para(pedido),
                texto=None,
                uso=Uso(entrada=50, salida=25),
                fuentes={},
                proveedor="gemini",
                modelo=modelo,
                nivel=Nivel.GRATUITO,
                latencia_ms=5,
            )

    gem = _ProveedorLibre(
        "gemini",
        capacidades_modelo=Capacidades(
            busqueda_web=True, salida_estructurada=True, transmision=False, cache_prompt=True, razonamiento=True
        ),
    )
    pas = PasarelaUnificada(
        config=cfg,
        proveedores={"gemini": gem},
        claves={"gemini": "AIzaR7LimitadorPrueba1234"},
        repo_factory=lambda: RepositorioSQLite.abrir(bd),
        reloj=reloj,
    )

    repo = RepositorioSQLite.abrir(bd)
    try:
        caso = _caso_base()
        cid = repo.guardar_corrida({"fecha": caso["fecha"], "estado": "ok"}, [])
        res = analisis_ia.ejecutar(repo, cid, caso, cargar_perfil(), pas, proveedor="gemini", log=lambda _: None)
        assert res["estado"] == "completo"
        filas = repo.conexion.execute("SELECT estado, http_estado FROM llamadas_ia WHERE proveedor='gemini'").fetchall()
        assert len(filas) > 5
        assert all(st == "ok" and http is None for st, http in filas)
        assert len(reloj.suenos) >= 1  # El limitador espació la ventana para evitar 429 propio
    finally:
        repo.cerrar()


@pytest.mark.parametrize("fallar", [None, "redactar_vigilar"])
def test_todos_los_eventos_ia_avance_pasan_el_contrato_de_la_api(tmp_path: Path, fallar: str | None):
    repo = RepositorioSQLite.abrir(tmp_path / "eventos.db")
    try:
        caso = _caso_base()
        cid = repo.guardar_corrida({"fecha": caso["fecha"], "estado": "ok"}, [])
        eventos: list[dict[str, Any]] = []

        def avisar(*, tipo, paso, datos):
            eventos.append({"tipo": tipo, "paso": paso, "datos": dict(datos)})

        pas = _PasarelaParalelaMock(fallar_herramienta=fallar)
        analisis_ia.ejecutar(repo, cid, caso, cargar_perfil(), pas, avisar=avisar, log=lambda _: None)
    finally:
        repo.cerrar()

    avances = [ev for ev in eventos if ev["tipo"] == "ia_avance"]
    for ev in avances:
        evento_dict_a_api({"trabajo_id": "t1", "momento": "2026-12-08T15:00:00Z", **ev})
    redaccion = [ev["datos"] for ev in avances if ev["datos"]["seccion"] == "que_vigilar"]
    assert redaccion and {d["tarea"] for d in redaccion} == {"redactor"}
