"""Armado del plan de ejecución IA, estimación pre-corrida y seguimiento en vivo (RFC-017 / E32)."""

from __future__ import annotations

import json
import threading
import time
from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from typing import Any

from inversor.dominio.ia.estimador import (
    EstimacionTiempoIA,
    EtapaLineaTiempo,
    MuestraVelocidadIA,
    PasoPlanIA,
    PlanEjecucionIA,
    estimar_duracion_plan,
    estimar_tokens_paso,
    normalizar_perfil_hardware,
    recalcular_eta_vivo,
)
from inversor.nucleo.fechas import ahora_utc

ANALISTAS_IDS: tuple[str, ...] = (
    "analista_argentina",
    "analista_mundo",
    "analista_acciones",
    "analista_renta_fija",
)

SECCIONES_REDACTOR_IDS: tuple[str, ...] = (
    "resumen",
    "argentina",
    "mundo",
    "que_vigilar",
    "costos",
)

_TAREA_POR_ETAPA_ORDEN: dict[str, int] = {
    "planes": 1,
    "observatorio_lectores": 2,
    "observatorio_vision": 3,
    "analistas": 4,
    "propuesta": 5,
    "redaccion": 6,
}


def serializar_etapa(et: EtapaLineaTiempo) -> dict[str, Any]:
    return {
        "id": et.id,
        "etiqueta": et.etiqueta,
        "orden": int(et.orden),
        "estado": et.estado,
        "pasos_hechos": int(et.pasos_hechos),
        "pasos_totales": int(et.pasos_totales),
        "duracion_estimada_s": int(et.duracion_estimada_s),
        "duracion_real_ms": int(et.duracion_real_ms) if et.duracion_real_ms is not None else None,
    }


def serializar_estimacion(est: EstimacionTiempoIA) -> dict[str, Any]:
    return {
        "proveedor": est.proveedor,
        "modelo": est.modelo,
        "perfil_hardware": est.perfil_hardware,
        "es_local": est.es_local,
        "es_modelo_razonador": est.es_modelo_razonador,
        "paralelismo": est.paralelismo,
        "p50_segundos": est.p50_segundos,
        "p85_segundos": est.p85_segundos,
        "etiqueta_rango": est.etiqueta_rango,
        "origen": est.origen,
        "muestras_equipo": est.muestras_equipo,
        "tok_s_salida_estimado": est.tok_s_salida_estimado,
        "desglose": {
            "llamadas_totales": est.llamadas_totales,
            "llamadas_cacheadas": est.llamadas_cacheadas,
            "lectores_observatorio": est.lectores_observatorio,
            "analistas_y_secciones": est.analistas_y_secciones,
            "incluye_carga_modelo": est.incluye_carga_modelo,
        },
        "advertencia_cpu": est.advertencia_cpu,
        "nota_razonamiento": est.nota_razonamiento,
        "nota_transparencia": est.nota_transparencia,
        "etapas": [serializar_etapa(e) for e in est.etapas],
    }


