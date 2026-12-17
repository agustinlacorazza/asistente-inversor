"""Pruebas de integración de `GET /api/v1/ia/estimacion`, SSE `ia_avance` y `linea_tiempo` (E32)."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import pytest
from fastapi.testclient import TestClient
from inversor.adaptadores.base import RepositorioSQLite, observatorio_repo
from inversor.adaptadores.base.telemetria_repo import registrar_llamada_ia_v3
from inversor.api import dependencias as deps
from inversor.api.app import crear_app
from inversor.aplicacion.trabajos import GestorTrabajos
from inversor.dominio.observatorio.documento import DocumentoNormalizado, construir_huella_contenido
from inversor.nucleo import rutas
from inversor.nucleo.fechas import ZONA
from inversor.nucleo.huella import huella_json


@pytest.fixture()
def entorno_estimacion(tmp_path: Path):
    datos_dir = tmp_path / "datos"
    datos_dir.mkdir(parents=True, exist_ok=True)
    bd = datos_dir / "inversor.db"
    repo = RepositorioSQLite.abrir(bd)
    # Sembrar un dossier con 2 ejes para tener lectores del Observatorio en el plan
    doc = DocumentoNormalizado(
        fuente="bcra_comunicaciones_a",
        origen="feed",
        url="https://www.bcra.gob.ar/doc-est",
        url_segura=True,
        huella_url=huella_json({"u": "https://www.bcra.gob.ar/doc-est"}),
        titulo="El BCRA compró divisas",
        resumen="Compra de reservas.",
        texto="El BCRA compró USD 100 millones.",
        idioma="es",
        ambito="nacional",
        oficial=True,
        publicado=datetime(2026, 12, 16, 10, 0, tzinfo=ZONA),
        marcas=(),
        huella_contenido=construir_huella_contenido("t", "r", "x"),
    )
    observatorio_repo.guardar_lote_fuente(
        repo.conexion, [(doc, {"ejes": ["dolar", "inflacion"], "instrumentos": []})], version_clasificador="v1"
    )
    with repo.conexion:
        repo.conexion.execute(
            "INSERT INTO corridas (id, fecha, creado, estado, json, aprobada) "
            "VALUES (1, '2026-12-16', '2026-12-16T10:00:00Z', 'ok', '{\"fecha\": \"2026-12-16\"}', NULL)"
        )
    observatorio_repo.guardar_dossier(
        repo.conexion,
        {
            "perfil": "normal",
            "huella": "h-est-1",
            "desde": "2026-12-01",
            "hasta": "2026-12-16",
            "version_clasificador": "v1",
            "version_dossier": "v1",
            "documentos": 1,
            "fuentes": 1,
            "ejes": {
                "AR-MON": {"nombre": "Monetario", "bloque_texto": "El BCRA compró reservas. " * 20},
                "AR-INF": {"nombre": "Inflación", "bloque_texto": "La inflación núcleo bajó. " * 20},
            },
            "agenda": [],
        },
        corrida_id=1,
        ahora_iso="2026-12-16T10:10:00Z",
    )
    repo.cerrar()

    ant_datos = rutas.DATOS
    rutas.DATOS = datos_dir
    try:
        app = crear_app(puerto=8766, abrir_repo=lambda: RepositorioSQLite.abrir(bd))
        cliente = TestClient(app, base_url="http://127.0.0.1:8766")
        cab = {
            "Host": "127.0.0.1:8766",
            "Origin": "http://127.0.0.1:8766",
            "Sec-Fetch-Site": "same-origin",
            "X-Inversor": "1",
        }
        res_ses = cliente.post("/api/v1/sesion", json={"k": app.state.inversor.sesion.secreto_inicial}, headers=cab)
        assert res_ses.status_code == 204
        yield {"cliente": cliente, "cab": cab, "bd": bd, "app": app}
    finally:
        rutas.DATOS = ant_datos


def test_endpoint_estimacion_ia_prior_calibrado_cpu_y_razonamiento(entorno_estimacion) -> None:
    c: TestClient = entorno_estimacion["cliente"]
    cab = entorno_estimacion["cab"]
    bd: Path = entorno_estimacion["bd"]

    with mock.patch.object(deps, "perfil_hardware_local_rapido", return_value="cpu_estandar"):
        r_cpu = c.get("/api/v1/ia/estimacion?proveedor=local&modelo=qwen3:14b", headers=cab)
    assert r_cpu.status_code == 200
    d_cpu = r_cpu.json()
    assert d_cpu["proveedor"] == "local"
    assert d_cpu["modelo"] == "qwen3:14b"
    assert d_cpu["perfil_hardware"] == "cpu_estandar"
    assert d_cpu["origen"] == "prior_hardware"
    assert d_cpu["es_modelo_razonador"] is True
    assert d_cpu["advertencia_cpu"] is not None
    assert d_cpu["nota_razonamiento"] is not None
    assert d_cpu["p85_segundos"] > d_cpu["p50_segundos"] > 0
    assert d_cpu["desglose"]["lectores_observatorio"] == 2
    assert len(d_cpu["etapas"]) >= 5

    # Registrar 5 muestras reales en llamadas_ia y verificar que cambia a calibrado
    repo = RepositorioSQLite.abrir(bd)
    try:
        for i in range(5):
            registrar_llamada_ia_v3(
                repo.conexion,
                momento=datetime(2026, 12, 16, 12, i, tzinfo=timezone.utc).isoformat(),
                trabajo_id="t-hist",
                proveedor="local",
                modelo="qwen3:14b",
                nivel="local",
                tarea="lector_noticias",
                seccion=None,
                estado="ok",
                tipo_error=None,
                http_estado=200,
                intento=1,
                respaldo_de=None,
                desde_cache=False,
                latencia_ms=20000,
                primer_token_ms=400,
                tokens_entrada=2000,
                tokens_salida=1200,
                entrada_cacheada=0,
                busquedas=0,
                costo_usd=0.0,
            )
    finally:
        repo.cerrar()

    with mock.patch.object(deps, "perfil_hardware_local_rapido", return_value="gpu_alta"):
        r_cal = c.get("/api/v1/ia/estimacion?proveedor=local&modelo=qwen3:14b", headers=cab)
    assert r_cal.status_code == 200
    d_cal = r_cal.json()
    assert d_cal["origen"] == "calibrado"
    assert d_cal["muestras_equipo"] == 5
    assert "5 ejecuciones" in d_cal["nota_transparencia"]
    assert d_cal["advertencia_cpu"] is None


def test_gestor_trabajos_persiste_linea_tiempo_y_emite_ia_avance_ponderado(tmp_path: Path) -> None:
    bd = tmp_path / "trab.db"
    RepositorioSQLite.abrir(bd).cerrar()
    eventos_emitidos: list[dict] = []

    def _ej_ia(repo_arg, ctx) -> dict:
        ctx.ia_avance(
            "lector_noticias",
            seccion=None,
            proveedor="local",
            modelo="qwen3:14b",
            tokens_salida=1100,
            palabras=700,
            transcurrido_ms=22000,
            extra={
                "paso_indice": 1,
                "pasos_totales_estimados": 6,
                "progreso_ponderado": 0.35,
                "eta_p50_segundos": 180,
                "eta_p85_segundos": 240,
                "etiqueta_eta": "~3–4 min restantes",
                "detalle_subpaso": "Observatorio: eje 1/2 (AR-MON)",
                "etapas": [
                    {
                        "id": "observatorio_lectores",
                        "etiqueta": "Lectura del Observatorio",
                        "orden": 1,
                        "estado": "en_curso",
                        "pasos_hechos": 1,
                        "pasos_totales": 2,
                        "duracion_estimada_s": 50,
                        "duracion_real_ms": None,
                    }
                ],
            },
        )
        snap_final = {
            "proveedor": "local",
            "modelo": "qwen3:14b",
            "perfil_hardware": "gpu_alta",
            "origen": "prior_hardware",
            "p50_segundos": 240,
            "p85_segundos": 320,
            "etiqueta_rango": "4 a 5 minutos",
            "paso_indice": 6,
            "pasos_totales_estimados": 6,
            "progreso_ponderado": 1.0,
            "eta_p50_segundos": 0,
            "eta_p85_segundos": 0,
            "etiqueta_eta": "Finalizado",
            "transcurrido_total_ms": 48000,
            "etapas": [
                {
                    "id": "observatorio_lectores",
                    "etiqueta": "Lectura del Observatorio",
                    "orden": 1,
                    "estado": "hecha",
                    "pasos_hechos": 2,
                    "pasos_totales": 2,
                    "duracion_estimada_s": 50,
                    "duracion_real_ms": 48000,
                }
            ],
        }
        import json

        ctx.detalle(
            "linea_tiempo",
            "Línea de tiempo IA completada (48 s)",
            avance=1.0,
            metricas={"snapshot_json": json.dumps(snap_final, ensure_ascii=False)},
        )
        return {"corrida_id": 1, "analisis_version": 1}

    gestor = GestorTrabajos(
        lambda: RepositorioSQLite.abrir(bd),
        ejecutor_calculo=lambda repo_a, ctx: {"corrida_id": 1},
        ejecutor_ia=_ej_ia,
    )
    try:
        res = gestor.lanzar("informe_mensual", {"descargar": False, "ia": "local"})
        aid = res["analisis_trabajo_id"]
        assert aid is not None
        cola, hist = gestor.suscribir(aid)
        assert gestor.esperar(aid, timeout=10.0)
        while not cola.empty():
            eventos_emitidos.append(cola.get_nowait())
        eventos_emitidos.extend(hist)

        avances = [e for e in eventos_emitidos if e["tipo"] == "ia_avance"]
        assert len(avances) == 1
        assert avances[0]["datos"]["progreso_ponderado"] == pytest.approx(0.35)
        assert avances[0]["datos"]["etiqueta_eta"] == "~3–4 min restantes"

        detalle = gestor.leer_trabajo_con_progreso(aid)
        assert detalle is not None
        assert detalle["linea_tiempo"] is not None
        assert detalle["linea_tiempo"]["transcurrido_total_ms"] == 48000
        assert detalle["linea_tiempo"]["etapas"][0]["estado"] == "hecha"
    finally:
        gestor.cerrar(esperar=True)


def test_pasarela_timeout_adaptativo_solo_local(tmp_path: Path) -> None:
    from inversor.adaptadores.ia.pasarela.pasarela import PasarelaUnificada
    from inversor.adaptadores.ia.proveedores.simulado import ProveedorSimulado
    from inversor.aplicacion.modelos_ia import Capacidades, Mensaje, PedidoLLM, TipoTarea
    from inversor.config.carga import config as cargar_config
    from inversor.config.modelos_ia import ConfigIA, Destino, Ruta

    bd = tmp_path / "pas_local.db"
    RepositorioSQLite.abrir(bd).cerrar()
    cfg = ConfigIA.model_validate(cargar_config("ia"))
    cfg_copia = cfg.model_copy(deep=True)
    cfg_copia.proveedores["local"].activo = True
    cfg_copia.proveedores["local"].modelo_principal = "qwen3:14b"
    cfg_copia.rutas[TipoTarea.LECTOR_NOTICIAS] = Ruta(destinos=[Destino(proveedor="local", modelo="principal")])
    cfg_copia.respaldo_general = ["local"]

    plazos_recibidos: list[float] = []

    class _EspiaLocal(ProveedorSimulado):
        def __init__(self) -> None:
            super().__init__(
                "local",
                datos_ok={"hechos": []},
                capacidades_modelo=Capacidades(
                    salida_estructurada=True,
                    busqueda_web=False,
                    cache_prompt=False,
                    razonamiento=True,
                    transmision=False,
                ),
            )

        def generar(self, modelo: str, pedido: PedidoLLM, plazo_s: float):
            plazos_recibidos.append(plazo_s)
            return super().generar(modelo, pedido, plazo_s)

    pasarela = PasarelaUnificada(
        config=cfg_copia,
        proveedores={"local": _EspiaLocal()},
        claves={},
        origenes_claves={},
        repo_factory=lambda: RepositorioSQLite.abrir(bd),
        perfil_hw_local="cpu_estandar",
    )
    pedido = PedidoLLM(
        tarea=TipoTarea.LECTOR_NOTICIAS,
        mensajes=[Mensaje(rol="usuario", texto="Analizá")],
        esquema={
            "type": "object",
            "properties": {"hechos": {"type": "array", "items": {"type": "string"}}},
            "required": ["hechos"],
            "additionalProperties": False,
        },
        herramienta="entregar_hechos",
        plazo_s=90.0,
    )
    pasarela.generar(pedido)
    assert len(plazos_recibidos) == 1
    assert 268.0 <= plazos_recibidos[0] <= 270.0
