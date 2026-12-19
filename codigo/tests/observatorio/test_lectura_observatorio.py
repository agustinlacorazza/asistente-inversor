"""G17: rehacer solo la lectura del Observatorio (sin tocar el resto del informe) con el motor elegido."""

from __future__ import annotations

from pathlib import Path

from inversor.adaptadores.base import RepositorioSQLite, observatorio_repo
from inversor.api import dependencias as deps
from inversor.aplicacion import evaluacion_ia, lectura_observatorio
from inversor.aplicacion.modelos_ia import TipoTarea
from inversor.config.carga import cargar_ejes
from inversor.config.carga import perfil as cargar_perfil
from inversor.dominio.observatorio.clasificacion import clasificar, version_clasificador
from inversor.nucleo import rutas

from tests.observatorio.test_conexion_ia_observatorio_e2e import _doc_ejemplo, _PasarelaObservatorioCompleta

TAREAS_PERMITIDAS = {
    TipoTarea.LECTOR_NOTICIAS,
    TipoTarea.PENSADOR,
    TipoTarea.CRITICO_TESIS,
    TipoTarea.REPARAR_SALIDA,
}


def _armar(tmp_path: Path):
    datos_dir = tmp_path / "datos"
    datos_dir.mkdir(parents=True, exist_ok=True)
    rutas.DATOS = datos_dir
    repo = RepositorioSQLite.abrir(datos_dir / "inversor.db")
    datos = dict(evaluacion_ia.casos_evaluacion_fijos()[0])
    datos["fecha"] = "2026-12-08"
    datos["estado"] = "ok"
    corrida_id = repo.guardar_corrida(datos, [])
    return repo, datos, corrida_id


def _sembrar_noticia(repo):
    ejes = cargar_ejes()
    doc = _doc_ejemplo(
        "https://www.bcra.gob.ar/comunicado-ejemplo-1",
        titulo="ejemplo inventado: comunicado monetario de diciembre del bcra",
        resumen="El directorio aprobó cambios de política monetaria para tasas y encajes.",
        texto="En la reunión semanal se redujo los encajes bancarios al 15% desde enero para sostener reservas.",
    )
    clasif = clasificar(doc, ejes.ejes, ejes_sugeridos=["AR-MON"])
    observatorio_repo.guardar_lote_fuente(
        repo.conexion,
        [(doc, clasif)],
        version_clasificador=version_clasificador(ejes.ejes),
        obtenido_iso="2026-12-08T14:00:00+00:00",
    )


def test_rehacer_lectura_no_llama_a_los_analistas_ni_al_estratega(tmp_path: Path):
    from inversor.aplicacion import analisis_ia

    ant = rutas.DATOS
    repo, datos, corrida_id = _armar(tmp_path)
    try:
        _sembrar_noticia(repo)
        perfil = cargar_perfil()
        base = analisis_ia.ejecutar(
            repo,
            corrida_id,
            datos,
            perfil,
            _PasarelaObservatorioCompleta(),
            repo_obs=observatorio_repo,
            preparar_dossier_fn=deps._preparar_dossiers_de_corrida,
        )
        pasarela = _PasarelaObservatorioCompleta()
        res = lectura_observatorio.rehacer_lectura(
            repo,
            corrida_id,
            datos,
            perfil,
            pasarela,
            repo_obs=observatorio_repo,
            preparar_dossier_fn=deps._preparar_dossiers_de_corrida,
            forzar=True,
        )
        assert res["estado"] in ("lista", "parcial")
        assert res["analisis_version"] == base["version"] + 1
        assert {p.tarea for p in pasarela.pedidos} <= TAREAS_PERMITIDAS

        nuevo = repo.leer_analisis(corrida_id, res["analisis_version"])
        por_nombre = {s["seccion"]: s for s in nuevo["secciones"]}
        assert por_nombre["vision"]["estado"] in ("lista", "parcial")
        assert por_nombre["resumen"]["estado"] == "lista"  # copiado del análisis anterior
        assert nuevo["reutilizado_de"] == base["id"]
        tesis = observatorio_repo.leer_tesis_de_analisis(repo.conexion, nuevo["id"])
        assert tesis is not None
        # el análisis anterior queda intacto (nunca se pisa)
        anterior = repo.leer_analisis(corrida_id, base["version"])
        assert {s["seccion"] for s in anterior["secciones"]} == {s["seccion"] for s in base["secciones"]}
    finally:
        repo.cerrar()
        rutas.DATOS = ant


def test_rehacer_lectura_sin_noticias_no_crea_version(tmp_path: Path):
    ant = rutas.DATOS
    repo, datos, corrida_id = _armar(tmp_path)
    try:
        pasarela = _PasarelaObservatorioCompleta()
        res = lectura_observatorio.rehacer_lectura(
            repo,
            corrida_id,
            datos,
            cargar_perfil(),
            pasarela,
            repo_obs=observatorio_repo,
            preparar_dossier_fn=deps._preparar_dossiers_de_corrida,
        )
        assert res["estado"] == "no_disponible"
        assert res["analisis_version"] is None
        assert pasarela.pedidos == []
        assert repo.leer_analisis(corrida_id) is None
    finally:
        repo.cerrar()
        rutas.DATOS = ant
