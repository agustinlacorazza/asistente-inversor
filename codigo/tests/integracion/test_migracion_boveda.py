"""Pruebas de migración de `secretos/ia.bin` en solo lectura, migración 8 y protección DPAPI (S-04, S-05)."""

from __future__ import annotations

import os
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import pytest
from inversor.adaptadores.base import RepositorioSQLite
from inversor.adaptadores.secretos.almacen_windows import AlmacenCredenciales
from inversor.adaptadores.secretos.boveda import Boveda, ErrorSecretos
from inversor.aplicacion.seguridad_pin import (
    BovedaNoLegible,
    DemasiadosIntentosSeguridad,
    MigradorBovedaVieja,
    PinIncorrecto,
)
from inversor.nucleo import rutas
from inversor.nucleo.errores import Conflicto, ErrorConfiguracion


class _KeyringMemoria:
    def __init__(self, *, romper_lectura: bool = False) -> None:
        self.datos: dict[tuple[str, str], str] = {}
        self.romper_lectura = romper_lectura

    def get_password(self, service: str, username: str) -> str | None:
        val = self.datos.get((service, username))
        if val is not None and self.romper_lectura:
            return "corrupto-al-leer"
        return val

    def set_password(self, service: str, username: str, password: str) -> None:
        self.datos[(service, username)] = password

    def delete_password(self, service: str, username: str) -> None:
        self.datos.pop((service, username), None)


def _con_boveda(base: Path) -> tuple[Boveda, Path]:
    bov = Boveda("ia", iteraciones=10_000)
    bov.crear(
        {"claude": "sk-ant-prueba1234567890", "openai": "sk-proj-prueba1234567890"},
        "Pin12345",
        ["¿Color favorito?", "¿Ciudad natal?"],
        ["azul", "rosario"],
    )
    ruta_bin = base / "secretos" / "ia.bin"
    assert ruta_bin.is_file()
    return bov, ruta_bin


