"""G18: la inflación de EE. UU. se calcula sola del IPC publicado; nadie la carga a mano."""

from __future__ import annotations

from datetime import date

from inversor.dominio.planes.inflacion_eeuu import con_inflacion_eeuu, interanual_pct


def _indice(hasta: date, meses: int, base: float = 300.0, mensual: float = 0.0025):
    puntos = []
    y, m = hasta.year, hasta.month
    for i in range(meses):
        puntos.append((date(y, m, 1), base * (1 + mensual) ** (meses - 1 - i)))
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    return sorted(puntos)


def test_interanual_compara_el_ultimo_mes_con_el_mismo_mes_del_ano_anterior():
    serie = _indice(date(2026, 11, 1), 14)
    pct, fecha = interanual_pct(serie)
    assert fecha == date(2026, 11, 1)
    assert round(pct, 3) == round(((1 + 0.0025) ** 12 - 1) * 100, 3)


def test_sin_doce_meses_de_historia_no_inventa():
    assert interanual_pct(_indice(date(2026, 11, 1), 8)) is None
    assert interanual_pct([]) is None


def test_si_falta_el_mes_exacto_del_ano_anterior_no_aproxima():
    serie = [p for p in _indice(date(2026, 11, 1), 14) if p[0] != date(2025, 11, 1)]
    assert interanual_pct(serie) is None


def test_un_valor_cargado_a_mano_gana_y_no_se_pisa():
    cfg = {"tipo_de_cambio_real": {"inflacion_eeuu_anual_pct": 2.4, "fuente": "X", "fecha": "2026-12-01"}}
    nuevo, aviso = con_inflacion_eeuu(cfg, _indice(date(2026, 11, 1), 14), hoy=date(2026, 12, 18))
    assert nuevo["tipo_de_cambio_real"]["inflacion_eeuu_anual_pct"] == 2.4
    assert aviso is None


def test_sin_valor_cargado_usa_la_serie_con_fuente_y_fecha_y_no_toca_el_original():
    cfg = {"tipo_de_cambio_real": {"inflacion_eeuu_anual_pct": None, "fuente": None, "fecha": None}}
    nuevo, aviso = con_inflacion_eeuu(cfg, _indice(date(2026, 11, 1), 14), hoy=date(2026, 12, 18))
    tc = nuevo["tipo_de_cambio_real"]
    assert round(tc["inflacion_eeuu_anual_pct"], 2) == 3.04
    assert "BLS" in tc["fuente"] and tc["fecha"] == "2026-11-01"
    assert aviso is None
    assert cfg["tipo_de_cambio_real"]["inflacion_eeuu_anual_pct"] is None


def test_un_dato_viejo_se_usa_pero_avisa():
    cfg = {"tipo_de_cambio_real": {"inflacion_eeuu_anual_pct": None, "fuente": None, "fecha": None}}
    nuevo, aviso = con_inflacion_eeuu(cfg, _indice(date(2026, 3, 1), 14), hoy=date(2026, 12, 18))
    assert nuevo["tipo_de_cambio_real"]["inflacion_eeuu_anual_pct"] is not None
    assert aviso and "03/2026" in aviso


def test_sin_serie_queda_sin_dato_y_lo_dice():
    cfg = {"tipo_de_cambio_real": {"inflacion_eeuu_anual_pct": None, "fuente": None, "fecha": None}}
    nuevo, aviso = con_inflacion_eeuu(cfg, [], hoy=date(2026, 12, 18))
    assert nuevo["tipo_de_cambio_real"]["inflacion_eeuu_anual_pct"] is None
    assert aviso is None  # el aviso de «s/d» ya lo da el mercado; este módulo no lo duplica


def test_un_valor_absurdo_se_descarta():
    serie = _indice(date(2026, 11, 1), 14, mensual=0.20)
    cfg = {"tipo_de_cambio_real": {"inflacion_eeuu_anual_pct": None, "fuente": None, "fecha": None}}
    nuevo, _ = con_inflacion_eeuu(cfg, serie, hoy=date(2026, 12, 18))
    assert nuevo["tipo_de_cambio_real"]["inflacion_eeuu_anual_pct"] is None
