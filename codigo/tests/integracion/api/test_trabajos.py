"""Pruebas de dos carriles de trabajos, eventos, latidos y vigilante (`14` §4, `16` D-10, D-11, D-17)."""

from __future__ import annotations

import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

import pytest
from inversor.adaptadores.base import RepositorioSQLite, trabajos_repo
from inversor.api import servidor
from inversor.aplicacion.trabajos import (
    CarrilOcupado,
    GestorTrabajos,
    TrabajoEstadoInvalido,
)
from inversor.nucleo import rutas
from inversor.nucleo.errores import RegistroNoEncontrado
from tests import base_de_prueba
from tests.seguridad._helpers_api import canjear_sesion, pedir_http


class RelojManual:
    def __init__(self, inicio: datetime | None = None) -> None:
        self.actual = inicio or datetime(2026, 12, 8, 15, 0, 0, tzinfo=timezone.utc)
        self.cerrojo = threading.Lock()

    def ahora(self) -> datetime:
        with self.cerrojo:
            return self.actual

    def avanzar(self, segundos: float) -> datetime:
        with self.cerrojo:
            self.actual = self.actual + timedelta(seconds=segundos)
            return self.actual


def _abrir_repo_en(db_path: Path):
    return lambda: RepositorioSQLite.abrir(db_path)


def test_dos_carriles_informe_listo_antes_que_ia_lenta_y_409_sin_crear_filas(tmp_path: Path):
    db_path = tmp_path / "trabajos.db"
    ia_empezo = threading.Event()
    ia_puede_seguir = threading.Event()

    def correr_calculo(repo, ctx):
        ctx.paso("descarga", "empieza")
        ctx.detalle("descarga", "Descargando 1 de 1", avance=1.0, metricas={"series": 1})
        ctx.paso("descarga", "termina", duracion_ms=10)
        return {"corrida_id": 101}

    def correr_ia(repo, ctx):
        ctx.paso("analista_mundo", "empieza")
        ia_empezo.set()
        assert ia_puede_seguir.wait(timeout=5.0)
        ctx.seccion_lista("mundo", 1, "lista")
        ctx.paso("analista_mundo", "termina", duracion_ms=20)
        return {"corrida_id": 101, "analisis_version": 1}

    gestor = GestorTrabajos(
        _abrir_repo_en(db_path),
        ejecutor_calculo=correr_calculo,
        ejecutor_ia=correr_ia,
        intervalo_latido_s=0.05,
        intervalo_vigilante_s=0.05,
    )
    try:
        creado = gestor.lanzar("informe_mensual", {"descargar": True, "ia": "gemini"})
        assert creado["trabajo_id"]
        assert creado["analisis_trabajo_id"]

        assert ia_empezo.wait(timeout=3.0), "La IA debía arrancar después del cálculo"
        # El trabajo de cálculo ya debe haber terminado aunque la IA siga corriendo
        repo_check = RepositorioSQLite.abrir(db_path)
        try:
            t_calc = repo_check.leer_trabajo(creado["trabajo_id"])
            t_ia = repo_check.leer_trabajo(creado["analisis_trabajo_id"])
            assert t_calc["estado"] == "terminado"
            assert t_calc["corrida_id"] == 101
            assert t_ia["estado"] in ("en_cola", "corriendo")

            # D-17: pedir otro informe con IA cuando el carril ia está ocupado responde CarrilOcupado y NO crea filas
            antes = len(repo_check.listar_trabajos(limite=50))
        finally:
            repo_check.cerrar()

        with pytest.raises(CarrilOcupado) as exc:
            gestor.lanzar("informe_mensual", {"descargar": False, "ia": "gemini"})
        assert exc.value.trabajo_id == creado["analisis_trabajo_id"]

        repo_check = RepositorioSQLite.abrir(db_path)
        try:
            assert len(repo_check.listar_trabajos(limite=50)) == antes
        finally:
            repo_check.cerrar()

        ia_puede_seguir.set()
        gestor.esperar(creado["analisis_trabajo_id"], timeout=3.0)
        repo_check = RepositorioSQLite.abrir(db_path)
        try:
            t_ia_fin = repo_check.leer_trabajo(creado["analisis_trabajo_id"])
            assert t_ia_fin["estado"] == "terminado"
            assert t_ia_fin["analisis_id"] == 1
        finally:
            repo_check.cerrar()
    finally:
        ia_puede_seguir.set()
        gestor.cerrar(esperar=True)


