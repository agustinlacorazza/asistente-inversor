"""Pruebas de contrato de evidencia, recortes estructurados, migración 17 y propuestas_ia (v4 Fase 2)."""

from __future__ import annotations

import copy
import sqlite3
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
from inversor.adaptadores.base import RepositorioSQLite
from inversor.adaptadores.base.migraciones import MIGRACIONES
from inversor.api.app import crear_app
from inversor.aplicacion import analisis_ia, evaluacion_ia
from inversor.aplicacion.evidencia import construir_catalogo, validar_ajuste
from inversor.aplicacion.modelos_ia import Nivel, PedidoLLM, RespuestaLLM, Uso
from inversor.aplicacion.trabajos import GestorTrabajos
from inversor.config.carga import perfil as cargar_perfil
from inversor.dominio.cartera.asignacion import construir, construir_detallado


def _tesis_ejemplo() -> dict[str, Any]:
    return {
        "panorama": {"nacional": "Calma.", "internacional": "Calma."},
        "ejes": [
            {
                "eje": "AR-MON",
                "estado": "mejora",
                "conviccion": "alta",
                "lectura": "Tasas ordenadas.",
                "a_favor": [],
                "en_contra": [],
                "cambiaria_mi_vision": "Salto inflacionario.",
            },
            {
                "eje": "AR-INF",
                "estado": "estable",
                "conviccion": "media",
                "lectura": "Desinflación gradual.",
                "a_favor": [],
                "en_contra": [],
                "cambiaria_mi_vision": "Suba del IPC.",
            },
        ],
        "escenarios": [],
        "senales": [],
    }


def _hechos_ejemplo() -> list[dict[str, Any]]:
    return [
        {
            "codigo": "H-AR-MON-0003",
            "eje": "AR-MON",
            "afirmacion": "El BCRA redujo los encajes al 15%.",
            "confianza": "alta",
            "fecha_hecho": "2026-12-10",
            "citas": [],
        },
        {
            "codigo": "AR-INF.1",
            "eje": "AR-INF",
            "afirmacion": "El IPC mensual desaceleró al 2,2%.",
            "confianza": "media",
            "fecha_hecho": "2026-12-09",
            "citas": [],
        },
    ]


def _disponibles_ejemplo() -> dict[str, tuple]:
    return {
        "ar.ccl.valor": ("$ 1.512", "Dólar CCL al 16/12"),
        "ar.riesgo.valor": ("807", "Riesgo país al 16/12"),
        "cartera.SPY.peso": ("20,0%", "peso sugerido de SPY"),
        "personal.tenencia_privada": ("$ 9.999.999", "Tenencia privada", True),
        "broker.saldo_privado": ("$ 123.456", "Saldo en broker", True),
    }


def test_catalogo_determinista_y_sin_marcas_privadas() -> None:
    cat1 = construir_catalogo(_tesis_ejemplo(), _hechos_ejemplo(), _disponibles_ejemplo())
    cat2 = construir_catalogo(
        copy.deepcopy(_tesis_ejemplo()),
        list(reversed(_hechos_ejemplo())),
        _disponibles_ejemplo(),
    )
    assert cat1.huella == cat2.huella
    assert cat1.ids_citables == cat2.ids_citables
    assert "personal.tenencia_privada" not in cat1.por_id
    assert "broker.saldo_privado" not in cat1.por_id
    assert "AR-MON" in cat1.por_id
    assert "H-AR-MON-0003" in cat1.por_id
    assert "ar.ccl.valor" in cat1.por_id


