"""Modelos y tablas de referencia pura para estimación de duración de análisis IA (E32).

Prohibido realizar E/S, leer SQLite o consultar entorno/red desde este módulo.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

PerfilHardwareEst = Literal["gpu_alta", "gpu_media", "cpu_estandar", "nube"]
EstadoEtapa = Literal["hecha", "en_curso", "pendiente", "fallida", "omitida"]


@dataclass(frozen=True, slots=True)
class PasoPlanIA:
    id: str
    etapa: str
    etiqueta_etapa: str
    tarea: str
    paralelo_grupo: str
    tokens_entrada_est: int
    tokens_salida_base: int
    es_razonador_sensible: bool = True


@dataclass(frozen=True, slots=True)
class PlanEjecucionIA:
    proveedor: str
    modelo: str
    perfil_hardware: PerfilHardwareEst
    paralelismo_nube: int = 4
    incluye_carga_modelo: bool = False
    pasos: tuple[PasoPlanIA, ...] = ()
    lectores_totales: int = 0
    lectores_cacheados: int = 0
    analistas_cacheados: int = 0


@dataclass(frozen=True, slots=True)
class MuestraVelocidadIA:
    duracion_ms: int
    tokens_entrada: int
    tokens_salida: int
    es_cold_start: bool = False


@dataclass(frozen=True, slots=True)
class EtapaLineaTiempo:
    id: str
    etiqueta: str
    orden: int
    estado: EstadoEtapa
    pasos_hechos: int
    pasos_totales: int
    duracion_estimada_s: int
    duracion_real_ms: int | None = None


@dataclass(frozen=True, slots=True)
class EstimacionTiempoIA:
    proveedor: str
    modelo: str
    perfil_hardware: PerfilHardwareEst
    es_local: bool
    es_modelo_razonador: bool
    paralelismo: int
    p50_segundos: int
    p85_segundos: int
    etiqueta_rango: str
    origen: Literal["calibrado", "prior_hardware"]
    muestras_equipo: int
    tok_s_salida_estimado: float
    llamadas_totales: int
    llamadas_cacheadas: int
    lectores_observatorio: int
    analistas_y_secciones: int
    incluye_carga_modelo: bool
    advertencia_cpu: str | None
    nota_razonamiento: str | None
    nota_transparencia: str
    etapas: tuple[EtapaLineaTiempo, ...]
    pesos_paso: dict[str, float]


@dataclass(frozen=True, slots=True)
class ProgresoVivoIA:
    paso_indice: int
    pasos_totales: int
    progreso_ponderado: float
    eta_p50_segundos: int
    eta_p85_segundos: int
    etiqueta_eta: str
    etapas: tuple[EtapaLineaTiempo, ...]


# (v_out_prior, v_in_prior, o0_ms, k85_inicial)
PRIORS_PERFIL: dict[str, tuple[float, float, int, float]] = {
    "gpu_alta": (52.0, 600.0, 400, 1.35),
    "gpu_media": (45.0, 450.0, 450, 1.40),
    "cpu_estandar": (11.0, 80.0, 600, 1.55),
    "nube": (80.0, 2500.0, 900, 1.45),
}

BASE_PROMPT_TAREA: dict[str, int] = {
    "planes": 1400,
    "lector_noticias": 1200,
    "pensador": 2400,
    "analista_argentina": 2000,
    "analista_mundo": 2000,
    "analista_acciones": 1900,
    "analista_renta_fija": 1900,
    "estratega": 2200,
    "riesgo": 1800,
    "redactor_resumen": 1800,
    "redactor_argentina": 1800,
    "redactor_mundo": 1800,
    "redactor_que_vigilar": 1500,
    "redactor_costos": 1500,
    "verificador": 1200,
}

MU_OUT_TAREA: dict[str, int] = {
    "planes": 850,
    "lector_noticias": 800,
    "pensador": 1350,
    "analista_argentina": 1050,
    "analista_mundo": 1000,
    "analista_acciones": 950,
    "analista_renta_fija": 950,
    "estratega": 1050,
    "riesgo": 650,
    "redactor_resumen": 850,
    "redactor_argentina": 850,
    "redactor_mundo": 850,
    "redactor_que_vigilar": 700,
    "redactor_costos": 700,
    "verificador": 300,
}

MULTIPLICADOR_PLAZO_LOCAL: dict[str, tuple[float, float]] = {
    "gpu_alta": (1.6, 240.0),
    "gpu_media": (2.0, 240.0),
    "cpu_estandar": (3.0, 270.0),
}

ORDEN_ETAPAS: dict[str, tuple[int, str]] = {
    "planes": (1, "Explicación de planes"),
    "observatorio_lectores": (2, "Lectura del Observatorio"),
    "observatorio_vision": (3, "Visión económica"),
    "analistas": (4, "Analistas especializados"),
    "propuesta": (5, "Propuesta y revisión de riesgo"),
    "redaccion": (6, "Redacción y verificación"),
}


def normalizar_perfil_hardware(perfil: str | None, *, proveedor: str = "local") -> PerfilHardwareEst:
    """Normaliza etiquetas de hardware del gestor local o proveedor nube."""
    if proveedor != "local":
        return "nube"
    p = str(perfil or "").strip().lower()
    if p in ("gpu_alta", "gpu_media", "cpu_estandar"):
        return p  # type: ignore[return-value]
    if p == "cpu_16gb":
        return "cpu_estandar"
    return "gpu_alta"


def es_modelo_razonador(modelo: str | None) -> bool:
    """Indica si el modelo emite bloque `<think>` de razonamiento previo al JSON."""
    m = str(modelo or "").lower()
    return ("qwen3" in m) or ("deepseek-r1" in m) or ("deepseek_r1" in m)


def estimar_tokens_paso(tarea: str, bytes_contexto: int = 0) -> tuple[int, int]:
    """Estima tokens (entrada, salida_base) para una tarea a partir de bytes de contexto."""
    t_in = BASE_PROMPT_TAREA.get(tarea, 1600) + int(max(0, bytes_contexto) * 0.25)
    t_out = MU_OUT_TAREA.get(tarea, 850)
    return t_in, t_out


def plazo_adaptativo_local(plazo_base_s: float, perfil_hw: str | None) -> float:
    """Amplía el timeout por llamada SOLO para Ollama local según hardware detectado."""
    perfil = normalizar_perfil_hardware(perfil_hw, proveedor="local")
    mult, tope = MULTIPLICADOR_PLAZO_LOCAL.get(perfil, (1.6, 240.0))
    return min(tope, max(1.0, float(plazo_base_s)) * mult)
