"""Pruebas TDD de "Preguntale a la IA" y métricas de presupuesto/calidad IA (v4 Fase 5)."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from inversor.adaptadores.base import RepositorioSQLite, cartera_repo, propuestas_repo
from inversor.api.app import crear_app
from inversor.aplicacion import consulta_ia
from inversor.aplicacion.modelos_ia import (
    Nivel,
    PedidoLLM,
    RespuestaLLM,
    TipoTarea,
    Uso,
)
from inversor.aplicacion.trabajos import GestorTrabajos
from inversor.nucleo import rutas


@pytest.mark.parametrize(
    ("texto", "bloqueado", "esperar_sub"),
    [
        # Rechazos por montos (1-14)
        ("Si pongo $ 2.500.000 en bonos?", True, None),
        ("Conviene ARS 500000 en letras?", True, None),
        ("Quiero poner USD 1200 en GD30", True, None),
        ("Puedo meter US$ 500 en SPY?", True, None),
        ("Tengo u$s 300 libres", True, None),
        ("Invertir 5000 pesos hoy", True, None),
        ("Comprar 2000 dólares ahora", True, None),
        ("Conviene poner 500 mil en CER?", True, None),
        ("Quiero asignar 2 millones a acciones", True, None),
        ("Pongo 3 palos en VEA?", True, None),
        ("Meter 100k en SPY", True, None),
        ("Invertir 2.5m en cedears", True, None),
        ("Subir 1.500.000 a renta fija", True, None),
        ("Agregar 25000 en letras este mes", True, None),
        # Rechazos por tenencias con cantidad (15-17)
        ("Si tengo 100 SPY qué hago?", True, None),
        ("Ayer compré 50 GD30, sigo?", True, None),
        ("Si vendí 20 AL30 conviene recomprar?", True, None),
        # Redacciones silenciosas sin rechazo (18-21)
        ("Mi correo es inversor.test@ejemplo.com, conviene subir bonos?", False, "[correo]"),
        ("Con CUIT 20-12345678-9 conviene dólar?", False, "[cuit]"),
        ("Desde CBU 0170001240000012345678 conviene pasar a dólares?", False, "[cbu]"),
        ("El alias mi.alias.banco sirve o subo bonos?", False, "[alias]"),
        # Preguntas permitidas en porcentajes, años y números chicos (22-27)
        ("Si pongo el 20 % en bonos en dólares?", False, "20 %"),
        ("¿Conviene subir 5,5% en energía este mes?", False, "5,5%"),
        ("¿Qué cambió entre 2025 y 2026 en renta fija?", False, "2026"),
        ("¿Cómo queda respecto a 2030?", False, "2030"),
        ("¿Conviene rendir a 3 meses o 6 meses con 2 bonos?", False, "3 meses"),
        ("¿Cuál es el mayor riesgo hoy en la cartera?", False, "riesgo"),
    ],
)
def test_sanear_pregunta_27_casos(texto: str, bloqueado: bool, esperar_sub: str | None) -> None:
    saneada, bloqueos = consulta_ia.sanear_pregunta(texto)
    if bloqueado:
        assert bloqueos, f"Debió bloquear: {texto!r}"
        assert saneada == ""
    else:
        assert not bloqueos, f"No debió bloquear: {texto!r} -> {bloqueos}"
        if esperar_sub is not None:
            assert esperar_sub in saneada


class _PasarelaConsultorSimulada:
    def __init__(self, respuesta: dict[str, Any], *, tope_agotado: bool = False) -> None:
        self.pedidos: list[PedidoLLM] = []
        self._respuesta = respuesta
        self.tope_agotado = tope_agotado

    def estimar(self, pedidos: list[PedidoLLM]) -> Any:
        class _Est:
            def __init__(self, agotado: bool) -> None:
                self.costo_min_usd = Decimal("0.0040")
                self.costo_max_usd = Decimal("0.0040")
                self.entra_en_tope = not agotado
                self.proveedores = ["gemini"]
                self.modelos = ["gemini-2.5-flash"]

        return _Est(self.tope_agotado)

    def generar(
        self,
        pedido: PedidoLLM,
        *,
        corrida_id: int | None = None,
        trabajo_id: str | None = None,
        **_kwargs: Any,
    ) -> RespuestaLLM:
        self.pedidos.append(pedido)
        return RespuestaLLM(
            texto="",
            datos=self._respuesta,
            fuentes={},
            proveedor="gemini",
            modelo="gemini-2.5-flash",
            nivel=Nivel.GRATUITO,
            intentos=1,
            respaldo_de=None,
            uso=Uso(entrada=220, salida=140),
            costo_usd=Decimal("0.0040"),
            latencia_ms=42,
        )


def _sembrar_base_consulta(bd: Path) -> tuple[int, int]:
    repo = RepositorioSQLite.abrir(bd)
    try:
        datos = {
            "version": "4.0.0",
            "fecha": "2026-12-16",
            "estado": "completa",
            "ccl": 1450.0,
            "tablero": {
                "argentina": [
                    {"clave": "ccl", "nombre": "Dólar CCL", "valor": 1450.0, "moneda": "ARS", "fecha": "2026-12-16"}
                ],
                "mundo": [{"clave": "sp500", "nombre": "S&P 500", "valor": 6000.0, "fecha": "2026-12-16"}],
            },
            "renta_variable": [
                {"ticker": "SPY", "clase": "mercado_amplio", "cedear": 20340.0, "tendencia": True},
                {"ticker": "QQQ", "clase": "tecnologia_ia", "cedear": 55525.0, "tendencia": True},
            ],
            "bonos": [
                {
                    "ticker": "GD29",
                    "tir": 0.12,
                    "duracion": 1.5,
                    "ley": "ny",
                    "volumen": 5000,
                    "spread": 0.06,
                    "precio_ars": 87600.0,
                },
            ],
            "pesos": {
                "letras": [
                    {
                        "ticker": "S30E7",
                        "tem": 0.028,
                        "dias": 60,
                        "volumen": 2_000_000_000,
                        "real": 0.005,
                        "vence": "2027-01-30",
                        "precio": 142000.0,
                    }
                ]
            },
            "recomendacion": {
                "aporte": 7654321.0,
                "filas": [
                    {"ticker": "SPY", "clase": "mercado_amplio", "peso": 40.0, "estrategico": 40.0, "actual": 40.0},
                    {"ticker": "QQQ", "clase": "tecnologia_ia", "peso": 20.0, "estrategico": 20.0, "actual": 20.0},
                    {"ticker": "GD29", "clase": "bonos_usd", "peso": 25.0, "estrategico": 25.0, "actual": 25.0},
                    {"ticker": "S30E7", "clase": "pesos", "peso": 5.0, "estrategico": 5.0, "actual": 5.0},
                    {"ticker": "LIQUIDEZ", "clase": "liquidez", "peso": 10.0, "estrategico": 10.0, "actual": 10.0},
                ],
                "compras": [],
                "recortes": [],
            },
        }
        cid = int(repo.guardar_corrida(datos, []))
        repo.guardar_aporte("2026-12", 7654321.0)
        cartera_repo.agregar_tenencia(
            repo.conexion,
            fecha="2026-12-16",
            broker="balanz",
            ticker="SPY",
            tipo="cedear",
            cantidad=4321.0,
            moneda="ARS",
            origen="manual",
            precio_promedio=87654.0,
        )
        aid = int(repo.crear_analisis(cid, proveedor="gemini", modelo="gemini-2.5-flash")["id"])
        repo.registrar_seccion_ia(
            aid,
            "propuesta",
            "lista",
            contenido={"resumen": "Sin cambios.", "ajustes": []},
            proveedor="gemini",
            modelo="gemini-2.5-flash",
        )
        repo.cerrar_analisis(aid, "completo")
        propuestas_repo.guardar_propuestas(
            repo.conexion,
            cid,
            1,
            [
                {
                    "origen": "analisis",
                    "grupo": "g0",
                    "objetivo": "bonos_usd",
                    "tipo_objetivo": "clase",
                    "pedido_pp": 3.0,
                    "aplicable_pp": 3.0,
                    "motivo": "Cobertura por {{ar.ccl.valor}}.",
                    "evidencia": [{"id": "ar.ccl.valor", "tipo": "marca", "titulo": "Dólar CCL"}],
                    "estado": "aplicable",
                    "limite": None,
                }
            ],
        )
        return cid, 1
    finally:
        repo.cerrar()


def test_consultar_privacidad_y_propuesta_consulta(tmp_path: Path) -> None:
    bd = tmp_path / "inversor.db"
    cid, ver = _sembrar_base_consulta(bd)
    repo = RepositorioSQLite.abrir(bd)
    try:
        pasarela = _PasarelaConsultorSimulada(
            {
                "parrafos": ["Con {{ar.ccl.valor}} conviene sumar cobertura en dólares sin pasar los límites."],
                "ajustes": [
                    {
                        "grupo": "c1",
                        "objetivo": "bonos_usd",
                        "delta_pp": 12.0,
                        "motivo": "Subir bonos en dólares por {{ar.ccl.valor}}.",
                        "evidencia": ["ar.ccl.valor"],
                    }
                ],
            }
        )
        res = consulta_ia.consultar(
            repo,
            pasarela,
            corrida_id=cid,
            analisis_version=ver,
            chip="cobertura_dolar",
            pregunta_saneada="Evaluá priorizar cobertura en dólares.",
        )
        assert len(pasarela.pedidos) == 1
        pedido = pasarela.pedidos[0]
        assert pedido.tarea == TipoTarea.CONSULTOR
        todo_texto = "\n".join(m.texto for m in pedido.mensajes)
        for secreto in ("7654321", "7.654.321", "4321", "87654", "87.654", "balanz"):
            assert secreto not in todo_texto

        assert res["parrafos"]
        assert "1450" in res["parrafos"][0] or "1.450" in res["parrafos"][0]
        todas = repo.listar_propuestas_ia(cid, ver)
        consultas_props = [p for p in todas if p["origen"] == "consulta"]
        assert len(consultas_props) == 1
        assert consultas_props[0]["consulta_id"] == res["consulta_id"]
        assert consultas_props[0]["estado"] == "acotada"
        assert consultas_props[0]["aplicable_pp"] < 12.0
    finally:
        repo.cerrar()


def test_consultar_chip_solo_explica_prohibe_ajustes(tmp_path: Path) -> None:
    bd = tmp_path / "inversor.db"
    cid, ver = _sembrar_base_consulta(bd)
    repo = RepositorioSQLite.abrir(bd)
    try:
        pasarela = _PasarelaConsultorSimulada(
            {"parrafos": ["El mayor riesgo hoy es la concentración externa."], "ajustes": []}
        )
        res = consulta_ia.consultar(
            repo,
            pasarela,
            corrida_id=cid,
            analisis_version=ver,
            chip="riesgo_principal",
            pregunta_saneada="¿Cuál es el mayor riesgo hoy?",
        )
        assert len(pasarela.pedidos) == 1
        esq = pasarela.pedidos[0].esquema or {}
        assert esq["properties"]["ajustes"]["maxItems"] == 0
        todas = repo.listar_propuestas_ia(cid, ver)
        assert not [p for p in todas if p["origen"] == "consulta"]
        assert res["propuestas_creadas"] == 0
    finally:
        repo.cerrar()


def test_api_consultas_y_calidad(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    datos_dir = tmp_path / "datos"
    datos_dir.mkdir(parents=True, exist_ok=True)
    bd = datos_dir / "inversor.db"
    cid, _ver = _sembrar_base_consulta(bd)
    ant_datos = rutas.DATOS
    rutas.DATOS = datos_dir
    try:
        pasarela = _PasarelaConsultorSimulada(
            {
                "parrafos": ["Conviene ajustar ponderación gradualmente."],
                "ajustes": [
                    {
                        "grupo": "c2",
                        "objetivo": "bonos_usd",
                        "delta_pp": 2.0,
                        "motivo": "Respaldo {{ar.ccl.valor}}.",
                        "evidencia": ["ar.ccl.valor"],
                    }
                ],
            }
        )

        def _ejec_consulta(repo_tr, ctx):
            opts = getattr(ctx, "opts", {})
            return consulta_ia.consultar(
                repo_tr,
                pasarela,
                corrida_id=int(opts["corrida_id"]),
                analisis_version=opts.get("analisis_version"),
                chip=opts.get("chip"),
                pregunta_saneada=str(opts["pregunta_saneada"]),
                consulta_id=int(opts["consulta_id"]),
                paso_cb=lambda p, e, d=None: ctx.paso(p, e, espera=d or p),
                cancelado_cb=ctx.cancelado,
            )

        gestor = GestorTrabajos(
            lambda: RepositorioSQLite.abrir(bd),
            ejecutor_consulta_ia=_ejec_consulta,
        )
        app = crear_app(puerto=8774, abrir_repo=lambda: RepositorioSQLite.abrir(bd), gestor=gestor)
        cliente = TestClient(app, base_url="http://127.0.0.1:8774")
        cab = {
            "Host": "127.0.0.1:8774",
            "Origin": "http://127.0.0.1:8774",
            "Sec-Fetch-Site": "same-origin",
            "X-Inversor": "1",
        }
        assert (
            cliente.post(
                "/api/v1/sesion", json={"k": app.state.inversor.sesion.secreto_inicial}, headers=cab
            ).status_code
            == 204
        )

        monkeypatch.setattr("inversor.api.dependencias.crear_pasarela_ia", lambda *_a, **_kw: pasarela)

        # GET inicial
        r_list = cliente.get(f"/api/v1/decidir/consultas?corrida_id={cid}", headers=cab)
        assert r_list.status_code == 200
        body_list = r_list.json()
        assert 1 <= len(body_list["chips"]) <= 5

        # Rechazo de privacidad 422 sin enviar nada a pasarela
        r_priv = cliente.post(
            "/api/v1/decidir/consultas",
            json={"corrida_id": cid, "pregunta": "Si pongo $ 2.500.000 en bonos?"},
            headers=cab,
        )
        assert r_priv.status_code == 422
        assert r_priv.json()["codigo"] == "privacidad_pregunta"
        assert len(pasarela.pedidos) == 0

        # Consulta válida -> 202 y esperar trabajo en carril IA
        r_ok = cliente.post(
            "/api/v1/decidir/consultas",
            json={"corrida_id": cid, "chip": "cobertura_dolar", "pregunta": "Priorizar cobertura en dólares"},
            headers=cab,
        )
        assert r_ok.status_code == 202
        creado = r_ok.json()
        assert gestor.esperar(creado["trabajo_id"], timeout=5.0)
        assert len(pasarela.pedidos) == 1

        r_det = cliente.get(f"/api/v1/decidir/consultas/{creado['consulta_id']}", headers=cab)
        assert r_det.status_code == 200
        det = r_det.json()
        assert det["estado"] == "lista"
        assert det["propuestas_creadas"] >= 1

        r_props = cliente.get(f"/api/v1/decidir/propuestas?corrida_id={cid}", headers=cab)
        assert any(p["origen"] == "consulta" for p in r_props.json()["propuestas"])

        # Calidad e indicador >30% sin_respaldo + costo_usd=None sin precio
        repo = RepositorioSQLite.abrir(bd)
        try:
            ahora_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            repo.registrar_llamada_ia_v3(
                momento=ahora_iso,
                trabajo_id=None,
                proveedor="local",
                modelo="qwen3:8b",
                nivel="local",
                tarea="consultor",
                seccion=None,
                estado="ok",
                tipo_error=None,
                http_estado=None,
                intento=1,
                respaldo_de=None,
                desde_cache=False,
                latencia_ms=100,
                primer_token_ms=20,
                tokens_entrada=100,
                tokens_salida=50,
                entrada_cacheada=0,
                busquedas=0,
                costo_usd=0.0,
                corrida_id=cid,
            )
            # Agregar 2 propuestas sin_respaldo para superar el 30% en análisis v1
            propuestas_repo.guardar_propuestas(
                repo.conexion,
                cid,
                1,
                [
                    {
                        "origen": "analisis",
                        "grupo": "g_mal1",
                        "objetivo": "energia",
                        "tipo_objetivo": "clase",
                        "pedido_pp": 2.0,
                        "aplicable_pp": 0.0,
                        "motivo": "Sin fuente.",
                        "evidencia": [],
                        "estado": "sin_respaldo",
                    },
                    {
                        "origen": "analisis",
                        "grupo": "g_mal2",
                        "objetivo": "refugio",
                        "tipo_objetivo": "clase",
                        "pedido_pp": 2.0,
                        "aplicable_pp": 0.0,
                        "motivo": "Sin fuente 2.",
                        "evidencia": [],
                        "estado": "sin_respaldo",
                    },
                ],
            )
        finally:
            repo.cerrar()

        r_cal = cliente.get("/api/v1/ia/calidad?meses=3", headers=cab)
        assert r_cal.status_code == 200
        cal = r_cal.json()
        assert cal["alerta_sin_respaldo"] is True
        fila_local = next(f for f in cal["por_proveedor_rol"] if f["proveedor"] == "local")
        assert fila_local["costo_usd"] is None

        # Tope agotado -> 409
        pasarela.tope_agotado = True
        r_tope = cliente.post(
            "/api/v1/decidir/consultas",
            json={"corrida_id": cid, "pregunta": "¿Cuál es el mayor riesgo hoy?"},
            headers=cab,
        )
        assert r_tope.status_code == 409
        assert r_tope.json()["codigo"] == "tope_mensual"
    finally:
        rutas.DATOS = ant_datos
        gestor.cerrar()