def test_normalizacion_evidencia_valida_y_rechaza_inventados() -> None:
    cat = construir_catalogo(
        _tesis_ejemplo(),
        _hechos_ejemplo(),
        {
            **_disponibles_ejemplo(),
            "ccl": ("$ 1.512", "Dólar CCL"),
        },
    )
    res_ok = validar_ajuste(
        {
            "objetivo": "bonos_usd",
            "delta_pp": 4.0,
            "motivo": "Ajuste por política monetaria.",
            "evidencia": ["AR_MON", "{{ ccl }}", "[[h-ar-mon-0003]]"],
        },
        cat,
    )
    assert res_ok.estado == "ok"
    assert res_ok.validos == ["AR-MON", "ccl", "H-AR-MON-0003"]
    assert res_ok.invalidos == []

    res_bad = validar_ajuste(
        {
            "objetivo": "bonos_usd",
            "delta_pp": 4.0,
            "motivo": "Dato sin respaldo {{inventado}} y [[H-999]].",
            "evidencia": ["{{inventado}}", "[[H-999]]"],
        },
        cat,
    )
    assert res_bad.estado == "sin_respaldo"
    assert res_bad.validos == []


def test_fallback_motivo_sin_campo_evidencia_es_aplicable() -> None:
    cat = construir_catalogo(_tesis_ejemplo(), _hechos_ejemplo(), _disponibles_ejemplo())
    res = validar_ajuste(
        {
            "objetivo": "bonos_usd",
            "delta_pp": 3.0,
            "motivo": "El eje AR-MON favorece duración corta.",
        },
        cat,
    )
    assert res.estado == "ok"
    assert "AR-MON" in res.validos


def test_construir_detallado_recortes_y_construir_identico() -> None:
    caso = evaluacion_ia.casos_evaluacion_fijos()[0]
    perfil = cargar_perfil()
    bonos = caso["bonos"]
    letras = caso["pesos"]["letras"]
    tend = {"XLE": False}
    ajustes = [
        {"objetivo": "bonos_usd", "delta_pp": 12.0, "motivo": "Mayor exposición a bonos"},
        {"objetivo": "INEXISTENTE", "delta_pp": 5.0, "motivo": "No existe"},
    ]

    filas_orig, rec_orig = construir(perfil, bonos, letras, tendencias=tend, ajustes=ajustes)
    filas_det, rec_det, detalle = construir_detallado(perfil, bonos, letras, tendencias=tend, ajustes=ajustes)
    assert filas_det == filas_orig
    assert rec_det == rec_orig

    bandas = [d for d in detalle if d["objetivo"] == "bonos_usd" and d["tipo"] == "banda_clase"]
    assert len(bandas) == 1
    assert bandas[0]["pedido_pp"] == 12.0
    assert bandas[0]["aplicado_pp"] == float(perfil["limites"]["banda_clase_pp"])
    fuera = [d for d in detalle if d["objetivo"] == "INEXISTENTE" and d["tipo"] == "fuera_de_cartera"]
    assert len(fuera) == 1
    assert fuera[0]["aplicado_pp"] == 0.0


