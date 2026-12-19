"""G18: los planes usan la inflación de EE. UU. bajada del IPC, sin carga manual."""

from __future__ import annotations

from datetime import date

from inversor.adaptadores.base import RepositorioSQLite
from inversor.aplicacion import planes


def _guardar_ipc(repo, hasta=date(2026, 11, 1), meses=14, mensual=0.0025):
    y, m = hasta.year, hasta.month
    puntos = []
    for i in range(meses):
        puntos.append((date(y, m, 1), 300.0 * (1 + mensual) ** (meses - 1 - i)))
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    repo.guardar_serie("macro:cpi_eeuu", sorted(puntos), "BLS")


def test_la_configuracion_efectiva_completa_la_inflacion_desde_la_serie(tmp_path):
    repo = RepositorioSQLite.abrir(tmp_path / "t.db")
    try:
        _guardar_ipc(repo)
        cfg, aviso = planes.planes_config_efectiva(repo, hoy=date(2026, 12, 18))
        tc = cfg["tipo_de_cambio_real"]
        assert round(tc["inflacion_eeuu_anual_pct"], 2) == 3.04
        assert tc["fecha"] == "2026-11-01" and "BLS" in tc["fuente"]
        assert aviso is None
    finally:
        repo.cerrar()


def test_sin_serie_sigue_en_sin_dato(tmp_path):
    repo = RepositorioSQLite.abrir(tmp_path / "t.db")
    try:
        cfg, _ = planes.planes_config_efectiva(repo, hoy=date(2026, 12, 18))
        assert cfg["tipo_de_cambio_real"]["inflacion_eeuu_anual_pct"] is None
    finally:
        repo.cerrar()
