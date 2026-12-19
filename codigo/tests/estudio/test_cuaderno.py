"""G18: el cuaderno arma marcas `{{est.*}}` con procedencia, deriva lo que se puede y declara lo que falta."""

from __future__ import annotations

from datetime import date, timedelta

from inversor.dominio.estudio.cuaderno import INDICADORES, armar_cuaderno, sustituir_marcas

HOY = date(2026, 12, 18)


def _mensual(valores, ultimo=date(2026, 11, 1)):
    y, m = ultimo.year, ultimo.month
    puntos = []
    for v in reversed(valores):
        puntos.append((date(y, m, 1), v))
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    return sorted(puntos)


def _diaria(valor, dias=400):
    return [(HOY - timedelta(days=dias - 1 - i), valor + i * 0.1) for i in range(dias)]


def test_cada_indicador_declara_su_serie_fuente_y_tipo():
    ids = [i.id for i in INDICADORES]
    assert len(ids) == len(set(ids))
    for i in INDICADORES:
        assert i.serie and i.fuente and i.tipo in {"nivel", "tasa", "flujo_pct"} and i.nombre


def test_las_marcas_llevan_valor_fecha_y_fuente():
    c = armar_cuaderno({"bcra:badlar": _diaria(30.0)}, HOY)
    h = c.hechos["est.ar.badlar.valor"]
    assert h.fuente == "BCRA" and h.fecha == HOY and h.unidad == "% TNA"
    assert h.texto == "69,9 % TNA"
    assert "est.ar.badlar.tendencia" in c.hechos


def test_lo_que_no_hay_figura_como_faltante_y_no_como_valor():
    c = armar_cuaderno({}, HOY)
    assert "ar.badlar" in c.faltantes
    assert "est.ar.badlar.valor" not in c.hechos


def test_deriva_tasa_real_si_estan_badlar_y_rem():
    series = {"bcra:badlar": [(HOY, 30.0)], "bcra:rem_12m": [(HOY, 24.0)]}
    c = armar_cuaderno(series, HOY)
    h = c.hechos["est.deriv.tasa_real_ex_ante"]
    assert h.fuente == "BCRA" and h.valor is not None and 8.0 < h.valor < 9.0
    assert "est.deriv.tasa_real_ex_ante" not in armar_cuaderno({"bcra:badlar": [(HOY, 30.0)]}, HOY).hechos


def test_brecha_con_ccl_y_oficial():
    c = armar_cuaderno({"dolar:ccl": [(HOY, 1500.0)], "dolar:oficial": [(HOY, 1400.0)]}, HOY)
    assert round(c.hechos["est.deriv.brecha_ccl"].valor, 2) == 7.14


def test_inflacion_de_eeuu_sale_del_ipc_bajado():
    c = armar_cuaderno({"macro:cpi_eeuu": _mensual([300.0 * 1.0025**i for i in range(14)])}, HOY)
    h = c.hechos["est.mundo.cpi_eeuu.anual"]
    assert round(h.valor, 2) == 3.04 and h.fuente == "BLS"


def test_sustituir_marcas_reemplaza_y_avisa_las_desconocidas():
    c = armar_cuaderno({"bcra:badlar": [(HOY, 30.0)]}, HOY)
    texto, desconocidas = sustituir_marcas("La BADLAR está en {{est.ar.badlar.valor}} y {{est.ar.nada.valor}}.", c)
    assert "{{est.ar.badlar.valor}}" not in texto and "30" in texto
    assert desconocidas == ["est.ar.nada.valor"]
    assert "s/d" in texto


def test_el_cuaderno_se_puede_pasar_a_la_ia_sin_montos_ni_datos_personales():
    c = armar_cuaderno({"bcra:badlar": _diaria(30.0)}, HOY)
    filas = c.para_prompt()
    assert filas and all(isinstance(f, str) for f in filas)
    assert any("est.ar.badlar.valor" in f for f in filas)
