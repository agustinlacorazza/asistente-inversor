"""Pruebas de aplicación: `evaluar_senales_vencidas`, orquestación sin IA (E28, `15/04` §5)."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from inversor.adaptadores.base import RepositorioSQLite, observatorio_repo
from inversor.aplicacion import observatorio as app_obs

CFG_SEGUIMIENTO = {
    "meses_sigma": 36,
    "ventanas_minimas": 2,
    "k": {"leve": "0.1", "moderada": "1", "fuerte": "2"},
    "observaciones_minimas": 20,
}


def _serie_tendencia(desde: date, hasta: date, inicio_valor: float, paso: float) -> list[tuple[date, float]]:
    puntos = []
    valor = inicio_valor
    d = desde
    while d <= hasta:
        puntos.append((d, valor))
        valor += paso
        d += timedelta(days=1)
    return puntos


def _tesis_con_senal(repo, *, fecha: str, serie="ar.riesgo", condicion="sube", plazo_dias=30):
    cur = repo.conexion.execute(
        "INSERT INTO corridas (fecha, creado, estado, json) VALUES (?,?,?,?)", (fecha, "t", "ok", "{}")
    )
    repo.conexion.commit()
    corrida_id = int(cur.lastrowid)
    cur = repo.conexion.execute(
        "INSERT INTO analisis_ia (corrida_id, version, estado, proveedor, modelo, "
        "huella_foto, huella_config, huella_textos, costo_usd, creado) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (corrida_id, 1, "completo", "claude", "m1", "hf", "hc", "ht", 0.0, fecha + "T15:00:00Z"),
    )
    repo.conexion.commit()
    analisis_id = int(cur.lastrowid)
    tesis_id = observatorio_repo.guardar_tesis(
        repo.conexion,
        {
            "panorama": {},
            "senales": [
                {
                    "serie": serie,
                    "condicion": condicion,
                    "magnitud": "leve",
                    "plazo_dias": plazo_dias,
                    "escenario": "base",
                    "descripcion": "prueba",
                }
            ],
        },
        analisis_id=analisis_id,
        corrida_id=corrida_id,
        dossier_id=None,
        tesis_anterior_id=None,
        fecha=fecha,
        estado="lista",
        revision=None,
        quitadas=0,
        proveedor="claude",
        modelo="m1",
        huella="a" * 64,
    )
    return tesis_id, corrida_id


def test_evaluar_senales_vencidas_persiste_resultado(tmp_path: Path):
    repo = RepositorioSQLite.abrir(tmp_path / "seg.db")
    fecha_tesis = date(2026, 11, 8)
    _tesis_con_senal(repo, fecha=fecha_tesis.isoformat(), plazo_dias=30)

    puntos = _serie_tendencia(date(2023, 1, 1), date(2026, 12, 20), 500, 0.01)
    repo.guardar_serie("riesgo_pais", puntos, fuente="prueba")

    resumen = app_obs.evaluar_senales_vencidas(
        repo.conexion,
        repo_obs=observatorio_repo,
        repo_mercado=repo,
        observatorio_cfg={"seguimiento": CFG_SEGUIMIENTO},
        reglas_publicacion={"riesgo_pais": {"tipo": "habiles", "dias": 1}},
        feriados=frozenset(),
        fecha_corrida="2026-12-10",
    )
    assert resumen["evaluadas"] == 1
    assert resumen["pendientes"] == 1

    evaluaciones = observatorio_repo.listar_evaluaciones_con_senal(repo.conexion)
    assert len(evaluaciones) == 1
    assert evaluaciones[0]["resultado"] in ("cumplida", "no_cumplida", "sin_datos")
    assert evaluaciones[0]["version_metodo"] == resumen["version_metodo"]

    # Reevaluar con la misma versión del método no agrega filas nuevas.
    otra = app_obs.evaluar_senales_vencidas(
        repo.conexion,
        repo_obs=observatorio_repo,
        repo_mercado=repo,
        observatorio_cfg={"seguimiento": CFG_SEGUIMIENTO},
        reglas_publicacion={"riesgo_pais": {"tipo": "habiles", "dias": 1}},
        feriados=frozenset(),
        fecha_corrida="2026-12-10",
    )
    assert otra["evaluadas"] == 0
    assert otra["pendientes"] == 0
    assert len(observatorio_repo.listar_evaluaciones_con_senal(repo.conexion)) == 1


def test_evaluar_senales_vencidas_ignora_serie_no_evaluable(tmp_path: Path):
    repo = RepositorioSQLite.abrir(tmp_path / "seg2.db")
    _tesis_con_senal(repo, fecha="2026-11-08", serie="ar.no_existe", plazo_dias=30)

    resumen = app_obs.evaluar_senales_vencidas(
        repo.conexion,
        repo_obs=observatorio_repo,
        repo_mercado=repo,
        observatorio_cfg={"seguimiento": CFG_SEGUIMIENTO},
        reglas_publicacion={},
        feriados=frozenset(),
        fecha_corrida="2026-12-10",
    )
    assert resumen["evaluadas"] == 0
    assert resumen["pendientes"] == 1
