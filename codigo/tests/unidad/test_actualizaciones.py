"""Pruebas unitarias de actualizaciones, novedades, esquema futuro, importación y borrado (`10` §7, §11)."""

from __future__ import annotations

import sqlite3
import tempfile
from pathlib import Path

import pytest
from inversor import __version__
from inversor.adaptadores.base import RepositorioSQLite, conexion, migraciones, respaldos
from inversor.aplicacion.actualizaciones import (
    EstadoActualizacion,
    ServicioActualizaciones,
    leer_secciones_novedades,
    ocultar_usuario_en_ruta,
    registrar_actualizacion_si_corresponde,
    validar_origen_actualizacion,
)
from inversor.aplicacion.importacion import (
    borrar_datos_y_claves,
    detectar_origen_importacion,
    importar_datos_existentes,
)
from inversor.nucleo.errores import Conflicto, ErrorConfiguracion, ErrorEsquemaFuturo

RAIZ = Path(__file__).resolve().parents[3]


def test_novedades_primera_seccion_coincide_con_version():
    secciones = leer_secciones_novedades(RAIZ / "NOVEDADES.md")
    assert secciones, "NOVEDADES.md debe tener al menos una sección"
    assert secciones[0][0] == __version__


def test_validar_origen_rechaza_http_y_rutas_relativas():
    with pytest.raises(ErrorConfiguracion):
        validar_origen_actualizacion("http://inseguro.local/releases")
    with pytest.raises(ErrorConfiguracion):
        validar_origen_actualizacion("relativa/carpeta")
    with pytest.raises(ErrorConfiguracion):
        validar_origen_actualizacion("")
    assert validar_origen_actualizacion("https://ejemplo.com/releases") == "https://ejemplo.com/releases"
    assert validar_origen_actualizacion(str(RAIZ / "publicaciones")) == str(RAIZ / "publicaciones")


def test_ocultar_usuario_en_ruta():
    assert "%USERPROFILE%" in ocultar_usuario_en_ruta(r"C:\Users\alguien\Documents\pub")


def test_proteccion_esquema_futuro_no_toca_la_base():
    with tempfile.TemporaryDirectory() as tmp:
        ruta_bd = Path(tmp) / "futura.db"
        repo = RepositorioSQLite.abrir(ruta_bd)
        futuro = migraciones.MIGRACIONES[-1][0] + 5
        repo.conexion.execute(
            "INSERT INTO version_esquema VALUES (?, '2099-01-01T00:00:00Z')",
            (futuro,),
        )
        repo.commit()
        repo.cerrar()

        tamanio_antes = ruta_bd.stat().st_size
        with pytest.raises(ErrorEsquemaFuturo) as exc:
            conexion.abrir(ruta_bd)
        assert str(futuro) in str(exc.value)
        assert ruta_bd.stat().st_size == tamanio_antes
        # Verificar que no dejó archivo WAL residual de lectura/escritura al rechazar
        con = sqlite3.connect(ruta_bd)
        try:
            assert migraciones.version(con) == futuro
        finally:
            con.close()


class _AdaptadorFalso:
    def __init__(self, version_nueva: str | None = "2.9.0") -> None:
        self.version_nueva = version_nueva
        self.descargado = False
        self.aplicado_al_cerrar = False
        self.reiniciado = False

    def buscar(self, origen: str, *, canal: str | None = None):
        if not self.version_nueva:
            return None
        return {"version": self.version_nueva, "notas": "## 2.9.0\n- Mejoras", "info": {"v": self.version_nueva}}

    def descargar(self, origen: str, info_cruda, *, canal: str | None = None) -> None:
        self.descargado = True

    def aplicar_y_reiniciar(self, info_cruda, args=()) -> None:
        self.reiniciado = True

    def aplicar_al_cerrar(self, info_cruda) -> None:
        self.aplicado_al_cerrar = True


