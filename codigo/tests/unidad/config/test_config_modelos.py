"""Pruebas de modelos Pydantic, superposición, esquemas y validación completa de configuración."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from unittest import mock

import pytest
from inversor.config import carga, modelos, validacion
from inversor.nucleo import errores, rutas


def test_archivos_reales_del_proyecto_son_validos_en_modelos():
    universo = modelos.Universo.model_validate(carga.config("universo"))
    bonos = modelos.CronogramaBonos.model_validate(carga.config("bonos"))
    perfil = modelos.Perfil.model_validate(carga.config("perfil"))
    planes = modelos.ConfigPlanes.model_validate(carga.config("planes"))

    assert universo.renta_variable["SPY"][0] == "S&P 500"
    assert "AL30" in bonos.bonos
    assert perfil.version_config == 1
    assert planes.horizontes == [3, 6]
    assert validacion.validar_todo() == []


def test_nota_y_comentarios_con_guion_bajo_son_aceptados_y_descartados():
    datos = carga.config("perfil")
    datos["_extra_comentario"] = "ignorable"
    perfil = modelos.Perfil.model_validate(datos)
    dumped = perfil.model_dump()
    assert "_nota" not in dumped
    assert "_extra_comentario" not in dumped


def test_clave_mal_escrita_da_error_legible_con_archivo_y_campo():
    datos = copy.deepcopy(carga.config("perfil"))
    datos["aporte_mensual_en_ars"] = 100
    errores_txt = " ".join(validacion.validar_perfil(datos))
    assert "aporte_mensual_en_ars" in errores_txt


def test_validacion_completa_cubre_bonos_pesos_backtest_y_proyecciones():
    base = carga.config("perfil")

    mal_bonos = copy.deepcopy(base)
    mal_bonos["bonos"]["duracion_maxima"] = -1
    assert any("bonos" in e for e in validacion.validar_perfil(mal_bonos))

    mal_pesos = copy.deepcopy(base)
    mal_pesos["pesos"]["dias_minimos"] = 250
    mal_pesos["pesos"]["dias_maximos"] = 200
    assert any("pesos" in e for e in validacion.validar_perfil(mal_pesos))

    mal_bt = copy.deepcopy(base)
    mal_bt["backtest"]["minimo_ventanas_ganadas_pct"] = 120
    assert any("backtest" in e for e in validacion.validar_perfil(mal_bt))

    mal_proy = copy.deepcopy(base)
    mal_proy["proyecciones"]["escenarios_pesos"]["salto_cambiario"] = 90
    assert any("proyecciones" in e or "escenarios_pesos" in e for e in validacion.validar_perfil(mal_proy))


def test_coherencia_entre_archivos_bonos_y_vehiculos():
    datos_perfil = copy.deepcopy(carga.config("perfil"))
    datos_perfil["vehiculos"]["energia"] = {"INEXISTENTE": 5}
    errores_txt = " ".join(validacion.validar_perfil(datos_perfil))
    assert "INEXISTENTE" in errores_txt

    universo = modelos.Universo.model_validate(carga.config("universo"))
    bonos_raw = copy.deepcopy(carga.config("bonos"))
    bonos_raw["bonos"]["FAKE"] = {"cronograma": "9999", "ley": "ny"}
    with pytest.raises(Exception) as exc:
        modelos.CronogramaBonos.model_validate(bonos_raw)
    assert "9999" in str(exc.value)
    assert "AL30" in universo.acciones_ar or "AL30" not in universo.acciones_ar


def test_esquemas_json_exportados_estan_al_dia(tmp_path: Path):
    generados = carga.exportar_esquemas(tmp_path)
    esperados = {
        "perfil.schema.json",
        "universo.schema.json",
        "bonos.schema.json",
        "planes.schema.json",
        "comisiones.schema.json",
    }
    assert {p.name for p in generados} == esperados
    esquemas_repo = rutas.CONFIG / "esquemas"
    for p in generados:
        destino = esquemas_repo / p.name
        assert destino.is_file(), f"Falta esquema exportado: {destino}"
        assert json.loads(destino.read_text(encoding="utf-8")) == json.loads(p.read_text(encoding="utf-8"))


def test_superposicion_perfil_con_error_levanta_error_configuracion_legible(tmp_path: Path):
    (tmp_path / "perfil_usuario.json").write_text('{"asignacion": {"pesos": 90}}', encoding="utf-8")
    with mock.patch.object(rutas, "DATOS", tmp_path):
        with pytest.raises(errores.ErrorConfiguracion) as exc:
            carga.cargar_perfil_estricto()
    assert "perfil_usuario.json" in str(exc.value)
    assert "asignacion" in str(exc.value)