def test_migracion_8_conserva_llamadas_y_crea_cuota_y_cache():
    with tempfile.TemporaryDirectory() as tmp:
        bd = Path(tmp) / "inversor.db"
        repo = RepositorioSQLite.abrir(bd)
        try:
            assert repo.version_esquema() >= 8
            cols = {f[1] for f in repo.conexion.execute("PRAGMA table_info(llamadas_ia)")}
            assert {
                "momento",
                "trabajo_id",
                "proveedor",
                "modelo",
                "nivel",
                "tarea",
                "seccion",
                "estado",
                "tipo_error",
                "http_estado",
                "intento",
                "respaldo_de",
                "desde_cache",
                "latencia_ms",
                "primer_token_ms",
                "entrada_cacheada",
                "busquedas",
            }.issubset(cols)
            tablas = {f[0] for f in repo.conexion.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            assert {"cuota_ia", "cache_ia", "contadores_seguridad"}.issubset(tablas)

            # Verificar suma atómica de cuota diaria (D-15)
            p1, t1 = repo.sumar_cuota_ia("gemini", "abc123", "gemini-flash", "2026-12-08", pedidos=1, tokens=500)
            p2, t2 = repo.sumar_cuota_ia("gemini", "abc123", "gemini-flash", "2026-12-08", pedidos=1, tokens=300)
            assert (p1, t1) == (1, 500)
            assert (p2, t2) == (2, 800)
        finally:
            repo.cerrar()


@pytest.mark.skipif(os.name != "nt", reason="Bóveda DPAPI requiere Windows")
class TestMigracionBoveda(unittest.TestCase):
    def test_migracion_con_pin_y_con_respuestas_sin_reescribir_ia_bin(self):
        with tempfile.TemporaryDirectory() as tmp:
            datos = Path(tmp) / "datos"
            datos.mkdir()
            bd = datos / "inversor.db"
            with mock.patch.object(rutas, "DATOS", datos):
                bov, ruta_bin = _con_boveda(datos)
                bytes_orig = ruta_bin.read_bytes()
                repo = RepositorioSQLite.abrir(bd)
                repo.cerrar()

                kr_mem = _KeyringMemoria()
                almacen = AlmacenCredenciales(backend=kr_mem)
                ahora_ref = [datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)]

                migrador = MigradorBovedaVieja(
                    boveda=bov,
                    almacen=almacen,
                    repo_factory=lambda: RepositorioSQLite.abrir(bd),
                    ahora_fn=lambda: ahora_ref[0],
                )
                preguntas = migrador.preguntas()
                self.assertEqual(preguntas, ["¿Color favorito?", "¿Ciudad natal?"])

                # 1) Migrar con respuestas (S-04: NO reescribe ia.bin)
                res = migrador.migrar(respuestas=("azul", "rosario"))
                self.assertEqual(sorted(res["migradas"]), ["claude", "openai"])
                self.assertTrue(res["falta_confirmar_borrado"])
                self.assertEqual(ruta_bin.read_bytes(), bytes_orig)
                self.assertEqual(almacen.leer_clave_ia("claude"), "sk-ant-prueba1234567890")
                self.assertEqual(almacen.leer_clave_ia("openai"), "sk-proj-prueba1234567890")

                # 2) Migrar con PIN
                kr_mem2 = _KeyringMemoria()
                almacen2 = AlmacenCredenciales(backend=kr_mem2)
                migrador2 = MigradorBovedaVieja(
                    boveda=bov,
                    almacen=almacen2,
                    repo_factory=lambda: RepositorioSQLite.abrir(bd),
                    ahora_fn=lambda: ahora_ref[0],
                )
                res2 = migrador2.migrar(pin="Pin12345")
                self.assertEqual(sorted(res2["migradas"]), ["claude", "openai"])
                self.assertEqual(ruta_bin.read_bytes(), bytes_orig)

                # 3) Confirmar borrado exige BORRAR
                with pytest.raises(ErrorConfiguracion):
                    migrador2.borrar_boveda("si")
                self.assertTrue(ruta_bin.is_file())
                migrador2.borrar_boveda("BORRAR")
                self.assertFalse(ruta_bin.exists())

    def test_pin_incorrecto_no_borra_y_bloquea_al_quinto_fallo(self):
        with tempfile.TemporaryDirectory() as tmp:
            datos = Path(tmp) / "datos"
            datos.mkdir()
            bd = datos / "inversor.db"
            with mock.patch.object(rutas, "DATOS", datos):
                bov, ruta_bin = _con_boveda(datos)
                bytes_orig = ruta_bin.read_bytes()
                repo = RepositorioSQLite.abrir(bd)
                repo.cerrar()

                almacen = AlmacenCredenciales(backend=_KeyringMemoria())
                ahora_ref = [datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)]
                migrador = MigradorBovedaVieja(
                    boveda=bov,
                    almacen=almacen,
                    repo_factory=lambda: RepositorioSQLite.abrir(bd),
                    ahora_fn=lambda: ahora_ref[0],
                )
                for _ in range(4):
                    with pytest.raises(PinIncorrecto):
                        migrador.migrar(pin="Mala1234")
                # 5.º fallo activa bloqueo de 30 s
                with pytest.raises(DemasiadosIntentosSeguridad) as exc:
                    migrador.migrar(pin="Mala1234")
                self.assertGreaterEqual(exc.value.reintentar_en_s, 30)
                # Incluso con el PIN correcto, mientras dura el bloqueo no deja
                with pytest.raises(DemasiadosIntentosSeguridad):
                    migrador.migrar(pin="Pin12345")
                self.assertEqual(ruta_bin.read_bytes(), bytes_orig)

    def test_dpapi_ilegible_no_cuenta_fallo(self):
        with tempfile.TemporaryDirectory() as tmp:
            datos = Path(tmp) / "datos"
            datos.mkdir()
            bd = datos / "inversor.db"
            with mock.patch.object(rutas, "DATOS", datos):
                bov, _ = _con_boveda(datos)
                repo = RepositorioSQLite.abrir(bd)
                repo.cerrar()

                almacen = AlmacenCredenciales(backend=_KeyringMemoria())
                migrador = MigradorBovedaVieja(
                    boveda=bov,
                    almacen=almacen,
                    repo_factory=lambda: RepositorioSQLite.abrir(bd),
                )
                with (
                    mock.patch.object(bov, "preguntas", side_effect=ErrorSecretos("DPAPI roto")),
                    pytest.raises(BovedaNoLegible),
                ):
                    migrador.preguntas()
                with (
                    mock.patch.object(bov, "preguntas", side_effect=ErrorSecretos("DPAPI roto")),
                    pytest.raises(BovedaNoLegible),
                ):
                    migrador.migrar(pin="Pin12345")

                repo_chk = RepositorioSQLite.abrir(bd)
                try:
                    cont = repo_chk.leer_contador_seguridad("boveda_vieja")
                    self.assertEqual(cont["intentos_fallidos"], 0)
                finally:
                    repo_chk.cerrar()

    def test_si_relectura_keyring_falla_revierte_sin_borrar_ia_bin(self):
        with tempfile.TemporaryDirectory() as tmp:
            datos = Path(tmp) / "datos"
            datos.mkdir()
            bd = datos / "inversor.db"
            with mock.patch.object(rutas, "DATOS", datos):
                bov, ruta_bin = _con_boveda(datos)
                repo = RepositorioSQLite.abrir(bd)
                repo.cerrar()

                kr_roto = _KeyringMemoria(romper_lectura=True)
                almacen = AlmacenCredenciales(backend=kr_roto)
                migrador = MigradorBovedaVieja(
                    boveda=bov,
                    almacen=almacen,
                    repo_factory=lambda: RepositorioSQLite.abrir(bd),
                )
                with pytest.raises(Conflicto):
                    migrador.migrar(pin="Pin12345")
                self.assertEqual(kr_roto.datos, {})
                self.assertTrue(ruta_bin.is_file())