def test_flujo_actualizaciones_respaldo_bloqueo_y_despues():
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = Path(tmp)
        bd = carpeta / "datos" / "inversor.db"
        repo0 = RepositorioSQLite.abrir(bd)
        repo0.cerrar()

        adaptador = _AdaptadorFalso("2.9.0")
        bloqueado = False
        apagado = False

        def _apagar():
            nonlocal apagado
            apagado = True

        srv = ServicioActualizaciones(
            modo="instalado",
            canal="estable",
            origen_defecto=str(carpeta / "pub"),
            adaptador=adaptador,
            repo_factory=lambda: RepositorioSQLite.abrir(bd),
            ruta_novedades=RAIZ / "NOVEDADES.md",
            bloqueo_fn=lambda: "Hay un informe generándose" if bloqueado else None,
            apagar_fn=_apagar,
            version_actual="2.7.0",
        )
        estado = srv.buscar_sincrono()
        assert estado["estado"] == EstadoActualizacion.LISTA
        assert adaptador.descargado is True

        bloqueado = True
        with pytest.raises(Conflicto, match="informe generándose"):
            srv.aplicar("ahora")

        bloqueado = False
        estado_despues = srv.aplicar("al_cerrar")
        assert estado_despues["estado"] == EstadoActualizacion.AL_CERRAR
        copias = list((carpeta / "datos" / "copias").glob("antes-de-actualizar-a-2.9.0-*"))
        assert len(copias) == 1
        assert srv.aplicar_pendiente_al_cerrar_si_existe() is True
        assert adaptador.aplicado_al_cerrar is True


def test_registrar_actualizacion_registra_auditoria_una_vez():
    with tempfile.TemporaryDirectory() as tmp:
        bd = Path(tmp) / "inversor.db"
        repo = RepositorioSQLite.abrir(bd)
        try:
            assert registrar_actualizacion_si_corresponde(repo, RAIZ / "NOVEDADES.md", version_actual="2.7.0") is None
            assert registrar_actualizacion_si_corresponde(repo, RAIZ / "NOVEDADES.md", version_actual="2.7.0") is None
            repo.guardar_preferencia("version_anterior", "2.6.0")
            notas = registrar_actualizacion_si_corresponde(repo, RAIZ / "NOVEDADES.md", version_actual="2.7.0")
            assert notas and "2.7.0" in notas
            eventos = [a["accion"] for a in repo.listar_auditoria()]
            assert "app.actualizada" in eventos
            # Segunda vez no duplica
            assert registrar_actualizacion_si_corresponde(repo, RAIZ / "NOVEDADES.md", version_actual="2.7.0") is None
        finally:
            repo.cerrar()


def test_importacion_no_toca_origen_y_borrado_exige_palabra_borrar():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        src_datos = base / "dev" / "datos"
        src_inf = base / "dev" / "informes"
        dst_datos = base / "inst" / "datos"
        dst_inf = base / "inst" / "informes"
        descargas = base / "descargas"
        src_inf.mkdir(parents=True)
        (src_inf / "informe.html").write_text("<h1>ok</h1>", encoding="utf-8")
        (src_datos / "secretos").mkdir(parents=True)
        (src_datos / "secretos" / "ia.bin").write_bytes(b"cifrado")
        repo_src = RepositorioSQLite.abrir(src_datos / "inversor.db")
        repo_src.conexion.execute("INSERT INTO corridas (fecha) VALUES ('2026-12-08')")
        repo_src.commit()
        repo_src.cerrar()

        det = detectar_origen_importacion(
            src_datos,
            dst_datos,
            inspeccionar_bd=respaldos.inspeccionar_bd_solo_lectura,
        )
        assert det["encontrado"] is True
        assert det["corridas"] == 1
        assert det["tiene_claves"] is True

        res = importar_datos_existentes(
            src_datos,
            dst_datos,
            dst_inf,
            origen_informes=src_inf,
            inspeccionar_bd=respaldos.inspeccionar_bd_solo_lectura,
            copiar_bd=respaldos.copiar_bd_consistente,
            repo_factory=lambda: RepositorioSQLite.abrir(dst_datos / "inversor.db"),
        )
        assert res["corridas"] == 1
        assert res["boveda_copiada"] is True
        assert res["informes_copiados"] == 1
        assert (src_datos / "inversor.db").is_file()
        assert (src_inf / "informe.html").is_file()
        assert (dst_datos / "secretos" / "ia.bin").read_bytes() == b"cifrado"

        with pytest.raises(ErrorConfiguracion):
            borrar_datos_y_claves(
                "SI",
                destino_datos=dst_datos,
                destino_informes=dst_inf,
                carpeta_descargas=descargas,
            )

        claves_borradas = False

        def _limpiar():
            nonlocal claves_borradas
            claves_borradas = True

        res_borrar = borrar_datos_y_claves(
            "BORRAR",
            destino_datos=dst_datos,
            destino_informes=dst_inf,
            carpeta_descargas=descargas,
            guardar_respaldo_descargas=True,
            repo_factory=lambda: RepositorioSQLite.abrir(dst_datos / "inversor.db"),
            borrar_claves_cb=_limpiar,
        )
        assert res_borrar["borrado"] is True
        assert res_borrar["respaldo"] is not None
        assert Path(res_borrar["respaldo"]).is_file()
        assert claves_borradas is True
        assert not dst_datos.exists()
        assert not dst_inf.exists()
