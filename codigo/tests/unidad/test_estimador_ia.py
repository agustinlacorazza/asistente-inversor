"""Pruebas unitarias para el estimador puro de duración y línea de tiempo IA (RFC-017 / E32)."""

from __future__ import annotations

import math

import pytest
from inversor.dominio.ia.estimador import (
    MuestraVelocidadIA,
    PasoPlanIA,
    PlanEjecucionIA,
    es_modelo_razonador,
    estimar_duracion_plan,
    formatear_rango_humano,
    plazo_adaptativo_local,
    recalcular_eta_vivo,
)


def _pasos_tipicos(n_lectores: int = 17) -> tuple[PasoPlanIA, ...]:
    pasos: list[PasoPlanIA] = [
        PasoPlanIA(
            id="planes",
            etapa="planes",
            etiqueta_etapa="Explicación de planes",
            tarea="planes",
            paralelo_grupo="t0",
            tokens_entrada_est=1800,
            tokens_salida_base=900,
        )
    ]
    for idx in range(n_lectores):
        eid = f"AR-{idx:02d}"
        pasos.append(
            PasoPlanIA(
                id=f"lector:{eid}",
                etapa="observatorio_lectores",
                etiqueta_etapa="Lectura del Observatorio",
                tarea="lector_noticias",
                paralelo_grupo="t0",
                tokens_entrada_est=2400,
                tokens_salida_base=850,
            )
        )
    pasos.extend(
        [
            PasoPlanIA(
                id="analista_argentina",
                etapa="analistas",
                etiqueta_etapa="Analistas especializados",
                tarea="analista_argentina",
                paralelo_grupo="t1",
                tokens_entrada_est=2600,
                tokens_salida_base=1100,
            ),
            PasoPlanIA(
                id="analista_mundo",
                etapa="analistas",
                etiqueta_etapa="Analistas especializados",
                tarea="analista_mundo",
                paralelo_grupo="t1",
                tokens_entrada_est=2500,
                tokens_salida_base=1000,
            ),
            PasoPlanIA(
                id="vision",
                etapa="observatorio_vision",
                etiqueta_etapa="Visión económica",
                tarea="pensador",
                paralelo_grupo="t1",
                tokens_entrada_est=3200,
                tokens_salida_base=1400,
            ),
            PasoPlanIA(
                id="propuesta",
                etapa="propuesta",
                etiqueta_etapa="Propuesta y revisión de riesgo",
                tarea="estratega",
                paralelo_grupo="t2",
                tokens_entrada_est=2600,
                tokens_salida_base=1000,
            ),
            PasoPlanIA(
                id="redaccion:resumen",
                etapa="redaccion",
                etiqueta_etapa="Redacción y verificación",
                tarea="redactor_resumen",
                paralelo_grupo="t3",
                tokens_entrada_est=2200,
                tokens_salida_base=900,
            ),
        ]
    )
    return tuple(pasos)


def test_determinismo_estimacion_y_etiqueta_sin_segundos_cuando_falta_mucho() -> None:
    plan = PlanEjecucionIA(
        proveedor="local",
        modelo="qwen3:14b",
        perfil_hardware="gpu_alta",
        incluye_carga_modelo=True,
        pasos=_pasos_tipicos(17),
        lectores_totales=17,
        lectores_cacheados=0,
    )
    e1 = estimar_duracion_plan(plan, ())
    e2 = estimar_duracion_plan(plan, ())
    assert e1 == e2
    assert e1.origen == "prior_hardware"
    assert e1.p50_segundos > 300
    assert e1.p85_segundos > e1.p50_segundos
    assert e1.es_modelo_razonador is True
    assert e1.nota_razonamiento is not None
    assert e1.advertencia_cpu is None
    # Nunca segundos exactos como "04:13" ni "s" cuando supera 2 min
    assert "min" in e1.etiqueta_rango
    assert ":" not in e1.etiqueta_rango
    assert e1.etapas[0].orden == 1
    assert [et.estado for et in e1.etapas] == ["pendiente"] * len(e1.etapas)


def test_cpu_estandar_emite_advertencia_y_sin_modo_rapido() -> None:
    plan = PlanEjecucionIA(
        proveedor="local",
        modelo="gemma3:4b",
        perfil_hardware="cpu_estandar",
        incluye_carga_modelo=False,
        pasos=_pasos_tipicos(17),
        lectores_totales=17,
        lectores_cacheados=0,
    )
    est = estimar_duracion_plan(plan, ())
    assert est.advertencia_cpu is not None
    assert "CPU" in est.advertencia_cpu
    assert est.nota_razonamiento is None
    assert es_modelo_razonador("gemma3:4b") is False
    assert es_modelo_razonador("deepseek-r1:14b") is True