class _PasarelaReparacionSpy:
    id = "gemini"
    proveedor_id = "gemini"

    def __init__(self, *, tope_agotado: bool = False) -> None:
        self.tope_agotado = tope_agotado
        self.pedidos: list[PedidoLLM] = []

    def generar(self, pedido: PedidoLLM) -> RespuestaLLM:
        self.pedidos.append(pedido)
        h = pedido.herramienta or ""
        if h == "entregar_informe":
            datos = {
                "ultimo_mes": "Riesgo país en {{ar.riesgo.valor}}.",
                "ultimo_anio": "CCL en {{ar.ccl.valor}}.",
                "claves": ["Calma."],
                "riesgos": ["Externo."],
                "fuentes": [],
            }
        elif h == "proponer":
            datos = {
                "ajustes": [
                    {
                        "objetivo": "bonos_usd",
                        "delta_pp": 12.0,
                        "motivo": "Subir bonos sin citar respaldo aún.",
                        "evidencia": [],
                        "grupo": "g1",
                    },
                    {
                        "objetivo": "pesos",
                        "delta_pp": -12.0,
                        "motivo": "Bajar pesos sin citar respaldo aún.",
                        "evidencia": [],
                        "grupo": "g1",
                    },
                ],
                "razonamiento": ["Rotación por tasa."],
                "riesgos": ["Riesgo general."],
            }
        elif h == "reparar_evidencia":
            datos = {
                "ajustes": [
                    {"indice": 0, "evidencia": ["{{ar.riesgo.valor}}"]},
                    {"indice": 1, "evidencia": ["inventado_invalido"]},
                ]
            }
        elif h == "revisar":
            datos = {"veredicto": "aprobar", "objeciones": []}
        elif h == "verificar":
            datos = {"correcto": True, "problemas": []}
        elif h == "explicar":
            datos = {"parrafos": ["Planes listos."]}
        elif h == "redactar_resumen":
            datos = {"resumen": ["Resumen en {{ar.ccl.valor}}."], "por_que": ["Por reglas."]}
        elif h == "redactar_region":
            datos = {"mes": "Estable {{ar.ccl.valor}}.", "anio": "Normal."}
        elif h == "redactar_vigilar":
            datos = {"que_vigilar": ["Seguir {{ar.riesgo.valor}}."]}
        elif h == "redactar_costos":
            datos = {"parrafos": ["Costos moderados."]}
        else:
            datos = {}
        return RespuestaLLM(
            datos=datos,
            texto=None,
            uso=Uso(entrada=100, salida=40),
            fuentes={},
            proveedor="gemini",
            modelo="gemini-simulado",
            nivel=Nivel.GRATUITO,
            latencia_ms=5,
        )


def test_reparacion_evidencia_unica_y_respeto_de_tope(tmp_path: Path) -> None:
    caso = dict(evaluacion_ia.casos_evaluacion_fijos()[0])
    caso["estado"] = "ok"
    perfil = cargar_perfil()

    repo = RepositorioSQLite.abrir(tmp_path / "evidencia.db")
    try:
        cid = repo.guardar_corrida(caso, [])
        eventos: list[dict[str, Any]] = []

        def avisar(tipo: str, paso: str, datos: dict[str, Any]) -> None:
            eventos.append({"tipo": tipo, "paso": paso, "datos": datos})

        pas_ok = _PasarelaReparacionSpy(tope_agotado=False)
        res = analisis_ia.ejecutar(repo, cid, caso, perfil, pas_ok, avisar=avisar, log=lambda _: None)

        reparaciones = [p for p in pas_ok.pedidos if p.herramienta == "reparar_evidencia"]
        assert len(reparaciones) == 1

        # Verificar que nunca aparezca el texto obsoleto de descarte
        sec_prop = next(s for s in res["secciones"] if s["seccion"] == "propuesta")
        assert "descartado: sin evidencia citada" not in str(sec_prop)

        # Persistidas las propuestas y emitidos los SSE propuesta_lista
        props = repo.listar_propuestas_ia(cid, res["version"])
        assert len(props) == 2
        por_obj = {p["objetivo"]: p for p in props}
        assert por_obj["bonos_usd"]["estado"] == "acotada"
        assert por_obj["pesos"]["estado"] == "sin_respaldo"
        assert any(ev["tipo"] == "propuesta_lista" for ev in eventos)

        # Con tope agotado, 0 pedidos de reparación
        pas_tope = _PasarelaReparacionSpy(tope_agotado=True)
        res2 = analisis_ia.ejecutar(repo, cid, caso, perfil, pas_tope, forzar=True, log=lambda _: None)
        assert [p for p in pas_tope.pedidos if p.herramienta == "reparar_evidencia"] == []
        props2 = repo.listar_propuestas_ia(cid, res2["version"])
        assert all(p["estado"] == "sin_respaldo" for p in props2)

        # Endpoint GET /api/v1/decidir/propuestas
        from inversor.api import dependencias as deps

        ant_bd = deps._ruta_bd_override if hasattr(deps, "_ruta_bd_override") else None
        _ = ant_bd
    finally:
        repo.cerrar()


