"""Pruebas basadas en propiedades para el estimador puro de tiempo IA (RFC-017 / E32)."""

from __future__ import annotations

from hypothesis import given
from hypothesis import strategies as st
from inversor.dominio.ia.estimador import (
    MuestraVelocidadIA,
    PasoPlanIA,
    PlanEjecucionIA,
    estimar_duracion_plan,
)


def _pasos(n: int) -> tuple[PasoPlanIA, ...]:
    return tuple(
        PasoPlanIA(
            id=f"lector:E-{i}",
            etapa="observatorio_lectores",
            etiqueta_etapa="Lectura del Observatorio",
            tarea="lector_noticias",
            paralelo_grupo="t0",
            tokens_entrada_est=2200,
            tokens_salida_base=900,
        )
        for i in range(n)
    )


@given(
    n_chico=st.integers(min_value=1, max_value=10),
    delta=st.integers(min_value=1, max_value=10),
    perfil=st.sampled_from(["gpu_alta", "gpu_media", "cpu_estandar", "nube"]),
    modelo=st.sampled_from(["qwen3:14b", "gemma3:12b", "deepseek-r1:14b", "gemini-2.5-flash"]),
)
def test_monotonia_agregar_pasos_no_disminuye_estimacion(
    n_chico: int,
    delta: int,
    perfil: str,
    modelo: str,
) -> None:
    p1 = PlanEjecucionIA(
        proveedor="local" if perfil != "nube" else "gemini",
        modelo=modelo,
        perfil_hardware=perfil,  # type: ignore[arg-type]
        incluye_carga_modelo=False,
        pasos=_pasos(n_chico),
        lectores_totales=n_chico,
    )
    p2 = PlanEjecucionIA(
        proveedor=p1.proveedor,
        modelo=modelo,
        perfil_hardware=perfil,  # type: ignore[arg-type]
        incluye_carga_modelo=False,
        pasos=_pasos(n_chico + delta),
        lectores_totales=n_chico + delta,
    )
    e1 = estimar_duracion_plan(p1, ())
    e2 = estimar_duracion_plan(p2, ())
    assert e2.p50_segundos >= e1.p50_segundos
    assert e2.p85_segundos >= e1.p85_segundos


@given(
    dur_rapida=st.integers(min_value=3000, max_value=12000),
    factor_lenta=st.integers(min_value=2, max_value=5),
)
def test_monotonia_menor_velocidad_no_acorta_estimacion(dur_rapida: int, factor_lenta: int) -> None:
    plan = PlanEjecucionIA(
        proveedor="local",
        modelo="qwen3:14b",
        perfil_hardware="gpu_alta",
        incluye_carga_modelo=False,
        pasos=_pasos(6),
        lectores_totales=6,
    )
    m_rapidas = [MuestraVelocidadIA(duracion_ms=dur_rapida, tokens_entrada=1500, tokens_salida=1000) for _ in range(8)]
    m_lentas = [
        MuestraVelocidadIA(duracion_ms=dur_rapida * factor_lenta, tokens_entrada=1500, tokens_salida=1000)
        for _ in range(8)
    ]
    e_rap = estimar_duracion_plan(plan, m_rapidas)
    e_len = estimar_duracion_plan(plan, m_lentas)
    assert e_len.p50_segundos >= e_rap.p50_segundos
    assert e_len.tok_s_salida_estimado <= e_rap.tok_s_salida_estimado
