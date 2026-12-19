"""Gestor de trabajos en dos carriles (`calculo` e `ia`), eventos SSE, latidos y vigilante."""

from __future__ import annotations

import json
import logging
import queue
import threading
import traceback
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Any, Callable

from inversor.aplicacion.estimacion_ia import reconstruir_linea_tiempo_trabajo
from inversor.nucleo.errores import Conflicto, RegistroNoEncontrado
from inversor.nucleo.fechas import ahora_utc
from inversor.nucleo.registro import redactar_texto

log = logging.getLogger("inversor")

# `propuesta_lista` no entra en el CHECK de `eventos_trabajo`: la propuesta ya queda en `propuestas_ia`.
EVENTOS_TRANSITORIOS = frozenset({"latido", "ia_avance", "propuesta_lista"})
TIPOS_CALCULO = frozenset({"informe_mensual", "planes", "actualizar_datos", "ingesta_noticias"})
PASOS_TOTAL_POR_TIPO = {
    "informe_mensual": 9,
    "planes": 1,
    "actualizar_datos": 1,
    "ingesta_noticias": 1,
    "analisis_ia": 8,
    "consulta_ia": 3,
    "lectura_observatorio": 4,
    "estudio_economico": 11,
}


class CarrilOcupado(Conflicto):
    """El carril solicitado ya tiene un trabajo corriendo o en cola."""

    def __init__(self, mensaje: str, *, trabajo_id: str) -> None:
        super().__init__(mensaje)
        self.trabajo_id = trabajo_id


class TrabajoEstadoInvalido(Conflicto):
    """La transición solicitada sobre el trabajo no está permitida."""


class _RelojSistema:
    def ahora(self) -> datetime:
        return ahora_utc()


def _limpiar_diccionario(datos: Any) -> Any:
    if isinstance(datos, str):
        return redactar_texto(datos)
    if isinstance(datos, dict):
        return {k: _limpiar_diccionario(v) for k, v in datos.items()}
    if isinstance(datos, list):
        return [_limpiar_diccionario(v) for v in datos]
    return datos


def _iso_utc(momento: datetime) -> str:
    return momento.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class ContextoTrabajo:
    """Interfaz que reciben los ejecutores para reportar avance y consultar cancelación."""

    def __init__(self, gestor: GestorTrabajos, trabajo_id: str, cancelar_ev: threading.Event) -> None:
        self._gestor = gestor
        self.trabajo_id = trabajo_id
        self._cancelar_ev = cancelar_ev
        self.ultimo_paso: str | None = None

    def cancelado(self) -> bool:
        return self._cancelar_ev.is_set()

    def paso(
        self,
        paso: str,
        estado: str,
        *,
        duracion_ms: int | None = None,
        espera: str | None = None,
        esperado_ms: int | None = None,
        maximo_ms: int | None = None,
    ) -> None:
        self.ultimo_paso = paso
        self._gestor._actualizar_estado_paso(
            self.trabajo_id,
            paso=paso,
            estado_paso=estado,
            espera=espera or paso,
            esperado_ms=esperado_ms,
            maximo_ms=maximo_ms,
        )
        self._gestor.emitir_evento(
            self.trabajo_id,
            "paso",
            paso,
            {"estado": estado, "duracion_ms": duracion_ms},
        )

    def detalle(
        self,
        paso: str,
        texto: str,
        *,
        avance: float | None = None,
        metricas: dict[str, int | float | str] | None = None,
    ) -> None:
        m_dict = dict(metricas or {})
        self._gestor._tocar_actividad(self.trabajo_id, paso=paso, ultima_linea=texto)
        if paso == "linea_tiempo" and isinstance(m_dict.get("snapshot_json"), str):
            try:
                snap = json.loads(str(m_dict["snapshot_json"]))
                if isinstance(snap, dict):
                    self._gestor._actualizar_progreso_ia(self.trabajo_id, snap)
            except ValueError:
                pass
        self._gestor.emitir_evento(
            self.trabajo_id,
            "detalle",
            paso,
            {"texto": texto[:200], "avance": avance, "metricas": m_dict},
        )

    def aviso(
        self,
        paso: str,
        texto: str,
        *,
        nivel: str = "aviso",
        codigo: str | None = None,
    ) -> None:
        self._gestor._tocar_actividad(self.trabajo_id, paso=paso, ultima_linea=texto)
        self._gestor.emitir_evento(
            self.trabajo_id,
            "aviso",
            paso,
            {"texto": texto[:300], "nivel": nivel, "codigo": codigo},
        )

    def seccion_lista(self, seccion: str, version: int, estado: str = "lista") -> None:
        self._gestor._tocar_actividad(self.trabajo_id, paso=f"seccion:{seccion}")
        self._gestor.emitir_evento(
            self.trabajo_id,
            "seccion_lista",
            f"seccion:{seccion}",
            {"seccion": seccion, "version": version, "estado": estado},
        )

    def propuesta_lista(self, propuesta_id: int, estado: str) -> None:
        self._gestor._tocar_actividad(self.trabajo_id, paso=f"propuesta:{propuesta_id}")
        self._gestor.emitir_evento(
            self.trabajo_id,
            "propuesta_lista",
            f"propuesta:{propuesta_id}",
            {"propuesta_id": int(propuesta_id), "estado": str(estado)},
        )

    def ia_avance(
        self,
        tarea: str,
        *,
        seccion: str | None,
        proveedor: str,
        modelo: str,
        tokens_salida: int,
        palabras: int,
        transcurrido_ms: int,
        extra: dict[str, Any] | None = None,
    ) -> None:
        subpaso = (extra or {}).get("detalle_subpaso")
        self._gestor._tocar_actividad(
            self.trabajo_id,
            paso=tarea,
            ultima_linea=str(subpaso) if subpaso else None,
        )
        datos_ev: dict[str, Any] = {
            "tarea": tarea,
            "seccion": seccion,
            "proveedor": proveedor,
            "modelo": modelo,
            "tokens_salida": tokens_salida,
            "palabras": palabras,
            "transcurrido_ms": transcurrido_ms,
        }
        if extra:
            for k in (
                "paso_indice",
                "pasos_totales_estimados",
                "progreso_ponderado",
                "eta_p50_segundos",
                "eta_p85_segundos",
                "etiqueta_eta",
                "detalle_subpaso",
                "etapas",
            ):
                if k in extra and extra[k] is not None:
                    datos_ev[k] = extra[k]
            self._gestor._actualizar_progreso_ia(self.trabajo_id, extra)
        self._gestor.emitir_evento(
            self.trabajo_id,
            "ia_avance",
            tarea,
            datos_ev,
        )

    def log(self, texto: str) -> None:
        self.detalle(self.ultimo_paso or "general", texto)