def _parsear_iso_utc(txt: str | None) -> datetime | None:
    if not txt:
        return None
    try:
        dt = datetime.fromisoformat(str(txt).replace("Z", "+00:00"))
        return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _ejes_y_cache_dossier(
    repo: Any,
    repo_obs: Any,
    corrida_id: int | None,
    *,
    modelo: str,
    forzar: bool,
) -> tuple[list[tuple[str, int]], int]:
    """Retorna `(ejes_pendientes[(eid, bytes)], n_cacheados)` leyendo el dossier sin llamar a la IA."""
    base_obs = getattr(repo, "conexion", None)
    if base_obs is None or repo_obs is None:
        return [], 0

    cid = corrida_id
    if cid is None and hasattr(repo, "ultima_corrida"):
        ult = repo.ultima_corrida()
        raw_cid = ult.get("corrida") or ult.get("id") if ult else None
        cid = int(raw_cid) if raw_cid else None

    dossier = repo_obs.leer_dossier(base_obs, cid, perfil="normal") if cid is not None else None
    ejes_dict = ((dossier or {}).get("contenido") or {}).get("ejes") or {}
    if not ejes_dict:
        # Si todavía no hay dossier armado pero hay noticias en Observatorio, estimamos por dossier futuro
        try:
            est = repo_obs.estado_observatorio(base_obs)
            docs_tot = int(est.get("documentos_totales") or 0)
        except Exception:
            docs_tot = 0
        if docs_tot <= 0:
            return [], 0
        n_est = min(17, max(4, docs_tot // 3))
        return [(f"EJE-{i:02d}", 2800) for i in range(1, n_est + 1)], 0

    pendientes: list[tuple[str, int]] = []
    cacheados = 0
    try:
        from inversor.aplicacion import observatorio_ia

        ht = observatorio_ia.huella_textos_lector()
    except Exception:
        ht = ""

    for eid in sorted(ejes_dict):
        bloque = str(ejes_dict[eid].get("bloque_texto") or "").strip()
        if not bloque:
            continue
        ya_cacheado = False
        if not forzar and ht:
            try:
                from inversor.aplicacion import observatorio_ia

                hb = observatorio_ia.huella_bloque_eje(eid, bloque)
                prev = repo_obs.buscar_hechos_reutilizables(
                    base_obs,
                    huella_bloque=hb,
                    huella_textos=ht,
                    modelo=modelo,
                )
                ya_cacheado = bool(prev)
            except Exception:
                ya_cacheado = False
        if ya_cacheado:
            cacheados += 1
        else:
            pendientes.append((eid, len(bloque.encode("utf-8"))))
    return pendientes, cacheados


def construir_plan_ejecucion(
    repo: Any,
    *,
    repo_obs: Any = None,
    corrida_id: int | None = None,
    proveedor: str,
    modelo: str,
    perfil_hw: str | None = None,
    reutilizar_analistas: bool = False,
    forzar: bool = False,
    tiene_planes: bool = True,
    ahora_dt: datetime | None = None,
    ejes_explicito: Mapping[str, Mapping[str, Any]] | None = None,
    ejes_cacheados_explicito: set[str] | None = None,
    analistas_cacheados_explicito: set[str] | None = None,
) -> tuple[PlanEjecucionIA, list[MuestraVelocidadIA]]:
    """Construye `PlanEjecucionIA` y muestras históricas desde SQLite."""
    perfil_norm = normalizar_perfil_hardware(perfil_hw, proveedor=proveedor)
    pasos: list[PasoPlanIA] = []

    if tiene_planes:
        t_in, t_out = estimar_tokens_paso("planes", 1400)
        pasos.append(
            PasoPlanIA(
                id="planes",
                etapa="planes",
                etiqueta_etapa="Explicación de planes",
                tarea="planes",
                paralelo_grupo="t0",
                tokens_entrada_est=t_in,
                tokens_salida_base=t_out,
            )
        )

    lectores_cacheados = 0
    if ejes_explicito is not None:
        cacheados_set = set(ejes_cacheados_explicito or ())
        lectores_pendientes: list[tuple[str, int]] = []
        for eid in sorted(ejes_explicito):
            bloque = str((ejes_explicito[eid] or {}).get("bloque_texto") or "").strip()
            if not bloque:
                continue
            if eid in cacheados_set and not forzar:
                lectores_cacheados += 1
            else:
                lectores_pendientes.append((eid, len(bloque.encode("utf-8"))))
    else:
        lectores_pendientes, lectores_cacheados = _ejes_y_cache_dossier(
            repo,
            repo_obs,
            corrida_id,
            modelo=modelo,
            forzar=forzar,
        )

    for eid, b_len in lectores_pendientes:
        t_in, t_out = estimar_tokens_paso("lector_noticias", min(b_len, 12000))
        pasos.append(
            PasoPlanIA(
                id=f"lector:{eid}",
                etapa="observatorio_lectores",
                etiqueta_etapa="Lectura del Observatorio",
                tarea="lector_noticias",
                paralelo_grupo="t0",
                tokens_entrada_est=t_in,
                tokens_salida_base=t_out,
            )
        )

    if lectores_pendientes or lectores_cacheados > 0:
        t_in, t_out = estimar_tokens_paso("pensador", 3600)
        pasos.append(
            PasoPlanIA(
                id="vision",
                etapa="observatorio_vision",
                etiqueta_etapa="Visión económica",
                tarea="pensador",
                paralelo_grupo="t1",
                tokens_entrada_est=t_in,
                tokens_salida_base=t_out,
            )
        )

    analistas_cacheados = set(analistas_cacheados_explicito or ())
    if reutilizar_analistas and not analistas_cacheados and corrida_id is not None and repo is not None:
        if hasattr(repo, "ultimo_analisis_con_analistas"):
            hallado = repo.ultimo_analisis_con_analistas(corrida_id)
            if hallado is not None:
                analistas_cacheados = set(hallado[2].keys())

    for aid in ANALISTAS_IDS:
        if reutilizar_analistas and aid in analistas_cacheados:
            continue
        t_in, t_out = estimar_tokens_paso(aid, 2400)
        pasos.append(
            PasoPlanIA(
                id=aid,
                etapa="analistas",
                etiqueta_etapa="Analistas especializados",
                tarea=aid,
                paralelo_grupo="t1",
                tokens_entrada_est=t_in,
                tokens_salida_base=t_out,
            )
        )

    t_in_e, t_out_e = estimar_tokens_paso("estratega", 3200)
    pasos.append(
        PasoPlanIA(
            id="propuesta",
            etapa="propuesta",
            etiqueta_etapa="Propuesta y revisión de riesgo",
            tarea="estratega",
            paralelo_grupo="t2",
            tokens_entrada_est=t_in_e,
            tokens_salida_base=t_out_e,
        )
    )

    for sec in SECCIONES_REDACTOR_IDS:
        t_in_r, t_out_r = estimar_tokens_paso(f"redactor_{sec}", 2400)
        pasos.append(
            PasoPlanIA(
                id=f"redaccion:{sec}",
                etapa="redaccion",
                etiqueta_etapa="Redacción y verificación",
                tarea=f"redactor_{sec}",
                paralelo_grupo="t3",
                tokens_entrada_est=t_in_r,
                tokens_salida_base=t_out_r,
            )
        )

    muestras: list[MuestraVelocidadIA] = []
    incluye_carga_modelo = False
    if repo is not None and hasattr(repo, "listar_muestras_velocidad_ia"):
        filas_m = repo.listar_muestras_velocidad_ia(proveedor, modelo, limite=30)
        muestras = [
            MuestraVelocidadIA(
                duracion_ms=int(m["duracion_ms"]),
                tokens_entrada=int(m.get("tokens_entrada") or 0),
                tokens_salida=int(m["tokens_salida"]),
                es_cold_start=False,
            )
            for m in filas_m
        ]
    if proveedor == "local":
        ultimo_txt = (
            repo.ultimo_uso_modelo_ia(proveedor, modelo)
            if repo is not None and hasattr(repo, "ultimo_uso_modelo_ia")
            else None
        )
        ultimo_dt = _parsear_iso_utc(ultimo_txt)
        ref_dt = ahora_dt or ahora_utc()
        if ultimo_dt is None or (ref_dt - ultimo_dt).total_seconds() > 240.0:
            incluye_carga_modelo = True

    plan = PlanEjecucionIA(
        proveedor=proveedor,
        modelo=modelo,
        perfil_hardware=perfil_norm,
        paralelismo_nube=4,
        incluye_carga_modelo=incluye_carga_modelo,
        pasos=tuple(pasos),
        lectores_totales=len(lectores_pendientes) + lectores_cacheados,
        lectores_cacheados=lectores_cacheados,
        analistas_cacheados=len(analistas_cacheados) if reutilizar_analistas else 0,
    )
    return plan, muestras


def estimar_analisis_ia(
    repo: Any,
    *,
    repo_obs: Any = None,
    corrida_id: int | None = None,
    proveedor: str,
    modelo: str,
    perfil_hw: str | None = None,
    reutilizar_analistas: bool = False,
    forzar: bool = False,
) -> EstimacionTiempoIA:
    """Ejecuta construcción del plan + estimación pura para mostrar antes de lanzar la corrida."""
    plan, muestras = construir_plan_ejecucion(
        repo,
        repo_obs=repo_obs,
        corrida_id=corrida_id,
        proveedor=proveedor,
        modelo=modelo,
        perfil_hw=perfil_hw,
        reutilizar_analistas=reutilizar_analistas,
        forzar=forzar,
    )
    return estimar_duracion_plan(plan, muestras)


class RastreadorProgresoIA:
    """Mantiene progreso ponderado, ETA recalibrado y snapshot de línea de tiempo durante la corrida."""

    def __init__(self, plan: PlanEjecucionIA, estimacion: EstimacionTiempoIA) -> None:
        self.plan = plan
        self.estimacion = estimacion
        self._lock = threading.Lock()
        self._inicio_mono = time.monotonic()
        self._pasos_ok: set[str] = set()
        self._pasos_err: set[str] = set()
        self._etapas_omitidas: set[str] = set()
        self._duraciones_etapa_ms: dict[str, int] = {}
        self._inicio_etapa_mono: dict[str, float] = {}
        self._obs_vivo: list[MuestraVelocidadIA] = []
        self._progreso_previo = 0.0
        self._paso_en_curso: str | None = plan.pasos[0].id if plan.pasos else None
        self._primer_turno_local = plan.proveedor == "local" and plan.incluye_carga_modelo

    def iniciar_etapa(self, etapa_id: str) -> None:
        with self._lock:
            self._inicio_etapa_mono.setdefault(etapa_id, time.monotonic())

    def cerrar_etapa(self, etapa_id: str, *, omitida: bool = False, duracion_ms: int | None = None) -> None:
        with self._lock:
            if omitida:
                self._etapas_omitidas.add(etapa_id)
            elif duracion_ms is not None:
                self._duraciones_etapa_ms[etapa_id] = max(0, int(duracion_ms))
            elif etapa_id in self._inicio_etapa_mono:
                self._duraciones_etapa_ms[etapa_id] = max(
                    0, int((time.monotonic() - self._inicio_etapa_mono[etapa_id]) * 1000)
                )

    def registrar_paso(
        self,
        paso_id: str,
        *,
        ok: bool = True,
        duracion_ms: int = 0,
        tokens_entrada: int = 0,
        tokens_salida: int = 0,
        etapa_id: str | None = None,
        proximo_paso: str | None = None,
    ) -> dict[str, Any]:
        with self._lock:
            if ok:
                self._pasos_ok.add(paso_id)
            else:
                self._pasos_err.add(paso_id)

            if duracion_ms > 0 and tokens_salida > 0:
                es_cold = self._primer_turno_local
                self._primer_turno_local = False
                self._obs_vivo.append(
                    MuestraVelocidadIA(
                        duracion_ms=int(duracion_ms),
                        tokens_entrada=int(tokens_entrada),
                        tokens_salida=int(tokens_salida),
                        es_cold_start=es_cold,
                    )
                )

            if etapa_id:
                t0_et = self._inicio_etapa_mono.setdefault(etapa_id, self._inicio_mono)
                pasos_et = [p for p in self.plan.pasos if p.etapa == etapa_id]
                hechos_et = sum(1 for p in pasos_et if p.id in self._pasos_ok or p.id in self._pasos_err)
                if pasos_et and hechos_et >= len(pasos_et) and etapa_id not in self._duraciones_etapa_ms:
                    self._duraciones_etapa_ms[etapa_id] = max(0, int((time.monotonic() - t0_et) * 1000))

            self._paso_en_curso = proximo_paso
            return self._snapshot_bloqueado()

    def snapshot_actual(self, *, paso_en_curso: str | None = None) -> dict[str, Any]:
        with self._lock:
            if paso_en_curso is not None:
                self._paso_en_curso = paso_en_curso
            return self._snapshot_bloqueado()

    def finalizar_snapshot(self) -> dict[str, Any]:
        with self._lock:
            for p in self.plan.pasos:
                if p.id not in self._pasos_ok and p.id not in self._pasos_err and p.etapa not in self._etapas_omitidas:
                    self._etapas_omitidas.add(p.etapa)
            self._paso_en_curso = None
            return self._snapshot_bloqueado()

    def _snapshot_bloqueado(self) -> dict[str, Any]:
        transcurrido_s = max(0.0, time.monotonic() - self._inicio_mono)
        vivo = recalcular_eta_vivo(
            self.plan,
            self.estimacion,
            pasos_completados=set(self._pasos_ok),
            pasos_fallidos=set(self._pasos_err),
            paso_en_curso=self._paso_en_curso,
            observaciones_vivo=tuple(self._obs_vivo),
            duraciones_etapa_ms=dict(self._duraciones_etapa_ms),
            etapas_omitidas=set(self._etapas_omitidas),
            transcurrido_total_s=transcurrido_s,
            progreso_previo=self._progreso_previo,
        )
        self._progreso_previo = vivo.progreso_ponderado
        return {
            "proveedor": self.estimacion.proveedor,
            "modelo": self.estimacion.modelo,
            "perfil_hardware": self.estimacion.perfil_hardware,
            "origen": self.estimacion.origen,
            "p50_segundos": self.estimacion.p50_segundos,
            "p85_segundos": self.estimacion.p85_segundos,
            "etiqueta_rango": self.estimacion.etiqueta_rango,
            "paso_indice": vivo.paso_indice,
            "pasos_totales_estimados": vivo.pasos_totales,
            "progreso_ponderado": vivo.progreso_ponderado,
            "eta_p50_segundos": vivo.eta_p50_segundos,
            "eta_p85_segundos": vivo.eta_p85_segundos,
            "etiqueta_eta": vivo.etiqueta_eta,
            "transcurrido_total_ms": int(transcurrido_s * 1000),
            "etapas": [serializar_etapa(e) for e in vivo.etapas],
        }


def reconstruir_linea_tiempo_trabajo(eventos: Sequence[Mapping[str, Any]]) -> dict[str, Any] | None:
    """Reconstruye `linea_tiempo` persistida para el detalle del trabajo sin migraciones nuevas."""
    for ev in reversed(eventos):
        if ev.get("tipo") == "detalle" and ev.get("paso") == "linea_tiempo":
            metricas = (ev.get("datos") or {}).get("metricas") or {}
            crudo = metricas.get("snapshot_json")
            if isinstance(crudo, str) and crudo.strip():
                try:
                    parsed = json.loads(crudo)
                    if isinstance(parsed, dict) and isinstance(parsed.get("etapas"), list):
                        return parsed
                except ValueError:
                    pass
    return None
