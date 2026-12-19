"""G18: el cuaderno se arma desde la base (series y fotos) sin red ni datos de la persona."""

from __future__ import annotations

from datetime import date, timedelta

from inversor.adaptadores.base import RepositorioSQLite
from inversor.aplicacion.cuaderno_estudio import construir_cuaderno

HOY = date(2026, 12, 18)


def test_lee_series_y_fotos_y_declara_lo_que_falta(tmp_path):
    repo = RepositorioSQLite.abrir(tmp_path / "t.db")
    try:
        repo.guardar_serie("bcra:badlar", [(HOY - timedelta(days=i), 30.0) for i in range(5)], "BCRA")
        repo.guardar_serie("bcra:rem_12m", [(HOY, 24.0)], "BCRA")
        repo.guardar_foto("letras", [{"ticker": "S1", "vence": "2027-03-01", "tea": 0.30, "volumen": 2.0e9}])
        repo.guardar_foto(
            "bonos_cer", {"bonos": [{"ticker": "X", "tirPorcentaje": 5.0, "fechaVencimiento": "2027-03-10"}]}
        )
        c = construir_cuaderno(repo, HOY)
        assert c.hechos["est.ar.badlar.valor"].valor == 30.0
        assert c.hechos["est.deriv.tasa_real_ex_ante"].valor is not None
        assert c.hechos["est.deriv.liquidez_letras_ars"].valor == 2.0e9
        assert "ar.emae" in c.faltantes
    finally:
        repo.cerrar()
