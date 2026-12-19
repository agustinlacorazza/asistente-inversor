"""Configuración del Observatorio: catálogo de fuentes, ejes y parámetros de diseño (E24, 15/01 §2, 15/06 §2)."""

from __future__ import annotations

import json
import socket
from pathlib import Path
from unittest import mock

import pytest
from inversor.adaptadores.fuentes.noticias.urls import host_de_url, validar_url_publica_https
from inversor.config import carga
from inversor.config.modelos_observatorio import (
    CatalogoEjes,
    CatalogoFuentes,
    ConfigObservatorio,
    FuenteNoticias,
)
from inversor.dominio.mercado.tablero import INDICADORES
from inversor.nucleo import rutas
from inversor.nucleo.errores import ErrorConfiguracion, FuenteNoEsFeed, FuenteNoLegible
from inversor.nucleo.fechas import hoy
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
    for esperado in ("bcra_comunicaciones_a", "fed_prensa", "ambito", "cnbc"):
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


def test_activar_fuente_usuario_persiste_y_sobrevive_a_recarga(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(rutas, "DATOS", tmp_path)
    original = carga.cargar_fuentes_noticias()
    activa_originalmente = [f for f in original.fuentes if f.activa][0]
    inactiva_originalmente = next(f for f in original.fuentes if not f.activa and f.url is not None)

    actualizada = carga.activar_fuente_usuario(inactiva_originalmente.id, True)
    assert actualizada.activa is True

    recargado = carga.cargar_fuentes_noticias()
    por_id = {f.id: f for f in recargado.fuentes}
    assert por_id[inactiva_originalmente.id].activa is True
    assert por_id[activa_originalmente.id].activa is True  # las demás no se tocan


def _propia_cruda(**cambios) -> dict:
    base = _fuente(id="propia_medio_test", host_permitidos=["www.ejemplo-inventado.test"], activa=False)
    base.update(
        {"propia": True, "nota_terminos": "s/d", "oficial": False, "texto_completo": False, "ejes_sugeridos": []}
    )
    base.update(cambios)
    base["url_verificada"] = cambios.get("url_verificada")
    return base


def _escribir_usuario(tmp_path: Path, *, activas: dict | None = None, propias: list | None = None) -> None:
    (tmp_path / "fuentes_noticias_usuario.json").write_text(
        json.dumps({"activas": activas or {}, "propias": propias or []}), encoding="utf-8"
    )


def test_activar_fuente_usuario_sin_url_verificada_falla(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(rutas, "DATOS", tmp_path)
    _escribir_usuario(tmp_path, propias=[_propia_cruda()])
    with pytest.raises(ErrorConfiguracion):
        carga.activar_fuente_usuario("propia_medio_test", True)
    activas = json.loads((tmp_path / "fuentes_noticias_usuario.json").read_text(encoding="utf-8"))["activas"]
    assert activas == {}


def test_el_catalogo_de_fabrica_no_tiene_fuentes_sin_direccion():
    for f in carga.cargar_fuentes_noticias().fuentes:
        assert f.url is not None and f.url_verificada is not None, f.id


def test_catalogo_incluye_las_fuentes_nuevas_y_ya_no_las_que_no_tienen_feed():
    por_id = {f.id: f for f in carga.cargar_fuentes_noticias().fuentes}
    for fid in (
        "infobae_economia",
        "lanacion_economia",
        "ambito_finanzas",
        "eleconomista_economia",
        "pagina12_economia",
    ):
        assert por_id[fid].ambito == "nacional" and por_id[fid].activa is True, fid
        assert por_id[fid].url_verificada is not None and por_id[fid].url.startswith("https://"), fid
    assert por_id["mercopress"].ambito == "internacional" and por_id["mercopress"].activa is True
    for fid in ("cronista", "bloomberg_linea", "ap_economia"):
        assert fid not in por_id


def test_ids_desconocidos_en_el_archivo_de_usuario_se_ignoran(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(rutas, "DATOS", tmp_path)
    _escribir_usuario(
        tmp_path, activas={"cronista": True, "bloomberg_linea": True, "ap_economia": False, "ya_no_existe": True}
    )
    catalogo = carga.cargar_fuentes_noticias()
    assert {"cronista", "bloomberg_linea", "ap_economia", "ya_no_existe"}.isdisjoint({f.id for f in catalogo.fuentes})


def test_preferencia_de_usuario_se_aplica_a_las_fuentes_propias(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(rutas, "DATOS", tmp_path)
    propia = _propia_cruda(url_verificada="2026-12-19")
    _escribir_usuario(tmp_path, propias=[propia])
    assert next(f for f in carga.cargar_fuentes_noticias().fuentes if f.id == "propia_medio_test").activa is False
    carga.activar_fuente_usuario("propia_medio_test", True)
    assert next(f for f in carga.cargar_fuentes_noticias().fuentes if f.id == "propia_medio_test").activa is True
    carga.activar_fuente_usuario("propia_medio_test", False)
    assert next(f for f in carga.cargar_fuentes_noticias().fuentes if f.id == "propia_medio_test").activa is False


def test_propia_sin_verificar_con_preferencia_activa_se_carga_inactiva_sin_romper(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(rutas, "DATOS", tmp_path)
    _escribir_usuario(tmp_path, activas={"propia_medio_test": True}, propias=[_propia_cruda()])
    propia = next(f for f in carga.cargar_fuentes_noticias().fuentes if f.id == "propia_medio_test")
    assert propia.activa is False


def test_activar_fuente_usuario_id_desconocido_falla(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(rutas, "DATOS", tmp_path)
    with pytest.raises(ErrorConfiguracion):
        carga.activar_fuente_usuario("no_existe_esta_fuente", True)


class _Sondeo:
    """Resultado de sondeo simulado (la capa `config` no conoce el tipo real, solo estos atributos)."""

    def __init__(self, es_feed=True, es_pagina=False, items=7, titulo=None, candidatos=(), motivo=None):
        self.es_feed, self.es_pagina, self.items = es_feed, es_pagina, items
        self.titulo, self.candidatos, self.motivo = titulo, tuple(candidatos), motivo


def _agregar(url="https://medio-propio.test/rss", id_fuente="medio_propio_prueba", sondeo=None, **extra):
    return carga.agregar_fuente_usuario(
        id_fuente=id_fuente,
        nombre="Medio de prueba",
        url=url,
        ambito="nacional",
        idioma="es",
        validar_url=validar_url_publica_https,
        host_de_url=host_de_url,
        sondear_feed=(lambda _u: sondeo or _Sondeo()),
        **extra,
    )


def test_agregar_fuente_usuario_con_feed_valido_queda_inactiva_propia_y_verificada_hoy(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(rutas, "DATOS", tmp_path)
    with mock.patch(
        "socket.getaddrinfo",
        return_value=[(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))],
    ):
        nueva = _agregar()
    assert nueva.activa is False
    assert nueva.propia is True
    assert nueva.url_verificada == hoy()

    recargado = carga.cargar_fuentes_noticias()
    assert any(f.id == "medio_propio_prueba" for f in recargado.fuentes)
    # y ahora se puede activar y queda activa
    carga.activar_fuente_usuario("medio_propio_prueba", True)
    assert next(f for f in carga.cargar_fuentes_noticias().fuentes if f.id == "medio_propio_prueba").activa is True


def test_agregar_fuente_usuario_que_es_una_pagina_no_se_guarda_y_trae_candidatos(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(rutas, "DATOS", tmp_path)
    sondeo = _Sondeo(es_feed=False, es_pagina=True, items=0, candidatos=("c1", "c2"), motivo="Es una página.")
    with mock.patch(
        "socket.getaddrinfo",
        return_value=[(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))],
    ):
        with pytest.raises(FuenteNoEsFeed) as exc:
            _agregar(sondeo=sondeo)
    assert exc.value.candidatos == ("c1", "c2")
    assert exc.value.motivo == "Es una página."
    assert not (tmp_path / "fuentes_noticias_usuario.json").exists()


def test_agregar_fuente_usuario_que_no_se_pudo_leer_no_se_guarda_y_trae_el_motivo(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(rutas, "DATOS", tmp_path)
    sondeo = _Sondeo(es_feed=False, items=0, motivo="No se pudo leer la dirección: HTTP 404")
    with mock.patch(
        "socket.getaddrinfo",
        return_value=[(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))],
    ):
        with pytest.raises(FuenteNoLegible) as exc:
            _agregar(sondeo=sondeo)
    assert "404" in exc.value.motivo
    assert not (tmp_path / "fuentes_noticias_usuario.json").exists()


def test_agregar_fuente_usuario_rechaza_host_no_publico_sin_sondear(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(rutas, "DATOS", tmp_path)
    llamadas: list[str] = []

    def _sondeo(u):
        llamadas.append(u)
        return _Sondeo()

    with pytest.raises(ErrorConfiguracion):
        carga.agregar_fuente_usuario(
            id_fuente="medio_malicioso",
            nombre="x",
            url="https://localhost/rss",
            ambito="nacional",
            idioma="es",
            validar_url=validar_url_publica_https,
            host_de_url=host_de_url,
            sondear_feed=_sondeo,
        )
    assert llamadas == []


def test_agregar_fuente_usuario_id_duplicado_falla(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(rutas, "DATOS", tmp_path)
    existente = carga.cargar_fuentes_noticias().fuentes[0]
    with pytest.raises(ErrorConfiguracion):
        _agregar(url="https://otra-cosa.test/rss", id_fuente=existente.id)


def test_marcar_fuente_verificada_actualiza_la_propia_sin_verificar(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(rutas, "DATOS", tmp_path)
    _escribir_usuario(tmp_path, propias=[_propia_cruda()])
    actualizada = carga.marcar_fuente_verificada("propia_medio_test")
    assert actualizada.url_verificada == hoy()
    assert (
        next(f for f in carga.cargar_fuentes_noticias().fuentes if f.id == "propia_medio_test").url_verificada == hoy()
    )
    with pytest.raises(ErrorConfiguracion):
        carga.marcar_fuente_verificada("bcra_comunicaciones_a")  # las de fábrica no se tocan
    carga.activar_fuente_usuario("propia_medio_test", True)


def test_esquemas_del_observatorio_exportados_estan_al_dia(tmp_path: Path):
    generados = carga.exportar_esquemas_observatorio(tmp_path)
    assert {p.name for p in generados} == {
        "fuentes_noticias.schema.json",
        "ejes_economicos.schema.json",
        "observatorio.schema.json",
        "agenda.schema.json",
        "estudio_economico.schema.json",
    }
    for p in generados:
        destino = rutas.CONFIG / "esquemas" / p.name
        assert destino.is_file(), f"Falta esquema exportado: {destino}"
        assert json.loads(destino.read_text(encoding="utf-8")) == json.loads(p.read_text(encoding="utf-8"))