def test_migracion_16_a_17_conserva_corridas_y_protege_inmutabilidad(tmp_path: Path) -> None:
    ruta_bd = tmp_path / "m16.db"
    con = sqlite3.connect(ruta_bd)
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("CREATE TABLE version_esquema (version INTEGER PRIMARY KEY, aplicada TEXT)")
    for ver, stmts in MIGRACIONES:
        if ver <= 16:
            for s in stmts:
                con.execute(s)
            con.execute("INSERT INTO version_esquema VALUES (?, '2026-12-10T00:00:00Z')", (ver,))
    con.execute(
        "INSERT INTO corridas (id, fecha, creado, estado, json) VALUES (1, '2026-12-10', '2026-12-10', 'ok', '{}')"
    )
    con.execute(
        "INSERT INTO auditoria (momento, accion, objeto, detalle_json, hash_anterior, hash) "
        "VALUES ('2026-12-10', 'corrida', '1', '{}', '0', 'h1')"
    )
    con.commit()
    con.close()

    repo = RepositorioSQLite.abrir(ruta_bd)
    try:
        con2 = repo.conexion
        assert con2.execute("SELECT MAX(version) FROM version_esquema").fetchone()[0] >= 17
        assert con2.execute("SELECT COUNT(*) FROM corridas").fetchone()[0] == 1
        assert con2.execute("SELECT COUNT(*) FROM auditoria").fetchone()[0] == 1

        con2.execute(
            "INSERT INTO propuestas_ia (corrida_id, analisis_version, origen, grupo, objetivo, tipo_objetivo, "
            "pedido_pp, aplicable_pp, motivo, evidencia_json, estado, limite_json, creado) "
            "VALUES (1, 1, 'analisis', 'g1', 'bonos_usd', 'clase', 5.0, 5.0, 'Motivo', '[\"AR-MON\"]', "
            "'aplicable', NULL, '2026-12-17T00:00:00Z')"
        )
        con2.commit()
        try:
            con2.execute("UPDATE propuestas_ia SET estado='acotada' WHERE id=1")
            raise AssertionError("Debió rechazar UPDATE en propuestas_ia")
        except sqlite3.DatabaseError:
            pass
    finally:
        repo.cerrar()


def test_api_get_decidir_propuestas(tmp_path: Path) -> None:
    from inversor.api import dependencias as deps

    bd = tmp_path / "api_propuestas.db"
    caso = dict(evaluacion_ia.casos_evaluacion_fijos()[0])
    caso["estado"] = "ok"
    perfil = cargar_perfil()
    repo = RepositorioSQLite.abrir(bd)
    cid = repo.guardar_corrida(caso, [])
    pas = _PasarelaReparacionSpy(tope_agotado=False)
    res = analisis_ia.ejecutar(repo, cid, caso, perfil, pas, log=lambda _: None)
    repo.cerrar()

    ant_abrir = deps.abrir_repositorio
    deps.abrir_repositorio = lambda: RepositorioSQLite.abrir(bd)
    try:
        gestor = GestorTrabajos(deps.abrir_repositorio)
        app = crear_app(puerto=8772, gestor=gestor, modo="prueba", abrir_repo=lambda: RepositorioSQLite.abrir(bd))
        client = TestClient(app, base_url="http://127.0.0.1:8772")
        cab = {
            "Host": "127.0.0.1:8772",
            "Origin": "http://127.0.0.1:8772",
            "Sec-Fetch-Site": "same-origin",
            "X-Inversor": "1",
        }
        ses = client.post(
            "/api/v1/sesion",
            json={"k": app.state.inversor.sesion.secreto_inicial},
            headers=cab,
        )
        assert ses.status_code == 204

        resp = client.get(
            f"/api/v1/decidir/propuestas?corrida_id={cid}&analisis_version={res['version']}",
            headers=cab,
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["corrida_id"] == cid
        assert body["analisis_version"] == res["version"]
        assert len(body["propuestas"]) >= 1
        assert body["propuestas"][0]["grupo"] == "g1"
        assert len(body["propuestas"][0]["patas"]) == 2
    finally:
        deps.abrir_repositorio = ant_abrir
