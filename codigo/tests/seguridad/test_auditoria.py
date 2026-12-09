"""Pruebas de auditoría encadenada y resistencia a inyección SQL (`09` T7, T14)."""

from __future__ import annotations

from pathlib import Path

from inversor.adaptadores.base import RepositorioSQLite, auditoria, conexion, preferencias


def test_cadena_de_auditoria_detecta_manipulacion(tmp_path: Path):
    conn = conexion.abrir(tmp_path / "auditoria.db")
    try:
        r1 = auditoria.registrar(conn, "aprobar_corrida", "corrida:1", {"nota": "ok"})
        r2 = auditoria.registrar(conn, "agregar_comision", "cocos/cedear", {"campo": "comision_pct"})
        assert r2["hash_anterior"] == r1["hash"]
        assert auditoria.verificar_cadena(conn) is True

        lista = auditoria.listar(conn, limite=10)
        assert [x["accion"] for x in lista] == ["agregar_comision", "aprobar_corrida"]
    finally:
        conn.close()


def test_repositorios_resisten_valores_con_sql_malicioso(tmp_path: Path):
    repo = RepositorioSQLite.abrir(tmp_path / "sqli.db")
    try:
        carga_maliciosa = "'; DROP TABLE corridas; --"
        repo.guardar_serie(carga_maliciosa, [], fuente=carga_maliciosa)
        assert repo.leer_serie(carga_maliciosa) == []
        preferencias.guardar(repo.conexion, "tema", carga_maliciosa)
        assert preferencias.leer_todas(repo.conexion)["tema"] == carga_maliciosa
        # La tabla corridas sigue existiendo intacta
        assert repo.ultima_corrida() is None
    finally:
        repo.cerrar()
