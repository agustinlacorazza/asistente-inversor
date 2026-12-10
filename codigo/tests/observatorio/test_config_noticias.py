"""Configuración del Observatorio: catálogo de fuentes, ejes y parámetros de diseño (E24, 15/01 §2, 15/06 §2)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from inversor.config import carga
from inversor.config.modelos_observatorio import (
    CatalogoEjes,
    CatalogoFuentes,
    ConfigObservatorio,
    FuenteNoticias,
)
from inversor.dominio.mercado.tablero import INDICADORES
from inversor.nucleo import rutas
from inversor.nucleo.errores import ErrorConfiguracion
from pydantic import ValidationError

IDS_EJES = {
    "AR-ACT",
    "AR-INF",
    "AR-CAM",
    "AR-MON",
    "AR-FIS",
    "AR-DEU",
    "AR-EXT",
    "AR-POL",
    "AR-EMP",
    "MU-FED",
    "MU-CRE",
    "MU-DOL",
    "MU-COM",
    "MU-CHI",
    "MU-BRA",
    "MU-GEO",
    "MU-TEC",
}


def _fuente(**cambios):
    base = {
        "id": "prueba_oficial",
        "nombre": "Fuente de prueba",
        "tipo": "rss",
        "url": "https://www.ejemplo-inventado.test/feed.xml",
        "url_verificada": "2026-12-09",
        "host_permitidos": ["www.ejemplo-inventado.test"],
        "ambito": "nacional",
        "idioma": "es",
        "oficial": True,
        "texto_completo": True,
        "ejes_sugeridos": ["AR-MON"],
        "activa": True,
        "nota_terminos": "ejemplo inventado",
        "max_items": 200,
    }
    base.update(cambios)
    return base


def test_catalogo_de_fuentes_del_repositorio_valida_y_tiene_las_fuentes_candidatas():
    catalogo = carga.cargar_fuentes_noticias()
    assert isinstance(catalogo, CatalogoFuentes)
    ids = [f.id for f in catalogo.fuentes]
    assert len(ids) == len(set(ids))
    for esperado in ("bcra_prensa", "indec_informes", "fed_prensa", "ambito", "cnbc"):
        assert esperado in ids


def test_ninguna_fuente_sin_url_verificada_esta_activa():
    for f in carga.cargar_fuentes_noticias().fuentes:
        if f.activa:
            assert f.url is not None and f.url_verificada is not None, f.id
        if f.url is None:
            assert f.url_verificada is None and not f.activa, f.id


def test_toda_fuente_cita_terminos_y_solo_activa_medios_con_nota_de_terminos():
    for f in carga.cargar_fuentes_noticias().fuentes:
        assert f.nota_terminos.strip(), f.id
        if f.activa and not f.oficial:
            assert f.nota_terminos != "s/d", f.id


def test_texto_completo_solo_si_oficial():
    with pytest.raises(ValidationError, match="texto_completo"):
        FuenteNoticias.model_validate(_fuente(oficial=False, texto_completo=True))


@pytest.mark.parametrize(
    "url",
    [
        "http://www.ejemplo-inventado.test/feed.xml",
        "https://otro-host.test/feed.xml",
        "https://localhost/feed.xml",
        "javascript:alert(1)",
        "https://usuario:clave@www.ejemplo-inventado.test/feed.xml",
        "https://www.ejemplo-inventado.test:8443/feed.xml",
    ],
)
def test_url_de_fuente_debe_ser_https_sin_credenciales_ni_puerto_y_en_host_permitidos(url):
    with pytest.raises(ValidationError):
        FuenteNoticias.model_validate(_fuente(url=url))


def test_fuente_activa_exige_url_y_fecha_de_verificacion():
    with pytest.raises(ValidationError, match="activa"):
        FuenteNoticias.model_validate(_fuente(url=None, url_verificada=None, activa=True))
    with pytest.raises(ValidationError, match="activa"):
        FuenteNoticias.model_validate(_fuente(url_verificada=None, activa=True))


@pytest.mark.parametrize("host", ["HTTPS://x.test", "x.test/ruta", "x.test:443", "Mayuscula.test", ""])
def test_hosts_permitidos_son_nombres_en_minuscula_sin_esquema_ni_ruta(host):
    with pytest.raises(ValidationError):
        FuenteNoticias.model_validate(_fuente(host_permitidos=[host]))


def test_ids_y_limites_de_la_fuente():
    with pytest.raises(ValidationError):
        FuenteNoticias.model_validate(_fuente(id="Con Espacios"))
    with pytest.raises(ValidationError):
        FuenteNoticias.model_validate(_fuente(max_items=201))
    with pytest.raises(ValidationError):
        FuenteNoticias.model_validate(_fuente(campo_extra=1))


def test_catalogo_rechaza_ids_repetidos():
    with pytest.raises(ValidationError, match="repetid"):
        CatalogoFuentes.model_validate({"version": 1, "fuentes": [_fuente(), _fuente()]})


def test_ejes_sugeridos_inexistentes_son_error_de_configuracion(monkeypatch):
    datos = carga.config("fuentes_noticias")
    datos["fuentes"][0]["ejes_sugeridos"] = ["AR-XXX"]
    monkeypatch.setattr(
        carga, "config", lambda nombre, _orig=carga.config: datos if nombre == "fuentes_noticias" else _orig(nombre)
    )
    with pytest.raises(ErrorConfiguracion, match="AR-XXX"):
        carga.cargar_fuentes_noticias()


def test_hay_17_ejes_con_ambito_coherente_y_sus_series_existen_en_el_tablero():
    ejes = carga.cargar_ejes()
    assert isinstance(ejes, CatalogoEjes)
    assert {e.id for e in ejes.ejes} == IDS_EJES
    prefijos = {"argentina": "ar", "mundo": "mundo"}  # igual que las marcas de aplicacion/ia.py
    claves_tablero = {f"{prefijos[region]}.{fila[0]}" for region, filas in INDICADORES.items() for fila in filas}
    for e in ejes.ejes:
        assert e.ambito == ("nacional" if e.id.startswith("AR-") else "internacional")
        assert e.palabras, e.id
        assert all(1 <= peso <= 3 for peso in e.palabras.values()), e.id
        assert set(e.series) <= claves_tablero, (e.id, set(e.series) - claves_tablero)
        assert e.clases, e.id


def test_series_y_clases_de_ejes_siguen_la_tabla_de_02():
    por_id = {e.id: e for e in carga.cargar_ejes().ejes}
    assert por_id["AR-INF"].series == ["ar.inflacion", "ar.inflacion_anual", "ar.rem"]
    assert por_id["AR-DEU"].series == ["ar.riesgo"]
    assert por_id["MU-FED"].series == ["mundo.t10", "mundo.t3m"]
    assert set(por_id["MU-TEC"].clases) == {"tecnologia_ia"}
    assert por_id["AR-ACT"].series == []


def test_parametros_de_diseno_de_observatorio_json_son_los_de_la_especificacion():
    cfg = carga.cargar_observatorio()
    assert isinstance(cfg, ConfigObservatorio)
    assert cfg.version == 1 and cfg.activo is True
    assert cfg.ventana_ingesta_dias == 45
    assert cfg.espera_ingesta_s == 60
    assert cfg.ingesta_min_intervalo_min == 30
    assert cfg.retencion_texto_meses == 36
    assert cfg.clasificacion.umbral_eje == 4
    assert cfg.clasificacion.max_ejes_por_documento == 3
    assert cfg.clasificacion.bonus_eje_sugerido == 2
    assert str(cfg.historias.jaccard_minimo) == "0.5" and cfg.historias.ventana_horas == 72
    assert cfg.dossier.resumen_medio_max == 400
    assert str(cfg.intensidad.alta) == "2"
    assert cfg.seguimiento.observaciones_minimas == 20


def test_observatorio_rechaza_claves_desconocidas():
    datos = carga.config("observatorio")
    datos["inventado"] = 1
    with pytest.raises(ValidationError):
        ConfigObservatorio.model_validate(datos)


def test_esquemas_del_observatorio_exportados_estan_al_dia(tmp_path: Path):
    generados = carga.exportar_esquemas_observatorio(tmp_path)
    assert {p.name for p in generados} == {
        "fuentes_noticias.schema.json",
        "ejes_economicos.schema.json",
        "observatorio.schema.json",
        "agenda.schema.json",
    }
    for p in generados:
        destino = rutas.CONFIG / "esquemas" / p.name
        assert destino.is_file(), f"Falta esquema exportado: {destino}"
        assert json.loads(destino.read_text(encoding="utf-8")) == json.loads(p.read_text(encoding="utf-8"))