def test_calibracion_ewma_converge_y_filtra_muestras_anomalas() -> None:
    plan = PlanEjecucionIA(
        proveedor="local",
        modelo="qwen3:14b",
        perfil_hardware="gpu_alta",
        incluye_carga_modelo=False,
        pasos=_pasos_tipicos(5),
        lectores_totales=5,
        lectores_cacheados=0,
    )
    anomalas = [
        MuestraVelocidadIA(duracion_ms=0, tokens_entrada=100, tokens_salida=100),
        MuestraVelocidadIA(duracion_ms=-500, tokens_entrada=100, tokens_salida=100),
        MuestraVelocidadIA(duracion_ms=1000, tokens_entrada=100, tokens_salida=0),
        MuestraVelocidadIA(duracion_ms=9000, tokens_entrada=1000, tokens_salida=500, es_cold_start=True),
    ]
    # Solo anomalas/cold-start -> sigue como prior_hardware sin NaN ni cero
    est_anom = estimar_duracion_plan(plan, anomalas)
    assert est_anom.origen == "prior_hardware"
    assert not math.isnan(est_anom.tok_s_salida_estimado)
    assert est_anom.p50_segundos > 0

    buenas = [MuestraVelocidadIA(duracion_ms=10000, tokens_entrada=2000, tokens_salida=900) for _ in range(12)]
    est_cal = estimar_duracion_plan(plan, buenas)
    assert est_cal.origen == "calibrado"
    assert est_cal.muestras_equipo == 12
    assert "12 ejecuciones" in est_cal.nota_transparencia


def test_recalcular_eta_vivo_no_retrocede_y_no_congela_en_cero() -> None:
    plan = PlanEjecucionIA(
        proveedor="local",
        modelo="qwen3:14b",
        perfil_hardware="gpu_alta",
        incluye_carga_modelo=False,
        pasos=_pasos_tipicos(3),
        lectores_totales=3,
        lectores_cacheados=0,
    )
    est = estimar_duracion_plan(plan, ())
    vivo1 = recalcular_eta_vivo(
        plan,
        est,
        pasos_completados={"planes", "lector:AR-00"},
        pasos_fallidos=set(),
        paso_en_curso="lector:AR-01",
        observaciones_vivo=[MuestraVelocidadIA(duracion_ms=20000, tokens_entrada=2200, tokens_salida=1200)],
        duraciones_etapa_ms={"planes": 20000},
        transcurrido_total_s=22.0,
        progreso_previo=0.0,
    )
    assert 0.0 < vivo1.progreso_ponderado < 1.0
    assert vivo1.eta_p50_segundos >= 15
    assert vivo1.etapas[0].estado == "hecha"
    assert vivo1.etapas[0].duracion_real_ms == 20000
    assert vivo1.etapas[1].estado == "en_curso"

    # Incluso cuando el tiempo transcurrido supera el P85 original, nunca dice 0 s ni retrocede
    vivo2 = recalcular_eta_vivo(
        plan,
        est,
        pasos_completados={"planes", "lector:AR-00"},
        pasos_fallidos=set(),
        paso_en_curso="lector:AR-01",
        observaciones_vivo=[MuestraVelocidadIA(duracion_ms=20000, tokens_entrada=2200, tokens_salida=1200)],
        duraciones_etapa_ms={"planes": 20000},
        transcurrido_total_s=float(est.p85_segundos + 180),
        progreso_previo=vivo1.progreso_ponderado + 0.2,
    )
    assert vivo2.progreso_ponderado >= vivo1.progreso_ponderado + 0.2
    assert "0 s" not in vivo2.etiqueta_eta
    assert vivo2.eta_p50_segundos >= 15


def test_formateo_rango_humano_y_plazo_adaptativo() -> None:
    assert "min" in formatear_rango_humano(320, 440, restante=True)
    assert "15" in formatear_rango_humano(12, 20, restante=True)
    assert "Tardando más de lo previsto" in formatear_rango_humano(60, 90, restante=True, demora_extra=True)
    assert plazo_adaptativo_local(90.0, "gpu_alta") == pytest.approx(144.0)
    assert plazo_adaptativo_local(90.0, "gpu_media") == pytest.approx(180.0)
    assert plazo_adaptativo_local(120.0, "cpu_estandar") == pytest.approx(270.0)
