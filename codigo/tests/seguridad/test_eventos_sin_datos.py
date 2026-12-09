"""Pruebas de no filtración de montos personales, secretos ni rutas locales en eventos/exportación (`16` S-13)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from unittest import mock

from inversor.adaptadores.base import RepositorioSQLite, trabajos_repo
from inversor.aplicacion.trabajos import GestorTrabajos


def test_eventos_exportacion_y_diagnostico_no_filtran_montos_ni_usuario(tmp_path: Path):
    db_path = tmp_path / "privacidad.db"
    monto_secreto = "7771234"
    ruta_usuario = r"C:\Users\PersonaPrivadaTest\Documents\secreto.txt"

    def corrida_con_secretos_en_texto(repo, ctx):
        ctx.paso("descarga", "empieza")
        # Aunque alguien intente incluir clave o ruta de usuario en un detalle, se redacta al emitir/guardar
        ctx.detalle(
            "descarga",
            f"Leyendo archivo {ruta_usuario} con sk-ant-api03-secreto1234567890",
            avance=0.5,
            metricas={"series": 12},
        )
        ctx.paso("descarga", "termina", duracion_ms=25)
        return {"corrida_id": 1}

    gestor = GestorTrabajos(lambda: RepositorioSQLite.abrir(db_path), ejecutor_calculo=corrida_con_secretos_en_texto)
    try:
        creado = gestor.lanzar("informe_mensual", {"descargar": True})
        tid = creado["trabajo_id"]
        gestor.esperar(tid, timeout=3.0)

        repo = RepositorioSQLite.abrir(db_path)
        try:
            eventos = trabajos_repo.listar_eventos(repo.conexion, tid)
            serializado = json.dumps(eventos, ensure_ascii=False)
            assert "PersonaPrivadaTest" not in serializado
            assert "sk-ant-api03-secreto1234567890" not in serializado
            assert monto_secreto not in serializado
            assert "%USERPROFILE%" in serializado
            assert "[oculto]" in serializado

            exportacion = gestor.exportar_texto(tid)
            assert "PersonaPrivadaTest" not in exportacion
            assert "sk-ant-api03-secreto1234567890" not in exportacion
            assert monto_secreto not in exportacion
        finally:
            repo.cerrar()
    finally:
        gestor.cerrar(esperar=True)

    with mock.patch.dict(os.environ, {"USERPROFILE": r"C:\Users\PersonaPrivadaTest"}):
        from inversor.nucleo.registro import redactar_texto

        assert "PersonaPrivadaTest" not in redactar_texto(ruta_usuario)
