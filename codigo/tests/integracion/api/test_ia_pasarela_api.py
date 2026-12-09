"""Pruebas de integración de `/api/v1/ia*`, `/api/v1/seguridad/pin*` y migración de bóveda (`15`, `16`)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import pytest
from fastapi.testclient import TestClient
from inversor.adaptadores.base import RepositorioSQLite
from inversor.adaptadores.secretos import boveda as secretos_boveda
from inversor.adaptadores.secretos.almacen_windows import AlmacenCredenciales
from inversor.adaptadores.secretos.boveda import Boveda
from inversor.api import dependencias as deps
from inversor.api.app import crear_app
from inversor.api.rutas import ia as rutas_ia
from inversor.aplicacion.modelos_ia import ErrorLLM, ResultadoPrueba, TipoError, Uso
from inversor.nucleo import rutas


class _KeyringMemoria:
    def __init__(self) -> None:
        self.datos: dict[tuple[str, str], str] = {}

    def get_password(self, service: str, username: str) -> str | None:
        return self.datos.get((service, username))

    def set_password(self, service: str, username: str, password: str) -> None:
        self.datos[(service, username)] = password

    def delete_password(self, service: str, username: str) -> None:
        self.datos.pop((service, username), None)


def _cifrador_falso():
    def p(datos: bytes, entropia: bytes = b"") -> bytes:
        tag = entropia.hex().encode("ascii")
        return b"PROT:" + tag + b":" + datos

    def d(datos: bytes, entropia: bytes = b"") -> bytes:
        pref = b"PROT:" + entropia.hex().encode("ascii") + b":"
        if not datos.startswith(pref):
            raise ValueError("Entropía incorrecta")
        return datos[len(pref) :]

    return p, d


@pytest.fixture()
def entorno_api(tmp_path: Path):
    rutas_ia.reiniciar_throttle_pruebas()
    datos_dir = tmp_path / "datos"
    datos_dir.mkdir(parents=True, exist_ok=True)
    bd = datos_dir / "inversor.db"
    RepositorioSQLite.abrir(bd).cerrar()

    kr = _KeyringMemoria()
    almacen = AlmacenCredenciales(backend=kr)
    p, d = _cifrador_falso()
    boveda_dir = tmp_path / "secretos"
    bov = Boveda("ia", carpeta=boveda_dir, proteger=p, desproteger=d, iteraciones=1000)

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
        res_ses = cliente.post("/api/v1/sesion", json={"k": app.state.inversor.sesion.secreto_inicial}, headers=cab)
        assert res_ses.status_code == 204
        with (
            mock.patch.object(deps, "almacen_credenciales", return_value=almacen),
            mock.patch.object(secretos_boveda, "BOVEDA_IA", bov),
            mock.patch.object(deps, "boveda_ia", return_value=bov),
            mock.patch.dict("os.environ", {}, clear=True),
        ):
            yield {
                "cliente": cliente,
                "cab": cab,
                "almacen": almacen,
                "kr": kr,
                "bov": bov,
                "bd": bd,
            }
    finally:
        rutas.DATOS = ant_datos
        rutas_ia.reiniciar_throttle_pruebas()


def test_ia_estado_config_claves_throttle_y_telemetria(entorno_api):
    c: TestClient = entorno_api["cliente"]
    cab = entorno_api["cab"]
    almacen: AlmacenCredenciales = entorno_api["almacen"]

    # GET inicial sin sesión -> 401
    sin_ses = TestClient(c.app, base_url="http://127.0.0.1:8765").get("/api/v1/ia", headers={"Host": "127.0.0.1:8765"})
    assert sin_ses.status_code == 401

    # GET /api/v1/ia
    r0 = c.get("/api/v1/ia", headers=cab)
    assert r0.status_code == 200
    d0 = r0.json()
    assert len(d0["proveedores"]) == 5
    assert d0["boveda_vieja"] == "no_hay"

    # PUT /api/v1/ia actualiza tope y respaldo_puede_gastar
    r_cfg = c.put("/api/v1/ia", json={"tope_mensual_usd": "12.50", "respaldo_puede_gastar": True}, headers=cab)
    assert r_cfg.status_code == 200
    assert r_cfg.json()["tope_mensual_usd"] == "12.5000" or float(r_cfg.json()["tope_mensual_usd"]) == 12.5
    assert r_cfg.json()["respaldo_puede_gastar"] is True

    # PUT /api/v1/ia/proveedores/local rechaza URL no loopback (S-17)
    r_ssrf = c.put(
        "/api/v1/ia/proveedores/local",
        json={"activo": True, "nivel": "local", "url_base": "http://169.254.169.254/latest"},
        headers=cab,
    )
    assert r_ssrf.status_code == 422
    assert r_ssrf.json()["codigo"] == "validacion"

    # PUT /api/v1/ia/proveedores/gemini rechaza url_base custom
    r_rem = c.put(
        "/api/v1/ia/proveedores/gemini",
        json={"activo": True, "nivel": "free_tier", "url_base": "https://evil.example"},
        headers=cab,
    )
    assert r_rem.status_code == 422

    # PUT /api/v1/ia/claves/openai valida formato antes de probar
    r_corta = c.put("/api/v1/ia/claves/openai", json={"clave": "corta", "probar": True}, headers=cab)
    assert r_corta.status_code == 422

    # Si prueba de conexión rechaza clave -> 400 clave_rechazada y NO guarda
    class _AdaptadorRechazo:
        def probar_conexion(self):
            raise RuntimeError("401 unauthorized")

        def clasificar_error(self, exc):
            return ErrorLLM(tipo=TipoError.CLAVE, http_estado=401, mensaje_publico="Clave inválida")

    with mock.patch.object(deps, "crear_adaptador_proveedor", return_value=_AdaptadorRechazo()):
        r_bad = c.put("/api/v1/ia/claves/openai", json={"clave": "sk-mala-clave-1234", "probar": True}, headers=cab)
    assert r_bad.status_code == 400
    assert r_bad.json()["codigo"] == "clave_rechazada"
    assert almacen.leer_clave_ia("openai") is None

    # Prueba OK -> guarda en WinVault / almacén, devuelve ResultadoPrueba sin filtrar clave
    class _AdaptadorOk:
        def probar_conexion(self):
            return ResultadoPrueba(
                proveedor="openai",
                ok=True,
                estado="listo",
                modelos_texto=["gpt-6.2-sol"],
                genero=False,
            )

        def listar_modelos(self):
            return [{"id": "gpt-6.2-sol", "nombre": "GPT 6.2 Sol"}]

        def clasificar_error(self, exc):
            return ErrorLLM(tipo=TipoError.TRANSITORIO, mensaje_publico=str(exc))

    with mock.patch.object(deps, "crear_adaptador_proveedor", return_value=_AdaptadorOk()):
        r_ok = c.put("/api/v1/ia/claves/openai", json={"clave": "sk-valida-api-9999", "probar": True}, headers=cab)
    assert r_ok.status_code == 200
    assert r_ok.json()["ok"] is True
    assert "sk-valida-api-9999" not in r_ok.text
    assert almacen.leer_clave_ia("openai") == "sk-valida-api-9999"

    # GET /api/v1/ia/proveedores/openai/modelos
    with mock.patch.object(deps, "crear_adaptador_proveedor", return_value=_AdaptadorOk()):
        r_mod = c.get("/api/v1/ia/proveedores/openai/modelos", headers=cab)
    assert r_mod.status_code == 200
    assert r_mod.json()["verificado_en_vivo"] is True

    # Throttle de 10s en POST /api/v1/ia/claves/gemini/prueba
    fake_pas = SimpleNamespace(
        probar=lambda prov, generar=False: ResultadoPrueba(
            proveedor=prov,
            ok=True,
            estado="listo",
            genero=generar,
            uso=Uso(entrada=10, salida=2) if generar else None,
        ),
        estado=lambda: [],
    )
    with mock.patch.object(deps, "crear_pasarela_ia", return_value=fake_pas):
        p1 = c.post("/api/v1/ia/claves/gemini/prueba", headers=cab)
        assert p1.status_code == 200
        p2 = c.post("/api/v1/ia/claves/gemini/prueba", headers=cab)
        assert p2.status_code == 429
        assert p2.json()["codigo"] == "demasiados_intentos"
        assert "Retry-After" in p2.headers

        pg = c.post("/api/v1/ia/proveedores/gemini/prueba-generacion", headers=cab)
        assert pg.status_code == 200
        assert pg.json()["genero"] is True

    # PUT /api/v1/ia/rutas
    r_rutas = c.put("/api/v1/ia/rutas", json={"respaldo_general": ["gemini", "openai"]}, headers=cab)
    assert r_rutas.status_code == 200
    assert r_rutas.json()["respaldo_general"] == ["gemini", "openai"]

    # GET /api/v1/ia/telemetria?periodo=24h con fila sintética
    repo = RepositorioSQLite.abrir(entorno_api["bd"])
    try:
        repo.conexion.execute(
            """INSERT INTO llamadas_ia (
                corrida_id, rol, respuesta, tokens_entrada, tokens_salida, costo_usd,
                momento, proveedor, modelo, nivel, tarea, estado, latencia_ms
            ) VALUES (?, ?, NULL, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                None,
                "redactor",
                120,
                30,
                0.001,
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "gemini",
                "gemini-4-hydrogen",
                "free_tier",
                "redactor",
                "ok",
                85,
            ),
        )
        repo.conexion.commit()
    finally:
        repo.cerrar()

    r_tel = c.get("/api/v1/ia/telemetria?periodo=24h", headers=cab)
    assert r_tel.status_code == 200
    assert any(f["proveedor"] == "gemini" and f["pedidos"] == 1 for f in r_tel.json())

    # DELETE /api/v1/ia/claves/openai
    r_del = c.delete("/api/v1/ia/claves/openai", headers=cab)
    assert r_del.status_code == 204
    assert almacen.leer_clave_ia("openai") is None