class GestorTrabajos:
    """Coordina los carriles `calculo` e `ia` con eventos persistentes y transitorios."""

    def __init__(
        self,
        abrir_repo: Callable[[], Any],
        *,
        ejecutor_calculo: Callable[[Any, ContextoTrabajo], dict[str, Any]] | None = None,
        ejecutor_planes: Callable[[Any, ContextoTrabajo], dict[str, Any]] | None = None,
        ejecutor_actualizar: Callable[[Any, ContextoTrabajo], dict[str, Any]] | None = None,
        ejecutor_noticias: Callable[[Any, ContextoTrabajo], dict[str, Any]] | None = None,
        ejecutor_ia: Callable[[Any, ContextoTrabajo], dict[str, Any]] | None = None,
        ejecutor_consulta_ia: Callable[[Any, ContextoTrabajo], dict[str, Any]] | None = None,
        ejecutor_lectura: Callable[[Any, ContextoTrabajo], dict[str, Any]] | None = None,
        ejecutor_estudio: Callable[[Any, ContextoTrabajo], dict[str, Any]] | None = None,
        reloj: Any = None,
        intervalo_latido_s: float = 0.5,
        intervalo_vigilante_s: float = 1.0,
        latido_silencio_s: float = 2.0,
        esperado_defecto_ms: int = 120_000,
        maximo_defecto_ms: int = 600_000,
    ) -> None:
        self._abrir_repo = abrir_repo
        self._ejecutor_calculo = ejecutor_calculo
        self._ejecutor_planes = ejecutor_planes
        self._ejecutor_actualizar = ejecutor_actualizar
        self._ejecutor_noticias = ejecutor_noticias
        self._ejecutor_ia = ejecutor_ia
        self._ejecutor_consulta_ia = ejecutor_consulta_ia
        self._ejecutor_lectura = ejecutor_lectura
        self._ejecutor_estudio = ejecutor_estudio
        self._reloj = reloj or _RelojSistema()
        self._intervalo_latido_s = intervalo_latido_s
        self._intervalo_vigilante_s = intervalo_vigilante_s
        self._latido_silencio_s = latido_silencio_s
        self._esperado_defecto_ms = esperado_defecto_ms
        self._maximo_defecto_ms = maximo_defecto_ms

        self._cerrojo = threading.Lock()
        self._activos_por_carril: dict[str, str | None] = {"calculo": None, "ia": None}
        self._cancelaciones: dict[str, threading.Event] = {}
        self._eventos_fin: dict[str, threading.Event] = {}
        self._suscriptores: dict[str, list[queue.Queue[dict[str, Any]]]] = {}
        self._estado_vivo: dict[str, dict[str, Any]] = {}
        self._ordenes: dict[str, int] = {}

        self._pool_calculo = ThreadPoolExecutor(max_workers=1, thread_name_prefix="inv-calc")
        self._pool_ia = ThreadPoolExecutor(max_workers=1, thread_name_prefix="inv-ia")

        self._inicializar_base()

        self._apagar_ev = threading.Event()
        self._hilo_vigia = threading.Thread(target=self._ciclo_vigilancia, daemon=True, name="inv-vigilante")
        self._hilo_vigia.start()

    def _inicializar_base(self) -> None:
        repo = self._abrir_repo()
        try:
            repo.interrumpir_trabajos_corriendo()
            repo.podar_eventos_trabajo(conservar_por_tipo=50)
        finally:
            repo.cerrar()

    def carril_ocupado(self, carril: str) -> str | None:
        with self._cerrojo:
            activo = self._activos_por_carril.get(carril)
            if activo:
                return activo
        repo = self._abrir_repo()
        try:
            db_activo = repo.trabajo_activo_en_carril(carril)
            return db_activo["id"] if db_activo else None
        finally:
            repo.cerrar()

    def lanzar(self, tipo: str, opciones: dict[str, Any] | None = None) -> dict[str, str | None]:
        """Crea uno o dos trabajos encadenados (`calculo` + `ia`). Lanza `CarrilOcupado` si hay otro activo."""
        if tipo not in TIPOS_CALCULO:
            raise ValueError(f"Tipo de trabajo inválido: {tipo}")
        opts = dict(opciones or {})
        con_ia = bool(opts.get("ia")) and tipo == "informe_mensual"

        with self._cerrojo:
            ocupado_calc = self._activos_por_carril["calculo"]
            if ocupado_calc:
                raise CarrilOcupado("Ya hay un cálculo en curso.", trabajo_id=ocupado_calc)
            if con_ia:
                ocupado_ia = self._activos_por_carril["ia"]
                if ocupado_ia:
                    raise CarrilOcupado("Ya hay un análisis con IA en curso.", trabajo_id=ocupado_ia)

            # Doble verificación contra la DB en caso de creación previa no terminada
            repo = self._abrir_repo()
            try:
                db_calc = repo.trabajo_activo_en_carril("calculo")
                if db_calc:
                    raise CarrilOcupado("Ya hay un cálculo en curso.", trabajo_id=db_calc["id"])
                if con_ia:
                    db_ia = repo.trabajo_activo_en_carril("ia")
                    if db_ia:
                        raise CarrilOcupado("Ya hay un análisis con IA en curso.", trabajo_id=db_ia["id"])

                tid = uuid.uuid4().hex
                aid: str | None = uuid.uuid4().hex if con_ia else None

                repo.crear_trabajo(tid, tipo, "calculo", opts)
                self._registrar_vivo(tid, tipo, "calculo")
                self._activos_por_carril["calculo"] = tid

                if aid is not None:
                    opts_ia = {
                        "proveedor": opts.get("ia"),
                        "reutilizar_analistas": bool(opts.get("reutilizar_analistas")),
                    }
                    repo.crear_trabajo(aid, "analisis_ia", "ia", opts_ia, padre_id=tid)
                    self._registrar_vivo(aid, "analisis_ia", "ia")
                    self._activos_por_carril["ia"] = aid
            finally:
                repo.cerrar()

        self._pool_calculo.submit(self._correr_calculo, tid, tipo, opts, aid)
        return {"trabajo_id": tid, "analisis_trabajo_id": aid}

    def lanzar_analisis(
        self,
        corrida_id: int,
        *,
        proveedor: str | None = None,
        reutilizar_analistas: bool = False,
        forzar: bool = False,
    ) -> dict[str, str]:
        """Lanza un trabajo `analisis_ia` independiente sobre una corrida ya existente."""
        with self._cerrojo:
            ocupado_ia = self._activos_por_carril["ia"]
            if ocupado_ia:
                raise CarrilOcupado("Ya hay un análisis con IA en curso.", trabajo_id=ocupado_ia)
            repo = self._abrir_repo()
            try:
                db_ia = repo.trabajo_activo_en_carril("ia")
                if db_ia:
                    raise CarrilOcupado("Ya hay un análisis con IA en curso.", trabajo_id=db_ia["id"])
                aid = uuid.uuid4().hex
                opts = {
                    "corrida_id": corrida_id,
                    "proveedor": proveedor,
                    "reutilizar_analistas": reutilizar_analistas,
                    "forzar": forzar,
                }
                repo.crear_trabajo(aid, "analisis_ia", "ia", opts, corrida_id=corrida_id)
                self._registrar_vivo(aid, "analisis_ia", "ia")
                self._activos_por_carril["ia"] = aid
            finally:
                repo.cerrar()
        self._pool_ia.submit(self._correr_ia, aid, corrida_id, opts)
        return {"trabajo_id": aid}

    def lanzar_consulta_ia(
        self,
        corrida_id: int,
        consulta_id: int,
        *,
        analisis_version: int | None = None,
        chip: str | None = None,
        pregunta_saneada: str,
        proveedor: str | None = None,
        permitir_respaldo_externo: bool = False,
    ) -> dict[str, str]:
        """Lanza una consulta corta en el carril `ia` respetando cola y SSE (`v4` §2.5)."""
        with self._cerrojo:
            ocupado_ia = self._activos_por_carril["ia"]
            if ocupado_ia:
                raise CarrilOcupado("Ya hay un análisis con IA en curso.", trabajo_id=ocupado_ia)
            repo = self._abrir_repo()
            try:
                db_ia = repo.trabajo_activo_en_carril("ia")
                if db_ia:
                    raise CarrilOcupado("Ya hay un análisis con IA en curso.", trabajo_id=db_ia["id"])
                aid = uuid.uuid4().hex
                opts = {
                    "corrida_id": int(corrida_id),
                    "consulta_id": int(consulta_id),
                    "analisis_version": analisis_version,
                    "chip": chip,
                    "pregunta_saneada": pregunta_saneada,
                    "proveedor": proveedor,
                    "permitir_respaldo_externo": bool(permitir_respaldo_externo),
                }
                repo.crear_trabajo(aid, "consulta_ia", "ia", opts, corrida_id=corrida_id)
                self._registrar_vivo(aid, "consulta_ia", "ia")
                self._activos_por_carril["ia"] = aid
            finally:
                repo.cerrar()
        self._pool_ia.submit(self._correr_consulta_ia, aid, corrida_id, opts)
        return {"trabajo_id": aid}

    def lanzar_lectura(
        self,
        corrida_id: int,
        *,
        proveedor: str | None = None,
        permitir_respaldo_externo: bool = False,
        forzar: bool = True,
    ) -> dict[str, str]:
        """Rehace solo la lectura del Observatorio en el carril `ia` (`planes/inversor6` §2)."""
        with self._cerrojo:
            ocupado_ia = self._activos_por_carril["ia"]
            if ocupado_ia:
                raise CarrilOcupado("Ya hay un análisis con IA en curso.", trabajo_id=ocupado_ia)
            repo = self._abrir_repo()
            try:
                db_ia = repo.trabajo_activo_en_carril("ia")
                if db_ia:
                    raise CarrilOcupado("Ya hay un análisis con IA en curso.", trabajo_id=db_ia["id"])
                aid = uuid.uuid4().hex
                opts = {
                    "corrida_id": int(corrida_id),
                    "proveedor": proveedor,
                    "permitir_respaldo_externo": bool(permitir_respaldo_externo),
                    "forzar": bool(forzar),
                }
                repo.crear_trabajo(aid, "lectura_observatorio", "ia", opts, corrida_id=corrida_id)
                self._registrar_vivo(aid, "lectura_observatorio", "ia")
                self._activos_por_carril["ia"] = aid
            finally:
                repo.cerrar()
        self._pool_ia.submit(
            self._correr_ia_simple, aid, corrida_id, opts, self._ejecutor_lectura, "Lectura del Observatorio"
        )
        return {"trabajo_id": aid}

    def lanzar_estudio(
        self,
        *,
        proveedor: str | None = None,
        permitir_respaldo_externo: bool = False,
    ) -> dict[str, str]:
        """Hace el estudio económico completo en el carril `ia` (`planes/inversor6` §3)."""
        with self._cerrojo:
            ocupado_ia = self._activos_por_carril["ia"]
            if ocupado_ia:
                raise CarrilOcupado("Ya hay un análisis con IA en curso.", trabajo_id=ocupado_ia)
            repo = self._abrir_repo()
            try:
                db_ia = repo.trabajo_activo_en_carril("ia")
                if db_ia:
                    raise CarrilOcupado("Ya hay un análisis con IA en curso.", trabajo_id=db_ia["id"])
                aid = uuid.uuid4().hex
                opts = {"proveedor": proveedor, "permitir_respaldo_externo": bool(permitir_respaldo_externo)}
                repo.crear_trabajo(aid, "estudio_economico", "ia", opts, corrida_id=None)
                self._registrar_vivo(aid, "estudio_economico", "ia")
                self._activos_por_carril["ia"] = aid
            finally:
                repo.cerrar()
        self._pool_ia.submit(self._correr_ia_simple, aid, None, opts, self._ejecutor_estudio, "Estudio económico")
        return {"trabajo_id": aid}

    def _registrar_vivo(self, tid: str, tipo: str, carril: str) -> None:
        ahora = self._reloj.ahora()
        self._cancelaciones[tid] = threading.Event()
        self._eventos_fin[tid] = threading.Event()
        self._ordenes[tid] = 0
        self._estado_vivo[tid] = {
            "id": tid,
            "tipo": tipo,
            "carril": carril,
            "paso_actual": None,
            "pasos_hechos": 0,
            "pasos_total": PASOS_TOTAL_POR_TIPO.get(tipo, 1),
            "ultima_linea": "",
            "ultimo_evento_dt": ahora,
            "ultimo_latido_dt": ahora,
            "paso_inicio_dt": None,
            "espera": tipo,
            "esperado_ms": self._esperado_defecto_ms,
            "maximo_ms": self._maximo_defecto_ms,
            "aviso_demora_enviado": False,
            "terminado": False,
        }

    def _correr_calculo(self, tid: str, tipo: str, opts: dict[str, Any], aid: str | None) -> None:
        cancel_ev = self._cancelaciones[tid]
        ctx = ContextoTrabajo(self, tid, cancel_ev)
        ahora_txt = _iso_utc(self._reloj.ahora())
        repo = self._abrir_repo()
        corrida_id: int | None = None
        estado_final = "terminado"
        error_msg: str | None = None
        try:
            repo.actualizar_trabajo(tid, estado="corriendo", iniciado=ahora_txt)
            if cancel_ev.is_set():
                estado_final = "cancelado"
                error_msg = "Cancelado por la persona."
            else:
                if tipo == "informe_mensual" and self._ejecutor_calculo is not None:
                    res = self._ejecutor_calculo(repo, ctx) or {}
                elif tipo == "planes" and self._ejecutor_planes is not None:
                    res = self._ejecutor_planes(repo, ctx) or {}
                elif tipo == "actualizar_datos" and self._ejecutor_actualizar is not None:
                    res = self._ejecutor_actualizar(repo, ctx) or {}
                elif tipo == "ingesta_noticias" and self._ejecutor_noticias is not None:
                    res = self._ejecutor_noticias(repo, ctx) or {}
                else:
                    res = {}
                corrida_id = res.get("corrida_id")
                if cancel_ev.is_set():
                    estado_final = "cancelado"
                    error_msg = "Cancelado por la persona."
        except Exception as exc:
            if cancel_ev.is_set():
                estado_final = "cancelado"
                error_msg = "Cancelado por la persona."
            else:
                estado_final = "fallido"
                error_msg = redactar_texto(str(exc) or type(exc).__name__)
                log.exception("Falló el trabajo %s (%s)", tid, tipo)
        finally:
            fin_txt = _iso_utc(self._reloj.ahora())
            # Si ya fue marcado colgado por el vigilante, no sobreescribir
            ya_cerrado = False
            with self._cerrojo:
                vivo = self._estado_vivo.get(tid)
                ya_cerrado = bool(vivo and vivo.get("terminado"))
                if vivo:
                    vivo["terminado"] = True
                if self._activos_por_carril["calculo"] == tid:
                    self._activos_por_carril["calculo"] = None
            if not ya_cerrado:
                repo.actualizar_trabajo(
                    tid, estado=estado_final, terminado=fin_txt, error=error_msg, corrida_id=corrida_id
                )
                self.emitir_evento(
                    tid,
                    "fin",
                    "fin",
                    {
                        "estado": estado_final,
                        "corrida_id": corrida_id,
                        "analisis_version": None,
                        "resumen": error_msg or "Completado.",
                    },
                )
            repo.cerrar()
            self._eventos_fin[tid].set()

        if aid is not None:
            if estado_final == "terminado" and corrida_id is not None:
                opts_ia = {"proveedor": opts.get("ia"), "reutilizar_analistas": bool(opts.get("reutilizar_analistas"))}
                self._pool_ia.submit(self._correr_ia, aid, corrida_id, opts_ia)
            else:
                self._cancelar_por_padre(aid, corrida_id)

    def _cancelar_por_padre(self, aid: str, corrida_id: int | None) -> None:
        repo = self._abrir_repo()
        try:
            fin_txt = _iso_utc(self._reloj.ahora())
            repo.actualizar_trabajo(
                aid, estado="cancelado", terminado=fin_txt, error="padre_fallido", corrida_id=corrida_id
            )
            with self._cerrojo:
                vivo = self._estado_vivo.get(aid)
                if vivo:
                    vivo["terminado"] = True
                if self._activos_por_carril["ia"] == aid:
                    self._activos_por_carril["ia"] = None
            self.emitir_evento(
                aid,
                "fin",
                "fin",
                {
                    "estado": "cancelado",
                    "corrida_id": corrida_id,
                    "analisis_version": None,
                    "resumen": "Cancelado por fallo en cálculo.",
                },
            )
        finally:
            repo.cerrar()
            self._eventos_fin[aid].set()

    def _correr_ia(self, aid: str, corrida_id: int, opts: dict[str, Any]) -> None:
        cancel_ev = self._cancelaciones[aid]
        ctx = ContextoTrabajo(self, aid, cancel_ev)
        ahora_txt = _iso_utc(self._reloj.ahora())
        repo = self._abrir_repo()
        analisis_ver: int | None = None
        estado_final = "terminado"
        error_msg: str | None = None
        try:
            repo.actualizar_trabajo(aid, estado="corriendo", iniciado=ahora_txt, corrida_id=corrida_id)
            if cancel_ev.is_set():
                estado_final = "cancelado"
                error_msg = "Cancelado por la persona."
            elif self._ejecutor_ia is not None:
                ctx.opts = opts  # type: ignore[attr-defined]
                ctx.corrida_id = corrida_id  # type: ignore[attr-defined]
                res = self._ejecutor_ia(repo, ctx) or {}
                analisis_ver = res.get("analisis_version")
                if cancel_ev.is_set():
                    estado_final = "cancelado"
                    error_msg = "Cancelado por la persona."
        except Exception as exc:
            if cancel_ev.is_set():
                estado_final = "cancelado"
                error_msg = "Cancelado por la persona."
            else:
                estado_final = "fallido"
                error_msg = redactar_texto(str(exc) or type(exc).__name__)
                log.exception("Falló el trabajo de IA %s", aid)
        finally:
            fin_txt = _iso_utc(self._reloj.ahora())
            ya_cerrado = False
            with self._cerrojo:
                vivo = self._estado_vivo.get(aid)
                ya_cerrado = bool(vivo and vivo.get("terminado"))
                if vivo:
                    vivo["terminado"] = True
                if self._activos_por_carril["ia"] == aid:
                    self._activos_por_carril["ia"] = None
            if not ya_cerrado:
                repo.actualizar_trabajo(
                    aid,
                    estado=estado_final,
                    terminado=fin_txt,
                    error=error_msg,
                    corrida_id=corrida_id,
                    analisis_id=analisis_ver,
                )
                self.emitir_evento(
                    aid,
                    "fin",
                    "fin",
                    {
                        "estado": estado_final,
                        "corrida_id": corrida_id,
                        "analisis_version": analisis_ver,
                        "resumen": error_msg or "Análisis con IA completado.",
                    },
                )
            repo.cerrar()
            self._eventos_fin[aid].set()

    def _correr_consulta_ia(self, aid: str, corrida_id: int, opts: dict[str, Any]) -> None:
        self._correr_ia_simple(aid, corrida_id, opts, self._ejecutor_consulta_ia, "Consulta con IA")

    def _correr_ia_simple(
        self,
        aid: str,
        corrida_id: int | None,
        opts: dict[str, Any],
        ejecutor: Callable[[Any, ContextoTrabajo], dict[str, Any]] | None,
        rotulo: str,
    ) -> None:
        cancel_ev = self._cancelaciones[aid]
        ctx = ContextoTrabajo(self, aid, cancel_ev)
        ahora_txt = _iso_utc(self._reloj.ahora())
        repo = self._abrir_repo()
        analisis_ver: int | None = opts.get("analisis_version")
        estado_final = "terminado"
        error_msg: str | None = None
        try:
            repo.actualizar_trabajo(aid, estado="corriendo", iniciado=ahora_txt, corrida_id=corrida_id)
            if cancel_ev.is_set():
                estado_final = "cancelado"
                error_msg = "Cancelado por la persona."
            elif ejecutor is not None:
                ctx.opts = opts  # type: ignore[attr-defined]
                ctx.corrida_id = corrida_id  # type: ignore[attr-defined]
                res = ejecutor(repo, ctx) or {}
                analisis_ver = res.get("analisis_version") or analisis_ver
                if cancel_ev.is_set():
                    estado_final = "cancelado"
                    error_msg = "Cancelado por la persona."
        except Exception as exc:
            if cancel_ev.is_set():
                estado_final = "cancelado"
                error_msg = "Cancelado por la persona."
            else:
                estado_final = "fallido"
                error_msg = redactar_texto(str(exc) or type(exc).__name__)
                log.exception("Falló el trabajo %s", aid)
        finally:
            fin_txt = _iso_utc(self._reloj.ahora())
            ya_cerrado = False
            with self._cerrojo:
                vivo = self._estado_vivo.get(aid)
                ya_cerrado = bool(vivo and vivo.get("terminado"))
                if vivo:
                    vivo["terminado"] = True
                if self._activos_por_carril["ia"] == aid:
                    self._activos_por_carril["ia"] = None
            if not ya_cerrado:
                repo.actualizar_trabajo(
                    aid,
                    estado=estado_final,
                    terminado=fin_txt,
                    error=error_msg,
                    corrida_id=corrida_id,
                    analisis_id=analisis_ver,
                )
                self.emitir_evento(
                    aid,
                    "fin",
                    "fin",
                    {
                        "estado": estado_final,
                        "corrida_id": corrida_id,
                        "analisis_version": analisis_ver,
                        "resumen": error_msg or f"{rotulo} completada.",
                    },
                )
            repo.cerrar()
            self._eventos_fin[aid].set()

    def _actualizar_estado_paso(
        self,
        tid: str,
        *,
        paso: str,
        estado_paso: str,
        espera: str,
        esperado_ms: int | None,
        maximo_ms: int | None,
    ) -> None:
        ahora = self._reloj.ahora()
        with self._cerrojo:
            vivo = self._estado_vivo.get(tid)
            if not vivo:
                return
            vivo["paso_actual"] = paso
            vivo["ultimo_evento_dt"] = ahora
            vivo["ultimo_latido_dt"] = ahora
            if estado_paso == "empieza":
                vivo["paso_inicio_dt"] = ahora
                vivo["espera"] = espera
                vivo["esperado_ms"] = esperado_ms if esperado_ms is not None else self._esperado_defecto_ms
                vivo["maximo_ms"] = maximo_ms if maximo_ms is not None else self._maximo_defecto_ms
                vivo["aviso_demora_enviado"] = False
            elif estado_paso in ("termina", "omitido", "fallido"):
                vivo["pasos_hechos"] = min(vivo["pasos_total"], int(vivo["pasos_hechos"]) + 1)
                vivo["paso_inicio_dt"] = None

    def _tocar_actividad(self, tid: str, *, paso: str | None = None, ultima_linea: str | None = None) -> None:
        ahora = self._reloj.ahora()
        with self._cerrojo:
            vivo = self._estado_vivo.get(tid)
            if not vivo:
                return
            if paso:
                vivo["paso_actual"] = paso
            if ultima_linea is not None:
                vivo["ultima_linea"] = redactar_texto(ultima_linea)[:200]
            vivo["ultimo_evento_dt"] = ahora
            vivo["ultimo_latido_dt"] = ahora

    def _actualizar_progreso_ia(self, tid: str, info: dict[str, Any]) -> None:
        with self._cerrojo:
            vivo = self._estado_vivo.get(tid)
            if not vivo:
                return
            if info.get("progreso_ponderado") is not None:
                vivo["progreso_ponderado"] = float(info["progreso_ponderado"])
            if info.get("etapas") is not None and info.get("p50_segundos") is not None:
                vivo["linea_tiempo"] = info
            elif info.get("etapas") is not None:
                base_lt = dict(vivo.get("linea_tiempo") or {})
                base_lt.update(
                    {
                        k: v
                        for k, v in info.items()
                        if k
                        in (
                            "paso_indice",
                            "pasos_totales_estimados",
                            "progreso_ponderado",
                            "eta_p50_segundos",
                            "eta_p85_segundos",
                            "etiqueta_eta",
                            "etapas",
                        )
                        and v is not None
                    }
                )
                if "proveedor" in base_lt:
                    vivo["linea_tiempo"] = base_lt

    def emitir_evento(self, tid: str, tipo: str, paso: str, datos: dict[str, Any]) -> dict[str, Any]:
        datos_limpios = _limpiar_diccionario(datos)
        paso_limpio = redactar_texto(paso)
        momento = _iso_utc(self._reloj.ahora())
        if tipo in EVENTOS_TRANSITORIOS:
            evento = {
                "trabajo_id": tid,
                "orden": None,
                "momento": momento,
                "tipo": tipo,
                "paso": paso_limpio,
                "datos": datos_limpios,
            }
        else:
            with self._cerrojo:
                orden = self._ordenes.get(tid, 0) + 1
                self._ordenes[tid] = orden
            repo = self._abrir_repo()
            try:
                evento = repo.agregar_evento_trabajo(tid, orden, tipo, paso_limpio, datos_limpios, momento=momento)
            finally:
                repo.cerrar()

        with self._cerrojo:
            colas = list(self._suscriptores.get(tid, ()))
        for c in colas:
            try:
                c.put_nowait(evento)
            except queue.Full:
                pass
        return evento

    def _ciclo_vigilancia(self) -> None:
        paso_tiempo = min(self._intervalo_latido_s, self._intervalo_vigilante_s, 0.2)
        while not self._apagar_ev.wait(paso_tiempo):
            ahora = self._reloj.ahora()
            activos: list[tuple[str, dict[str, Any]]] = []
            with self._cerrojo:
                for tid, vivo in self._estado_vivo.items():
                    if not vivo.get("terminado"):
                        activos.append((tid, dict(vivo)))

            for tid, vivo in activos:
                inicio_paso = vivo.get("paso_inicio_dt")
                if not isinstance(inicio_paso, datetime):
                    continue
                transcurrido_ms = max(0, int((ahora - inicio_paso).total_seconds() * 1000))
                desde_latido_s = (ahora - vivo["ultimo_latido_dt"]).total_seconds()
                esperado_ms = int(vivo["esperado_ms"])
                maximo_ms = int(vivo["maximo_ms"])

                if transcurrido_ms > maximo_ms:
                    self._marcar_colgado(tid, vivo.get("paso_actual") or "desconocido", transcurrido_ms)
                    continue

                if transcurrido_ms > esperado_ms and not vivo.get("aviso_demora_enviado"):
                    with self._cerrojo:
                        if tid in self._estado_vivo:
                            self._estado_vivo[tid]["aviso_demora_enviado"] = True
                    self.emitir_evento(
                        tid,
                        "aviso",
                        vivo.get("paso_actual") or "general",
                        {
                            "texto": (
                                f"Tarda más de lo normal: esperando {vivo.get('espera')} "
                                f"({max(1, transcurrido_ms // 1000)} s)."
                            ),
                            "nivel": "aviso",
                            "codigo": "demora_esperada",
                        },
                    )

                if desde_latido_s >= self._latido_silencio_s:
                    with self._cerrojo:
                        if tid in self._estado_vivo:
                            self._estado_vivo[tid]["ultimo_latido_dt"] = ahora
                    self.emitir_evento(
                        tid,
                        "latido",
                        vivo.get("paso_actual") or "general",
                        {
                            "espera": str(vivo.get("espera") or "proceso"),
                            "transcurrido_ms": transcurrido_ms,
                            "esperado_ms": esperado_ms,
                        },
                    )

    def _marcar_colgado(self, tid: str, paso: str, transcurrido_ms: int) -> None:
        motivo = f"El paso '{paso}' superó el tiempo máximo sin avanzar ({transcurrido_ms // 1000} s)."
        with self._cerrojo:
            vivo = self._estado_vivo.get(tid)
            if not vivo or vivo.get("terminado"):
                return
            vivo["terminado"] = True
            carril = vivo["carril"]
            if self._activos_por_carril.get(carril) == tid:
                self._activos_por_carril[carril] = None
            cancel_ev = self._cancelaciones.get(tid)
            if cancel_ev:
                cancel_ev.set()
        log.error("Trabajo %s colgado en paso %s; pilas activas:\n%s", tid, paso, "".join(traceback.format_stack()))
        fin_txt = _iso_utc(self._reloj.ahora())
        repo = self._abrir_repo()
        try:
            repo.actualizar_trabajo(tid, estado="colgado", terminado=fin_txt, error=motivo)
        finally:
            repo.cerrar()
        self.emitir_evento(
            tid,
            "fin",
            "fin",
            {"estado": "colgado", "corrida_id": None, "analisis_version": None, "resumen": motivo},
        )
        ev_fin = self._eventos_fin.get(tid)
        if ev_fin:
            ev_fin.set()

    def cancelar(self, trabajo_id: str) -> dict[str, Any]:
        repo = self._abrir_repo()
        try:
            job = repo.leer_trabajo(trabajo_id)
        finally:
            repo.cerrar()
        if not job:
            raise RegistroNoEncontrado("Trabajo inexistente.")
        if job["estado"] not in ("en_cola", "corriendo"):
            raise TrabajoEstadoInvalido(f"El trabajo ya está en estado '{job['estado']}' y no se puede cancelar.")
        ev = self._cancelaciones.get(trabajo_id)
        if ev:
            ev.set()
        return job

    def leer_trabajo_con_progreso(self, trabajo_id: str) -> dict[str, Any] | None:
        repo = self._abrir_repo()
        try:
            job = repo.leer_trabajo(trabajo_id)
            if not job:
                return None
            eventos = repo.listar_eventos_trabajo(trabajo_id)
        finally:
            repo.cerrar()
        with self._cerrojo:
            vivo = dict(self._estado_vivo.get(trabajo_id) or {})
        total = PASOS_TOTAL_POR_TIPO.get(job["tipo"], 1)
        hechos = int(
            vivo.get("pasos_hechos")
            or sum(1 for e in eventos if e["tipo"] == "paso" and e["datos"].get("estado") in ("termina", "omitido"))
        )
        paso_actual = vivo.get("paso_actual") or (eventos[-1]["paso"] if eventos else None)
        avance = (
            round(min(1.0, float(vivo["progreso_ponderado"])), 4)
            if vivo.get("progreso_ponderado") is not None
            else (round(min(1.0, hechos / total), 4) if total else None)
        )
        linea_tiempo = vivo.get("linea_tiempo") or reconstruir_linea_tiempo_trabajo(eventos)
        analisis = (job["corrida_id"], job["analisis_id"]) if job.get("corrida_id") and job.get("analisis_id") else None
        return {
            **job,
            "analisis": analisis,
            "paso_actual": paso_actual,
            "pasos_hechos": hechos,
            "pasos_total": total,
            "avance": avance,
            "linea_tiempo": linea_tiempo,
            "eventos": eventos,
            "ultima_linea": vivo.get("ultima_linea", ""),
            "ultimo_movimiento": _iso_utc(vivo["ultimo_evento_dt"])
            if "ultimo_evento_dt" in vivo
            else job.get("iniciado") or job["creado"],
        }

    def listar_actividad(self, limite: int = 50) -> list[dict[str, Any]]:
        repo = self._abrir_repo()
        try:
            trabajos = repo.listar_trabajos(limite=limite)
        finally:
            repo.cerrar()
        with self._cerrojo:
            vivos = {k: dict(v) for k, v in self._estado_vivo.items()}
        salida: list[dict[str, Any]] = []
        for t in trabajos:
            v = vivos.get(t["id"]) or {}
            total = PASOS_TOTAL_POR_TIPO.get(t["tipo"], 1)
            hechos = int(v.get("pasos_hechos") or (total if t["estado"] == "terminado" else 0))
            analisis = (t["corrida_id"], t["analisis_id"]) if t.get("corrida_id") and t.get("analisis_id") else None
            salida.append(
                {
                    **t,
                    "analisis": analisis,
                    "paso_actual": v.get("paso_actual"),
                    "pasos_hechos": hechos,
                    "pasos_total": total,
                    "avance": round(min(1.0, hechos / total), 4) if total else None,
                }
            )
        return salida

    def suscribir(
        self, trabajo_id: str, despues_de_orden: int = 0
    ) -> tuple[queue.Queue[dict[str, Any]], list[dict[str, Any]]]:
        cola: queue.Queue[dict[str, Any]] = queue.Queue(maxsize=256)
        with self._cerrojo:
            self._suscriptores.setdefault(trabajo_id, []).append(cola)
        repo = self._abrir_repo()
        try:
            historial = repo.listar_eventos_trabajo(trabajo_id, despues_de_orden=despues_de_orden)
        finally:
            repo.cerrar()
        return cola, historial

    def desuscribir(self, trabajo_id: str, cola: queue.Queue[dict[str, Any]]) -> None:
        with self._cerrojo:
            lista = self._suscriptores.get(trabajo_id)
            if lista and cola in lista:
                lista.remove(cola)

    def exportar_texto(self, trabajo_id: str) -> str:
        info = self.leer_trabajo_con_progreso(trabajo_id)
        if not info:
            raise RegistroNoEncontrado("Trabajo inexistente.")
        lineas = [
            f"Trabajo: {info['id']} ({info['tipo']}, carril {info['carril']})",
            f"Estado: {info['estado']}",
            f"Creado: {info['creado']}",
        ]
        if info.get("error"):
            lineas.append(f"Error: {redactar_texto(str(info['error']))}")
        for ev in info["eventos"]:
            detalle = redactar_texto(
                str(ev["datos"].get("texto") or ev["datos"].get("estado") or ev["datos"].get("resumen") or "")
            )
            lineas.append(f"{ev['momento']} [{ev['tipo']}] {ev['paso']}: {detalle}")
        return "\n".join(lineas) + "\n"

    def esperando_trabajo(self, trabajo_id: str) -> bool:
        repo = self._abrir_repo()
        try:
            t = repo.leer_trabajo(trabajo_id)
            return bool(t and t["estado"] in ("en_cola", "corriendo"))
        finally:
            repo.cerrar()

    def esperar(self, trabajo_id: str, timeout: float = 30.0) -> bool:
        ev = self._eventos_fin.get(trabajo_id)
        if ev is not None:
            return ev.wait(timeout=timeout)
        return not self.esperando_trabajo(trabajo_id)

    def estado_progreso_legado(self) -> dict[str, Any]:
        """Adaptación para `/api/progreso` y reemplazo en `escritorio/principal.py`."""
        with self._cerrojo:
            activo_id = self._activos_por_carril["calculo"] or self._activos_por_carril["ia"]
        repo = self._abrir_repo()
        try:
            recientes = repo.listar_trabajos(limite=2)
            objetivo = activo_id or (recientes[0]["id"] if recientes else None)
            if not objetivo:
                return {"corriendo": False, "mensajes": [], "error": None, "terminado": None}
            info = self.leer_trabajo_con_progreso(objetivo)
        finally:
            repo.cerrar()
        if not info:
            return {"corriendo": False, "mensajes": [], "error": None, "terminado": None}
        mensajes = []
        for ev in info["eventos"]:
            texto = ev["datos"].get("texto") or (
                f"{ev['paso']} ({ev['datos'].get('estado')})" if ev["tipo"] == "paso" else ""
            )
            if texto:
                mensajes.append(texto)
        if not mensajes and info.get("ultima_linea"):
            mensajes.append(info["ultima_linea"])
        return {
            "corriendo": bool(activo_id) or info["estado"] in ("en_cola", "corriendo"),
            "mensajes": mensajes,
            "error": info["error"] if info["estado"] in ("fallido", "colgado") else None,
            "terminado": info["terminado"],
            "trabajo_id": info["id"],
            "paso_actual": info["paso_actual"],
            "pasos_hechos": info["pasos_hechos"],
            "pasos_total": info["pasos_total"],
            "ultimo_movimiento": info["ultimo_movimiento"],
        }

    def cerrar(self, esperar: bool = False) -> None:
        self._apagar_ev.set()
        with self._cerrojo:
            for ev in self._cancelaciones.values():
                ev.set()
        self._pool_calculo.shutdown(wait=esperar)
        self._pool_ia.shutdown(wait=esperar)
        if esperar and self._hilo_vigia.is_alive():
            self._hilo_vigia.join(timeout=2.0)