def test_padre_fallido_cancela_analisis_encadenado_d17(tmp_path: Path):
    db_path = tmp_path / "fallo_padre.db"

    def calculo_que_falla(repo, ctx):
        raise RuntimeError("Falla simulada de cálculo")

    gestor = GestorTrabajos(
        _abrir_repo_en(db_path),
        ejecutor_calculo=calculo_que_falla,
        ejecutor_ia=lambda repo, ctx: {"corrida_id": 1, "analisis_version": 1},
    )
    try:
        creado = gestor.lanzar("informe_mensual", {"descargar": False, "ia": "claude"})
        gestor.esperar(creado["trabajo_id"], timeout=3.0)
        gestor.esperar(creado["analisis_trabajo_id"], timeout=3.0)

        repo = RepositorioSQLite.abrir(db_path)
        try:
            padre = repo.leer_trabajo(creado["trabajo_id"])
            hijo = repo.leer_trabajo(creado["analisis_trabajo_id"])
            assert padre["estado"] == "fallido"
            assert hijo["estado"] == "cancelado"
            assert hijo["error"] == "padre_fallido"
        finally:
            repo.cerrar()
    finally:
        gestor.cerrar(esperar=True)


def test_reinicio_marca_interrumpido_y_poda_ultimos_50_eventos(tmp_path: Path):
    db_path = tmp_path / "reinicio.db"
    repo = RepositorioSQLite.abrir(db_path)
    try:
        # 55 trabajos del mismo tipo con un evento cada uno
        for idx in range(55):
            tid = f"job-{idx:03d}"
            repo.crear_trabajo(tid, "planes", "calculo", {})
            repo.agregar_evento_trabajo(tid, 1, "paso", "planes", {"estado": "empieza", "duracion_ms": None})
            repo.actualizar_trabajo(tid, estado="corriendo" if idx == 54 else "terminado")
    finally:
        repo.cerrar()

    gestor = GestorTrabajos(_abrir_repo_en(db_path))
    try:
        repo2 = RepositorioSQLite.abrir(db_path)
        try:
            ultimo = repo2.leer_trabajo("job-054")
            assert ultimo["estado"] == "interrumpido"
            restantes = repo2.conexion.execute("SELECT COUNT(DISTINCT trabajo_id) FROM eventos_trabajo").fetchone()[0]
            assert restantes <= 50
            # La fila en trabajos no se borra nunca (D-11)
            assert len(repo2.listar_trabajos(limite=100)) == 55
        finally:
            repo2.cerrar()
    finally:
        gestor.cerrar(esperar=True)


def test_latidos_transitorios_aviso_esperado_y_corte_colgado_con_reloj_falso(tmp_path: Path):
    db_path = tmp_path / "vigilante.db"
    reloj = RelojManual()
    paso_iniciado = threading.Event()
    liberar = threading.Event()

    def calculo_lento(repo, ctx):
        ctx.paso("descarga", "empieza", espera="BCRA", esperado_ms=5000, maximo_ms=10000)
        paso_iniciado.set()
        liberar.wait(timeout=3.0)
        return {"corrida_id": 1}

    gestor = GestorTrabajos(
        _abrir_repo_en(db_path),
        ejecutor_calculo=calculo_lento,
        reloj=reloj,
        intervalo_latido_s=0.02,
        intervalo_vigilante_s=0.02,
        latido_silencio_s=2.0,
    )
    try:
        creado = gestor.lanzar("informe_mensual", {"descargar": True})
        tid = creado["trabajo_id"]
        cola, historial = gestor.suscribir(tid)
        try:
            assert paso_iniciado.wait(timeout=2.0)

            # Avanzar 2.5 s -> debe emitir latido transitorio (orden=None, NO va a DB)
            reloj.avanzar(2.5)
            latido = None
            for _ in range(30):
                ev = cola.get(timeout=1.0)
                if ev["tipo"] == "latido":
                    latido = ev
                    break
            assert latido is not None
            assert latido["orden"] is None

            # Avanzar por encima del esperado (5s -> 7.5s total) -> aviso
            reloj.avanzar(4.0)
            aviso = None
            for _ in range(30):
                ev = cola.get(timeout=1.0)
                if ev["tipo"] == "aviso":
                    aviso = ev
                    break
            assert aviso is not None
            assert "normal" in aviso["datos"]["texto"].lower()

            # Avanzar por encima del máximo (10s -> 12.5s total) -> colgado
            reloj.avanzar(6.0)
            fin = None
            for _ in range(40):
                ev = cola.get(timeout=1.0)
                if ev["tipo"] == "fin":
                    fin = ev
                    break
            assert fin is not None
            assert fin["datos"]["estado"] == "colgado"
        finally:
            gestor.desuscribir(tid, cola)

        repo = RepositorioSQLite.abrir(db_path)
        try:
            job = repo.leer_trabajo(tid)
            assert job["estado"] == "colgado"
            eventos_db = trabajos_repo.listar_eventos(repo.conexion, tid)
            # Ningún latido ni ia_avance se persiste en eventos_trabajo (D-10)
            assert all(e["tipo"] not in ("latido", "ia_avance") for e in eventos_db)
        finally:
            repo.cerrar()
    finally:
        liberar.set()
        gestor.cerrar(esperar=True)


