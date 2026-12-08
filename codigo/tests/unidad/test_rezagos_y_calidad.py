"""Pruebas unitarias de rezagos de publicación (sin mirar al futuro) y controles de calidad."""

from __future__ import annotations

from datetime import date

from inversor.adaptadores.base.adaptador import RepositorioSQLite
from inversor.adaptadores.fuentes.calidad import evaluar_calidad
from inversor.config.carga import config
from inversor.dominio.mercado.rezagos import disponible_en, fecha_publicacion


def test_rezago_con_serie_trampa_no_mira_al_futuro():
    reglas = config("universo")["publicacion"]
    # Inflación de noviembre 2026 (fecha_dato = 2026-11-30) se conoce recién ~15 días después del fin de mes.
    puntos = [
        (date(2026, 10, 31), 0.025),
        (date(2026, 11, 30), 0.099),  # serie trampa: solo visible desde ~15 dic
    ]
    assert fecha_publicacion("bcra:inflacion_mensual", date(2026, 11, 30), reglas) >= date(2026, 12, 15)

    al_10_dic = disponible_en("bcra:inflacion_mensual", puntos, date(2026, 12, 10), reglas)
    assert [p[0] for p in al_10_dic] == [date(2026, 10, 31)]

    al_16_dic = disponible_en("bcra:inflacion_mensual", puntos, date(2026, 12, 16), reglas)
    assert len(al_16_dic) == 2

    # SPY de hoy (2026-12-08) recién disponible el siguiente día hábil (2026-12-09 o 2026-12-10 si hay feriado)
    feriados = frozenset({date(2026, 12, 9)})
    assert fecha_publicacion("px:SPY", date(2026, 12, 8), reglas, feriados) == date(2026, 12, 10)


def test_controles_de_calidad_completos(tmp_path):
    repo = RepositorioSQLite.abrir(tmp_path / "calidad.db")
    universo = config("universo")
    bonos = config("bonos")
    hoy = date(2026, 12, 8)
    try:
        # Datos mínimos + errores provocados de 04 §7
        repo.guardar_serie("dolar:ccl", [(hoy, 1200.0)], "ArgentinaDatos")
        repo.guardar_serie("dolar:mep", [(hoy, 1150.0)], "ArgentinaDatos")
        repo.guardar_serie(
            "px:SPY",
            [
                (date(2026, 11, 10), 500.0),
                # hueco > 10 días hábiles + salto > 25%
                (date(2026, 12, 8), 700.0),
            ],
            "Yahoo",
        )
        # Valor imposible (riesgo país < 0 y fecha futura)
        repo.guardar_serie(
            "riesgo_pais",
            [(date(2026, 12, 8), -10.0), (date(2026, 12, 12), 700.0)],
            "ArgentinaDatos",
        )
        # Foto de bonos con MEP implícito lejano (> 5%) y volumen 0
        repo.guardar_foto(
            "arg_bonds",
            {
                "AL30": {"c": 130000.0, "v": 0},
                "AL30D": {"c": 100.0, "v": 0},
            },
        )
        # CCL implícito lejano (> 3%)
        repo.guardar_foto("ccl_implicito", {"GGAL": 1350.0})

        hallazgos = evaluar_calidad(repo, universo, hoy, bonos_datos=bonos)
        mensajes = " ".join(h.mensaje for h in hallazgos)
        assert "salto" in mensajes.lower()
        assert "hueco" in mensajes.lower()
        assert "mep" in mensajes.lower()
        assert "ccl" in mensajes.lower()
        assert "riesgo_pais" in mensajes.lower() or "imposible" in mensajes.lower()
        assert "futur" in mensajes.lower()
        assert any(h.severidad == "critico" for h in hallazgos)
    finally:
        repo.cerrar()
