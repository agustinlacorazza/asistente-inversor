"""Cálculo puro de duración estimada P50/P85, calibración EWMA y progreso ponderado de IA (RFC-017 / E32).

Prohibido realizar E/S, leer SQLite o consultar entorno/red desde este módulo.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Literal

from .modelos import (
    MULTIPLICADOR_PLAZO_LOCAL,
    ORDEN_ETAPAS,
    PRIORS_PERFIL,
    EstadoEtapa,
    EstimacionTiempoIA,
    EtapaLineaTiempo,
    MuestraVelocidadIA,
    PasoPlanIA,
    PerfilHardwareEst,
    PlanEjecucionIA,
    ProgresoVivoIA,
    es_modelo_razonador,
    estimar_tokens_paso,
    normalizar_perfil_hardware,
    plazo_adaptativo_local,
)

__all__ = [
    "EstadoEtapa",
    "EstimacionTiempoIA",
    "EtapaLineaTiempo",
    "MuestraVelocidadIA",
    "PasoPlanIA",
    "PerfilHardwareEst",
    "PlanEjecucionIA",
    "ProgresoVivoIA",
    "es_modelo_razonador",
    "estimar_duracion_plan",
    "estimar_tokens_paso",
    "formatear_rango_humano",
    "normalizar_perfil_hardware",
    "plazo_adaptativo_local",
    "recalcular_eta_vivo",
]

_PRIORS_PERFIL = PRIORS_PERFIL
_MULTIPLICADOR_PLAZO_LOCAL = MULTIPLICADOR_PLAZO_LOCAL
_ORDEN_ETAPAS = ORDEN_ETAPAS


def _factor_think(modelo: str, tarea: str, sensible: bool) -> float:
    if not sensible or not es_modelo_razonador(modelo):
        return 1.0
    if tarea == "verificador":
        return 1.15
    return 1.65


def _velocidad_combinada(
    perfil: PerfilHardwareEst,
    muestras: Sequence[MuestraVelocidadIA],
) -> tuple[float, float, int, float, int]:
    """Retorna `(v_out_star, v_in_star, o0_ms, k85, n_validas)` combinando prior y EWMA."""
    v_out_prior, v_in_prior, o0_ms, k85_base = _PRIORS_PERFIL[perfil]
    validas: list[float] = []
    min_v = max(1.0, 0.1 * v_out_prior)
    max_v = 6.0 * v_out_prior
    for m in muestras[-30:]:
        if m.es_cold_start or m.duracion_ms <= 0 or m.tokens_salida <= 0:
            continue
        vel = float(m.tokens_salida) / (float(m.duracion_ms) / 1000.0)
        validas.append(min(max_v, max(min_v, vel)))

    n = len(validas)
    if n == 0:
        return v_out_prior, v_in_prior, o0_ms, k85_base, 0

    ewma = validas[0]
    alpha = 0.30
    for vel in validas[1:]:
        ewma = alpha * vel + (1.0 - alpha) * ewma

    n0 = 5.0
    w = float(n) / (float(n) + n0)
    v_out_star = max(1.0, w * ewma + (1.0 - w) * v_out_prior)
    progreso_cal = min(1.0, float(n) / 20.0)
    k85 = k85_base - progreso_cal * (k85_base - 1.20)
    return v_out_star, v_in_prior, o0_ms, k85, n


def formatear_rango_humano(
    p50_s: int,
    p85_s: int,
    *,
    restante: bool = False,
    demora_extra: bool = False,
) -> str:
    """Formatea banda temporal en rango legible (nunca segundos exactos cuando falta >2 min ni 0 s)."""
    lo = max(15, int(p50_s))
    hi = max(lo, int(p85_s))
    pref = "Tardando más de lo previsto — " if demora_extra else ""
    suf = " restantes" if restante else ""

    if lo > 120:
        m_lo = max(2, round(lo / 60.0))
        m_hi = max(m_lo, round(hi / 60.0))
        if m_lo == m_hi:
            base = f"~{m_lo} min{suf}" if restante else f"~{m_lo} minutos"
        else:
            base = f"~{m_lo}–{m_hi} min{suf}" if restante else f"{m_lo} a {m_hi} minutos"
        return f"{pref}{base}"

    if lo >= 30:
        if hi >= 95:
            base = f"~1–2 min{suf}" if restante else "1 a 2 minutos"
            return f"{pref}{base}"
        s_step = max(30, min(90, int(round(lo / 15.0) * 15)))
        base = f"~{s_step} s{suf}" if restante else f"~{s_step} segundos"
        return f"{pref}{base}"

    if demora_extra:
        return "Tardando más de lo previsto — cerrando en ~1 min"
    return "Casi listo (~15 s)" if restante else "Menos de 1 minuto"


def _etapa_meta(etapa_id: str, fallback_orden: int) -> tuple[int, str]:
    if etapa_id in _ORDEN_ETAPAS:
        return _ORDEN_ETAPAS[etapa_id]
    return (fallback_orden, etapa_id.replace("_", " ").capitalize())


def _tiempos_por_paso(
    plan: PlanEjecucionIA,
    v_out: float,
    v_in: float,
    o0_ms: int,
) -> dict[str, float]:
    tiempos: dict[str, float] = {}
    for p in plan.pasos:
        f_th = _factor_think(plan.modelo, p.tarea, p.es_razonador_sensible)
        t_out = float(p.tokens_salida_base) * f_th
        t_in = float(max(0, p.tokens_entrada_est))
        tiempos[p.id] = (float(o0_ms) / 1000.0) + (t_in / v_in) + (t_out / v_out)
    return tiempos


def _duracion_efectiva_plan(
    plan: PlanEjecucionIA,
    tiempos_paso: Mapping[str, float],
    *,
    incluir_cold_start: bool,
) -> float:
    es_local = plan.proveedor == "local"
    cold_s = 6.0 if (es_local and incluir_cold_start) else 0.0
    grupos: dict[str, list[float]] = {}
    for p in plan.pasos:
        if p.id not in tiempos_paso:
            continue
        grupos.setdefault(p.paralelo_grupo, []).append(tiempos_paso[p.id])

    total_s = cold_s
    for _grupo, durs in grupos.items():
        if es_local:
            total_s += sum(durs)
        else:
            w = max(1, min(int(plan.paralelismo_nube), len(durs)))
            # En paralelo la cola dura al menos la llamada más larga del lote
            total_s += max(max(durs), sum(durs) / float(w))
    return total_s


def estimar_duracion_plan(
    plan: PlanEjecucionIA,
    muestras: Sequence[MuestraVelocidadIA] = (),
) -> EstimacionTiempoIA:
    """Estima banda P50–P85, pesos por paso y etapas iniciales desde el plan y telemetría."""
    es_local = plan.proveedor == "local"
    perfil = normalizar_perfil_hardware(plan.perfil_hardware, proveedor=plan.proveedor)
    v_out, v_in, o0_ms, k85, n_validas = _velocidad_combinada(perfil, muestras)

    tiempos = _tiempos_por_paso(plan, v_out, v_in, o0_ms)
    bruto_p50 = _duracion_efectiva_plan(plan, tiempos, incluir_cold_start=plan.incluye_carga_modelo)
    p50_s = max(5, int(round(bruto_p50))) if plan.pasos else 0
    p85_s = max(p50_s + (5 if p50_s > 0 else 0), int(round(bruto_p50 * k85))) if plan.pasos else 0

    suma_cruda = sum(tiempos.values()) or 1.0
    pesos_paso = {pid: round(dur / suma_cruda, 6) for pid, dur in tiempos.items()}

    # Agrupar etapas ordenadas
    por_etapa: dict[str, list[PasoPlanIA]] = {}
    for p in plan.pasos:
        por_etapa.setdefault(p.etapa, []).append(p)

    etapas_ordenadas = sorted(
        por_etapa.items(),
        key=lambda kv: _etapa_meta(kv[0], 99)[0],
    )
    etapas_res: list[EtapaLineaTiempo] = []
    for idx, (eid, lista_p) in enumerate(etapas_ordenadas, start=1):
        _, etiqueta = _etapa_meta(eid, idx)
        # Estimación de pared por etapa respetando paralelismo nube
        d_etapa = _duracion_efectiva_plan(
            PlanEjecucionIA(
                proveedor=plan.proveedor,
                modelo=plan.modelo,
                perfil_hardware=perfil,
                paralelismo_nube=plan.paralelismo_nube,
                incluye_carga_modelo=False,
                pasos=tuple(lista_p),
            ),
            tiempos,
            incluir_cold_start=False,
        )
        etapas_res.append(
            EtapaLineaTiempo(
                id=eid,
                etiqueta=etiqueta,
                orden=idx,
                estado="pendiente",
                pasos_hechos=0,
                pasos_totales=len(lista_p),
                duracion_estimada_s=max(1, int(round(d_etapa))),
                duracion_real_ms=None,
            )
        )

    razonador = es_modelo_razonador(plan.modelo)
    advertencia_cpu: str | None = None
    if es_local and perfil == "cpu_estandar" and len(plan.pasos) > 0:
        advertencia_cpu = (
            "Sin placa NVIDIA dedicada: el análisis completo corre en CPU y puede demorar varios minutos por lectura."
        )

    nota_razonamiento: str | None = None
    if razonador and es_local:
        nota_razonamiento = (
            f"El modelo {plan.modelo} genera un bloque interno de razonamiento antes de responder "
            "y demora más que modelos directos (como gemma3)."
        )

    origen: Literal["calibrado", "prior_hardware"] = "calibrado" if n_validas >= 3 else "prior_hardware"
    paralelismo = 1 if es_local else max(1, min(int(plan.paralelismo_nube), max(1, len(plan.pasos))))
    if origen == "calibrado":
        nota_transp = (
            f"Calibrado con {n_validas} ejecuciones previas de {plan.modelo} en este equipo "
            f"(~{round(v_out)} tok/s, {'ejecución secuencial local' if es_local else f'paralelo x{paralelismo}'})."
        )
    else:
        desc_hw = (
            {"gpu_alta": "GPU NVIDIA alta", "gpu_media": "GPU NVIDIA media", "cpu_estandar": "CPU sin GPU"}[perfil]
            if es_local
            else f"nube ({plan.proveedor})"
        )
        nota_transp = (
            f"Estimación inicial por perfil ({desc_hw}, ~{round(v_out)} tok/s de referencia"
            f"{', secuencial en Ollama' if es_local else ''})."
        )

    llamadas_cacheadas = int(plan.lectores_cacheados) + int(plan.analistas_cacheados)
    analistas_y_sec = sum(1 for p in plan.pasos if p.tarea != "lector_noticias")
    etiqueta_rango = formatear_rango_humano(p50_s, p85_s, restante=False) if plan.pasos else "Al instante (en caché)"

    return EstimacionTiempoIA(
        proveedor=plan.proveedor,
        modelo=plan.modelo,
        perfil_hardware=perfil,
        es_local=es_local,
        es_modelo_razonador=razonador,
        paralelismo=paralelismo,
        p50_segundos=p50_s,
        p85_segundos=p85_s,
        etiqueta_rango=etiqueta_rango,
        origen=origen,
        muestras_equipo=n_validas,
        tok_s_salida_estimado=round(v_out, 1),
        llamadas_totales=len(plan.pasos),
        llamadas_cacheadas=llamadas_cacheadas,
        lectores_observatorio=sum(1 for p in plan.pasos if p.tarea == "lector_noticias"),
        analistas_y_secciones=analistas_y_sec,
        incluye_carga_modelo=bool(plan.incluye_carga_modelo and es_local),
        advertencia_cpu=advertencia_cpu,
        nota_razonamiento=nota_razonamiento,
        nota_transparencia=nota_transp,
        etapas=tuple(etapas_res),
        pesos_paso=pesos_paso,
    )


def recalcular_eta_vivo(
    plan: PlanEjecucionIA,
    estimacion: EstimacionTiempoIA,
    *,
    pasos_completados: set[str],
    pasos_fallidos: set[str],
    paso_en_curso: str | None,
    observaciones_vivo: Sequence[MuestraVelocidadIA] = (),
    duraciones_etapa_ms: Mapping[str, int] | None = None,
    etapas_omitidas: set[str] | None = None,
    transcurrido_total_s: float = 0.0,
    progreso_previo: float = 0.0,
) -> ProgresoVivoIA:
    """Recalcula progreso ponderado, ETA restante y estado por etapa sin retroceder ni congelar en 0."""
    perfil = normalizar_perfil_hardware(plan.perfil_hardware, proveedor=plan.proveedor)
    v_out, v_in, o0_ms, k85_base, n_validas = _velocidad_combinada(perfil, observaciones_vivo)
    if n_validas == 0:
        v_out = max(1.0, float(estimacion.tok_s_salida_estimado))

    tiempos = _tiempos_por_paso(plan, v_out, v_in, o0_ms)
    resueltos = pasos_completados | pasos_fallidos
    omitidas = set(etapas_omitidas or ())
    dur_map = dict(duraciones_etapa_ms or {})

    pendientes = [p for p in plan.pasos if p.id not in resueltos and p.etapa not in omitidas]
    plan_rem = PlanEjecucionIA(
        proveedor=plan.proveedor,
        modelo=plan.modelo,
        perfil_hardware=perfil,
        paralelismo_nube=plan.paralelismo_nube,
        incluye_carga_modelo=False,
        pasos=tuple(pendientes),
    )

    if pendientes:
        rem_crudo = _duracion_efectiva_plan(plan_rem, tiempos, incluir_cold_start=False)
        eta_p50 = max(15, int(round(rem_crudo)))
        k_vivo = min(k85_base, 1.30 if n_validas >= 2 else k85_base)
        eta_p85 = max(eta_p50 + 5, int(round(rem_crudo * k_vivo)))
        demora_extra = estimacion.p85_segundos > 0 and transcurrido_total_s > float(estimacion.p85_segundos)
        etiqueta_eta = formatear_rango_humano(eta_p50, eta_p85, restante=True, demora_extra=demora_extra)
    else:
        eta_p50 = 0
        eta_p85 = 0
        etiqueta_eta = "Finalizado"

    peso_hecho = sum(estimacion.pesos_paso.get(pid, 0.0) for pid in resueltos)
    if pendientes:
        progreso = max(float(progreso_previo), min(0.98, round(peso_hecho, 4)))
        if paso_en_curso and progreso < 0.02:
            progreso = max(float(progreso_previo), 0.02)
    else:
        progreso = 1.0

    # Actualizar estado ordenado de cada etapa
    etapa_en_curso = None
    if paso_en_curso:
        for p in plan.pasos:
            if p.id == paso_en_curso:
                etapa_en_curso = p.etapa
                break

    etapas_out: list[EtapaLineaTiempo] = []
    por_etapa: dict[str, list[PasoPlanIA]] = {}
    for p in plan.pasos:
        por_etapa.setdefault(p.etapa, []).append(p)

    for et_base in estimacion.etapas:
        pasos_et = por_etapa.get(et_base.id, [])
        tot = len(pasos_et)
        ok_cnt = sum(1 for p in pasos_et if p.id in pasos_completados)
        err_cnt = sum(1 for p in pasos_et if p.id in pasos_fallidos)
        res_cnt = ok_cnt + err_cnt

        estado_et: EstadoEtapa
        if et_base.id in omitidas:
            estado_et = "omitida"
        elif res_cnt >= tot and tot > 0:
            estado_et = "fallida" if (err_cnt == tot) else "hecha"
        elif et_base.id == etapa_en_curso or res_cnt > 0:
            estado_et = "en_curso"
        else:
            estado_et = "pendiente"

        etapas_out.append(
            EtapaLineaTiempo(
                id=et_base.id,
                etiqueta=et_base.etiqueta,
                orden=et_base.orden,
                estado=estado_et,
                pasos_hechos=res_cnt,
                pasos_totales=tot,
                duracion_estimada_s=et_base.duracion_estimada_s,
                duracion_real_ms=dur_map.get(et_base.id),
            )
        )

    return ProgresoVivoIA(
        paso_indice=len(resueltos),
        pasos_totales=len(plan.pasos),
        progreso_ponderado=progreso,
        eta_p50_segundos=eta_p50,
        eta_p85_segundos=eta_p85,
        etiqueta_eta=etiqueta_eta,
        etapas=tuple(etapas_out),
    )