def test_cancelar_trabajo_terminado_lanza_estado_invalido_y_desconocido_404(tmp_path: Path):
    db_path = tmp_path / "cancelar.db"
    gestor = GestorTrabajos(
        _abrir_repo_en(db_path),
        ejecutor_calculo=lambda repo, ctx: {"corrida_id": 7},
    )
    try:
        creado = gestor.lanzar("planes", {})
        gestor.esperar(creado["trabajo_id"], timeout=3.0)
        with pytest.raises(TrabajoEstadoInvalido):
            gestor.cancelar(creado["trabajo_id"])
        with pytest.raises(RegistroNoEncontrado):
            gestor.cancelar("inexistente")
    finally:
        gestor.cerrar(esperar=True)


def test_sse_acepta_seccion_parcial_y_fallida_con_motivo_y_omite_evento_invalido(tmp_path: Path):
    import json

    from inversor.api import dependencias as deps

    datos = tmp_path / "datos"
    informes = tmp_path / "informes"
    base_de_prueba.crear(datos / "inversor.db").close()

    with (
        mock.patch.object(rutas, "DATOS", datos),
        mock.patch.object(rutas, "INFORMES", informes),
    ):
        repo = RepositorioSQLite.abrir(datos / "inversor.db")
        try:
            cid = deps.correr_mensual(repo, ia=False, actualizar_datos=False, log=lambda _: None, guardar=True)[
                "corrida"
            ]
        finally:
            repo.cerrar()

        def trabajo_con_parcial_y_fallo(repo, ctx):
            ctx.seccion_lista("vision", 1, "parcial")
            ctx._gestor.emitir_evento(
                ctx.trabajo_id,
                "seccion_lista",
                "seccion:resumen",
                {
                    "seccion": "resumen",
                    "version": 1,
                    "estado": "fallida",
                    "nivel": "error",
                    "motivo": "timeout",
                    "texto": "No se pudo generar la sección por tiempo agotado.",
                },
            )
            # Evento legado/inválido persistido en historial no debe cortar el flujo SSE ni impedir recibir `fin`.
            ctx._gestor.emitir_evento(
                ctx.trabajo_id,
                "detalle",
                "legado",
                {"estado": "desconocido_para_detalle"},
            )
            return {"corrida_id": cid, "analisis_version": 1}

        with mock.patch.object(servidor, "_ejecutor_ia_defecto", side_effect=trabajo_con_parcial_y_fallo):
            srv = servidor.servir(puerto=0, abrir_navegador=False)
            try:
                puerto = srv.server_address[1]
                cookie = canjear_sesion(puerto, srv.secreto_arranque)

                st, _, body = pedir_http(
                    puerto,
                    "POST",
                    f"/api/v1/informes/{cid}/analisis",
                    cuerpo={"proveedor": "local", "forzar": True},
                    cookie=cookie,
                )
                assert st == 202
                tid = json.loads(body)["trabajo_id"]
                srv.gestor.esperar(tid, timeout=3.0)

                st_sse, _, body_sse = pedir_http(
                    puerto,
                    "GET",
                    f"/api/v1/trabajos/{tid}/eventos",
                    cookie=cookie,
                )
                assert st_sse == 200
                sse_txt = body_sse.decode("utf-8")
                assert "event: seccion_lista" in sse_txt
                assert '"estado": "parcial"' in sse_txt
                assert '"estado": "fallida"' in sse_txt
                assert '"motivo": "timeout"' in sse_txt
                assert "event: fin" in sse_txt
                assert '"estado": "terminado"' in sse_txt
            finally:
                srv.apagar()