def test_ia_boveda_vieja_y_pin_endpoints(entorno_api):
    c: TestClient = entorno_api["cliente"]
    cab = entorno_api["cab"]
    bov: Boveda = entorno_api["bov"]
    almacen: AlmacenCredenciales = entorno_api["almacen"]

    # Sin PIN inicialmente
    ep = c.get("/api/v1/seguridad/pin", headers=cab)
    assert ep.status_code == 200 and ep.json()["configurado"] is False

    # Definir PIN muy corto -> 422
    assert c.put("/api/v1/seguridad/pin", json={"pin_nuevo": "12345"}, headers=cab).status_code == 422

    # Definir PIN correcto -> 204
    assert c.put("/api/v1/seguridad/pin", json={"pin_nuevo": "PinSeguro123"}, headers=cab).status_code == 204
    assert c.get("/api/v1/seguridad/pin", headers=cab).json()["configurado"] is True

    # Verificar PIN correcto e incorrecto
    assert c.post("/api/v1/seguridad/pin/verificar", json={"pin": "PinSeguro123"}, headers=cab).status_code == 204
    for _ in range(4):
        assert c.post("/api/v1/seguridad/pin/verificar", json={"pin": "Malo9999"}, headers=cab).status_code == 401
    r_lock = c.post("/api/v1/seguridad/pin/verificar", json={"pin": "Malo9999"}, headers=cab)
    assert r_lock.status_code == 429
    assert r_lock.json()["codigo"] == "demasiados_intentos"

    # Olvido de PIN sin confirmar "BORRAR" -> 422; con "BORRAR" -> 204 y resetea contador
    assert c.post("/api/v1/seguridad/pin/olvido", json={"confirmacion": "si"}, headers=cab).status_code == 422
    assert c.post("/api/v1/seguridad/pin/olvido", json={"confirmacion": "BORRAR"}, headers=cab).status_code == 204
    assert c.get("/api/v1/seguridad/pin", headers=cab).json()["configurado"] is False

    # Bóveda vieja ausente -> 404 preguntas
    assert c.get("/api/v1/ia/boveda-vieja/preguntas", headers=cab).status_code == 404

    # Creamos bóveda vieja y migramos con respuestas vía API
    bov.crear({"claude": "sk-ant-boveda-1234"}, "PinViejo9", ["¿Color?", "¿Ciudad?"], ["azul", "rosario"])
    r_pr = c.get("/api/v1/ia/boveda-vieja/preguntas", headers=cab)
    assert r_pr.status_code == 200
    assert r_pr.json()["preguntas"] == ["¿Color?", "¿Ciudad?"]

    r_mig = c.post(
        "/api/v1/ia/boveda-vieja/migracion",
        json={"respuestas": ["azul", "rosario"]},
        headers=cab,
    )
    assert r_mig.status_code == 200
    assert r_mig.json()["migradas"] == ["claude"]
    assert r_mig.json()["falta_confirmar_borrado"] is True
    assert almacen.leer_clave_ia("claude") == "sk-ant-boveda-1234"
    assert bov.existe() is True  # No se borra hasta confirmar BORRAR

    # Confirmar borrado exige BORRAR
    assert c.post("/api/v1/ia/boveda-vieja/borrado", json={"confirmacion": "no"}, headers=cab).status_code == 422
    assert c.post("/api/v1/ia/boveda-vieja/borrado", json={"confirmacion": "BORRAR"}, headers=cab).status_code == 204
    assert bov.existe() is False

    # Nunca filtrar secretos en estado IA
    est_raw = json.dumps(c.get("/api/v1/ia", headers=cab).json())
    assert "sk-ant-boveda-1234" not in est_raw
