"""Orquestador `PasarelaUnificada` que implementa `PasarelaIA` (`15` §2-§10)."""

from __future__ import annotations

import logging
import random
import threading
from datetime import datetime
from decimal import Decimal
from typing import Any, Callable, Iterator

from inversor.adaptadores.ia.pasarela.cache import CacheIA, clave_cache
from inversor.adaptadores.ia.pasarela.circuito import CortacircuitoProveedor
from inversor.adaptadores.ia.pasarela.enrutador import CandidatoDestino, seleccionar_candidatos
from inversor.adaptadores.ia.pasarela.limitador import LimitadorIA, RelojSistema, TurnoNoDisponible
from inversor.adaptadores.ia.pasarela.modelos_orden import elegir_modelo_disponible
from inversor.adaptadores.ia.pasarela.reintentos import calcular_espera_s
from inversor.adaptadores.ia.pasarela.telemetria import gasto_mes_actual_usd, registrar_intento_telemetria
from inversor.adaptadores.secretos.almacen_windows import huella_clave
from inversor.aplicacion.modelos_ia import (
    ErrorIA,
    ErrorLLM,
    EstadoProveedor,
    EstadoProveedorTipo,
    Estimacion,
    Fragmento,
    IntentoFallido,
    Nivel,
    PedidoLLM,
    ProveedorId,
    RespuestaLLM,
    ResultadoPrueba,
    TipoError,
    Uso,
)
from inversor.config.modelos_ia import (
    ConfigIA,
    Limites,
    Precios,
    ProveedorConfig,
    buscar_modelo_config,
    valores_arranque_nivel,
)
from inversor.dominio.ia.estimador import normalizar_perfil_hardware, plazo_adaptativo_local

_TEXTOS_ESTADO: dict[EstadoProveedorTipo, str] = {
    "listo": "Listo",
    "sin_clave": "Falta la clave",
    "clave_rechazada": "La clave fue rechazada",
    "limitado": "Límite por minuto activo",
    "saturado": "Saturado — usando respaldo",
    "cuota_agotada": "Cuota del día agotada — usando respaldo",
    "sin_conexion": "Sin conexión (¿está abierto Ollama?)",
    "sin_precio": "Falta el precio del modelo: no se puede controlar el tope",
    "no_instalado": "Falta instalar el paquete del proveedor",
    "sin_modelo": "No hay ningún modelo seleccionado o descargado",
    "desactivado": "Desactivado",
}

log = logging.getLogger("inversor.ia")

_elegir_modelo_disponible = elegir_modelo_disponible

_FRASES_MODELO_INVALIDO = (
    "not found",
    "not_found",
    "model_not_found",
    "not supported",
    "no longer available",
    "deprecated",
    "retired",
    "discontinued",
    "shut down",
    "does not exist",
    "unknown model",
    "invalid model",
)


def _es_error_modelo_invalido(err_llm: ErrorLLM) -> bool:
    if err_llm.http_estado == 404:
        return True
    if err_llm.tipo != TipoError.PEDIDO and err_llm.http_estado != 400:
        return False
    low = (err_llm.mensaje_publico or "").lower()
    return any(frase in low for frase in _FRASES_MODELO_INVALIDO)


def _preferidos_con_precio(cfg_p: ProveedorConfig | None) -> set[str] | None:
    if cfg_p is None or cfg_p.nivel != Nivel.PAGO:
        return None
    con_precio = {mid for mid, mcfg in cfg_p.modelos.items() if mcfg.precios.get(Nivel.PAGO) is not None}
    return con_precio or None


def _costo_real_usd(uso: Uso, precios: Precios | None) -> Decimal:
    if precios is None:
        return Decimal("0")
    no_cacheados = max(0, uso.entrada - uso.entrada_cacheada)
    costo = Decimal(str(no_cacheados)) * precios.entrada_usd_por_millon / Decimal("1000000") + Decimal(
        str(uso.salida)
    ) * precios.salida_usd_por_millon / Decimal("1000000")
    if uso.entrada_cacheada > 0 and precios.entrada_cacheada_usd_por_millon is not None:
        costo += Decimal(str(uso.entrada_cacheada)) * precios.entrada_cacheada_usd_por_millon / Decimal("1000000")
    elif uso.entrada_cacheada > 0:
        costo += Decimal(str(uso.entrada_cacheada)) * precios.entrada_usd_por_millon / Decimal("1000000")
    if uso.busquedas > 0 and precios.busqueda_usd_por_mil is not None:
        costo += Decimal(str(uso.busquedas)) * precios.busqueda_usd_por_mil / Decimal("1000")
    return costo.quantize(Decimal("0.000001"))


class PasarelaUnificada:
    """Implementación completa de `PasarelaIA` con limitador, circuito, respaldo, caché y telemetría."""

    def __init__(
        self,
        *,
        config: ConfigIA,
        proveedores: dict[ProveedorId, Any],
        claves: dict[ProveedorId, str] | None = None,
        origenes_claves: dict[ProveedorId, str | None] | None = None,
        repo_factory: Callable[[], Any],
        reloj: Any | None = None,
        on_aviso: Callable[[str, str], None] | None = None,
        cancelado_fn: Callable[[], bool] | None = None,
        trabajo_id: str | None = None,
        rng: random.Random | None = None,
        on_modelo_actualizado: Callable[[ProveedorId, str, str], None] | None = None,
        perfil_hw_local: str | None = None,
    ) -> None:
        self._config = config
        self._proveedores = dict(proveedores)
        self._claves = dict(claves or {})
        self._origenes = dict(origenes_claves or {})
        self._repo_factory = repo_factory
        self._reloj = reloj or RelojSistema()
        self._on_aviso = on_aviso
        self._cancelado_fn = cancelado_fn
        self._trabajo_id = trabajo_id
        self._rng = rng
        self._on_modelo_actualizado = on_modelo_actualizado
        self._perfil_hw_local = perfil_hw_local

        self._limitador = LimitadorIA(
            repo_factory=repo_factory,
            reloj=self._reloj,
            max_espera_turno_s=config.max_espera_turno_s,
        )
        self._circuito = CortacircuitoProveedor(
            fallos_para_abrir=config.cortacircuito.fallos_para_abrir,
            enfriamiento_s=config.cortacircuito.enfriamiento_s,
        )
        self._cache = CacheIA(
            repo_factory=repo_factory,
            ventana_s=config.cache_ventana_s,
            reloj=self._reloj,
        )
        self._claves_rechazadas: set[ProveedorId] = set()
        self._sin_conexion: set[ProveedorId] = set()
        self._ultimo_error: dict[ProveedorId, TipoError] = {}
        self._ultima_prueba: dict[ProveedorId, tuple[float, ResultadoPrueba]] = {}
        self._avisos_emitidos: set[str] = set()
        self._lock = threading.Lock()

    def _emitir_aviso_unico(self, llave_episodio: str, codigo: str, texto: str) -> None:
        if self._on_aviso is None:
            return
        with self._lock:
            if llave_episodio in self._avisos_emitidos:
                return
            self._avisos_emitidos.add(llave_episodio)
        self._on_aviso(codigo, texto)

    def _huellas_y_origenes(self) -> tuple[dict[ProveedorId, str | None], dict[ProveedorId, str | None]]:
        huellas: dict[ProveedorId, str | None] = {}
        origenes: dict[ProveedorId, str | None] = {}
        for pid in ("gemini", "claude", "openai", "openrouter", "local"):
            if pid == "local":
                huellas[pid] = "local"
                origenes[pid] = None
                continue
            clave = self._claves.get(pid)  # type: ignore[arg-type]
            ori = self._origenes.get(pid)  # type: ignore[arg-type]
            if clave:
                huellas[pid] = huella_clave(clave)
                origenes[pid] = ori or "almacen"
            elif ori == "sesion_ant":
                huellas[pid] = "sesion_ant"
                origenes[pid] = "sesion_ant"
            else:
                huellas[pid] = None
                origenes[pid] = None
        return huellas, origenes

    def _candidatos(
        self,
        pedido: PedidoLLM,
        motivos_descarte: dict[ProveedorId, str] | None = None,
    ) -> tuple[list[CandidatoDestino], bool]:
        huellas, _ = self._huellas_y_origenes()
        gasto = gasto_mes_actual_usd(self._repo_factory, self._reloj.ahora())
        return seleccionar_candidatos(
            pedido=pedido,
            config=self._config,
            proveedores=self._proveedores,
            huellas_claves=huellas,
            claves_rechazadas=self._claves_rechazadas,
            gasto_mes_usd=gasto,
            esta_circuito_abierto=lambda dest: self._circuito.esta_abierto(dest, self._reloj.monotonic()),
            esta_cuota_agotada=lambda pid, huella, mod, lim: (
                self._limitador.esta_cuota_agotada(
                    proveedor=pid,
                    clave_huella=huella,
                    modelo=mod,
                    rpd=lim.rpd,
                    reinicio=lim.reinicio_diario,
                )
                is not None
            ),
            motivos_descarte=motivos_descarte,
        )

    def _tokens_estimados(self, pedido: PedidoLLM) -> int:
        chars = sum(len(m.texto) for m in pedido.mensajes)
        return max(1, chars // 4) + int(pedido.max_tokens_salida)

    def _ejecutar_en_candidatos(
        self,
        pedido: PedidoLLM,
        *,
        modo_stream: bool,
    ) -> Iterator[Fragmento | RespuestaLLM]:
        motivos_descarte: dict[ProveedorId, str] = {}
        candidatos, sin_busq_forzada = self._candidatos(pedido, motivos_descarte=motivos_descarte)
        if not candidatos:
            resumen = "; ".join(
                f"{pid}: {_TEXTOS_ESTADO.get(cod, cod)}"  # type: ignore[arg-type]
                for pid, cod in motivos_descarte.items()
            )
            log.error("IA sin candidatos (%s): %s", pedido.tarea.value, resumen or "sin motivos")
            msg_sin = (
                f"No hay ningún proveedor de IA disponible para esta tarea ({resumen})."
                if resumen
                else "No hay ningún proveedor de IA disponible para esta tarea."
            )
            raise ErrorIA(msg_sin, codigo="sin_destino", intentos=[])
        if sin_busq_forzada:
            self._emitir_aviso_unico(
                f"sin_busq:{pedido.tarea.value}",
                "sin_busqueda_web",
                "Sin noticias del día: el proveedor disponible no busca en la web.",
            )

        intentos_fallidos: list[IntentoFallido] = []
        destino_fallido_previo: str | None = None
        reintentos_pol = self._config.reintentos
        plazo_fin = self._reloj.monotonic() + float(pedido.plazo_s)

        for cand in candidatos:
            adaptador = self._proveedores[cand.proveedor]
            huella = (self._huellas_y_origenes()[0].get(cand.proveedor)) or "local"
            modelo_activo = cand.modelo
            destino_llave = f"{cand.proveedor}/{modelo_activo}"
            intento = 0
            fallos_circuito_en_destino = 0
            reintento_esquema_usado = False
            reintento_corte_local_usado = False
            recuperado_modelo_usado = False
            cuatro_29_seguidos = 0
            ultimo_motivo_respaldo: str | None = None
            pedido_efectivo = pedido
            plazo_fin_cand = (
                self._reloj.monotonic() + plazo_adaptativo_local(float(pedido.plazo_s), self._perfil_hw_local)
                if cand.nivel == Nivel.LOCAL
                else plazo_fin
            )

            while intento < reintentos_pol.max_intentos:
                if self._cancelado_fn is not None and self._cancelado_fn():
                    raise ErrorIA("Pedido de IA cancelado.", codigo="cancelado", intentos=intentos_fallidos)
                restante_s = plazo_fin_cand - self._reloj.monotonic()
                if restante_s <= 0:
                    break

                intento += 1
                tokens_est = self._tokens_estimados(pedido)
                emitio_fragmento = False
                t0_mono = self._reloj.monotonic()
                sec_lbl = pedido.etiqueta.value if pedido.etiqueta else "-"
                log.info(
                    "IA: %s (%s) -> %s/%s intento %d/%d",
                    pedido.tarea.value,
                    sec_lbl,
                    cand.proveedor,
                    modelo_activo,
                    intento,
                    reintentos_pol.max_intentos,
                )

                try:
                    with self._limitador.adquirir(
                        proveedor=cand.proveedor,
                        clave_huella=huella,
                        modelo=modelo_activo,
                        rpm=cand.limites.rpm,
                        tpm=cand.limites.tpm,
                        rpd=cand.limites.rpd,
                        concurrencia=cand.limites.concurrencia,
                        espaciado_min_s=cand.limites.espaciado_min_s,
                        tokens_estimados=tokens_est,
                        plazo_s=restante_s,
                        reinicio=cand.limites.reinicio_diario,
                        on_espera=lambda seg, p=cand.proveedor: self._emitir_aviso_unico(
                            f"espera:{p}",
                            "esperando_turno",
                            f"Esperando turno en {p}: {int(seg)} s",
                        ),
                        on_alerta_80=lambda rest, lim, p=cand.proveedor: self._emitir_aviso_unico(
                            f"80:{p}",
                            "cuota_80",
                            f"Te quedan {rest} pedidos de {p} por hoy (de {lim}).",
                        ),
                    ) as ajustar_tokens:
                        if cand.nivel == Nivel.LOCAL:
                            perfil_norm = normalizar_perfil_hardware(self._perfil_hw_local, proveedor="local")
                            tope_llamada = 270.0 if perfil_norm == "cpu_estandar" else 240.0
                        else:
                            tope_llamada = 60.0
                        limite_llamada = min(tope_llamada, max(1.0, plazo_fin_cand - self._reloj.monotonic()))
                        if modo_stream and cand.capacidades and cand.capacidades.transmision:
                            resp_final: RespuestaLLM | None = None
                            for ev in adaptador.transmitir(modelo_activo, pedido_efectivo, limite_llamada):
                                if isinstance(ev, Fragmento):
                                    emitio_fragmento = True
                                    yield ev
                                else:
                                    resp_final = ev
                            if resp_final is None:
                                raise RuntimeError("El proveedor terminó la transmisión sin respuesta final.")
                            resp = resp_final
                        else:
                            resp = adaptador.generar(modelo_activo, pedido_efectivo, limite_llamada)

                        if (pedido.esquema is not None and (resp.datos is None or resp.texto is not None)) or (
                            pedido.esquema is None and (resp.texto is None or resp.datos is not None)
                        ):
                            raise ValueError("SALIDA_INVALIDA_CONTRATO")

                        tokens_reales = resp.uso.entrada + resp.uso.salida
                        ajustar_tokens(tokens_reales)
                        lat_ms = max(resp.latencia_ms, int((self._reloj.monotonic() - t0_mono) * 1000))
                        costo = _costo_real_usd(resp.uso, cand.precios)
                        resp_final_ok = resp.model_copy(
                            update={
                                "nivel": cand.nivel,
                                "latencia_ms": lat_ms,
                                "intentos": len(intentos_fallidos) + 1,
                                "respaldo_de": destino_fallido_previo,
                                "costo_usd": costo,
                            }
                        )
                        self._circuito.registrar_exito(destino_llave)
                        self._sin_conexion.discard(cand.proveedor)
                        self._ultimo_error.pop(cand.proveedor, None)
                        log.info(
                            "IA: %s OK via %s/%s en %d ms (tok %d/%d)",
                            pedido.tarea.value,
                            cand.proveedor,
                            modelo_activo,
                            lat_ms,
                            resp.uso.entrada,
                            resp.uso.salida,
                        )
                        registrar_intento_telemetria(
                            self._repo_factory,
                            momento=self._reloj.ahora(),
                            trabajo_id=self._trabajo_id,
                            proveedor=cand.proveedor,
                            modelo=modelo_activo,
                            nivel=cand.nivel.value,
                            tarea=pedido.tarea.value,
                            seccion=pedido.etiqueta.value if pedido.etiqueta else None,
                            estado="ok",
                            intento=intento,
                            respaldo_de=destino_fallido_previo,
                            latencia_ms=lat_ms,
                            primer_token_ms=resp.primer_token_ms,
                            tokens_entrada=resp.uso.entrada,
                            tokens_salida=resp.uso.salida,
                            entrada_cacheada=resp.uso.entrada_cacheada,
                            busquedas=resp.uso.busquedas,
                            costo_usd=costo,
                        )
                        if destino_fallido_previo:
                            self._emitir_aviso_unico(
                                f"respaldo:{destino_fallido_previo}->{cand.proveedor}",
                                "respaldo_usado",
                                f"{destino_fallido_previo} falló — usando {cand.proveedor}.",
                            )
                        yield resp_final_ok
                        return
                except TurnoNoDisponible as turno_err:
                    log.warning(
                        "IA: %s/%s sin turno (%s): %s",
                        cand.proveedor,
                        modelo_activo,
                        pedido.tarea.value,
                        turno_err,
                    )
                    ultimo_motivo_respaldo = str(turno_err)
                    break
                except Exception as exc:
                    lat_err_ms = max(1, int((self._reloj.monotonic() - t0_mono) * 1000))
                    if str(exc) == "SALIDA_INVALIDA_CONTRATO":
                        from inversor.aplicacion.modelos_ia import ErrorLLM

                        err_llm = ErrorLLM(
                            tipo=TipoError.SALIDA_INVALIDA,
                            mensaje_publico="La respuesta del modelo no coincidió con el esquema esperado.",
                        )
                    else:
                        err_llm = adaptador.clasificar_error(exc)
                        lim_inf = adaptador.limites_informados(exc)
                        self._limitador.aplicar_limites_informados(
                            proveedor=cand.proveedor,
                            clave_huella=huella,
                            modelo=modelo_activo,
                            limites=lim_inf,
                        )

                    log.warning(
                        "IA: fallo %s/%s (%s, http=%s, tipo=%s, %d ms): %s",
                        cand.proveedor,
                        modelo_activo,
                        pedido.tarea.value,
                        err_llm.http_estado,
                        err_llm.tipo.value,
                        lat_err_ms,
                        err_llm.mensaje_publico,
                    )
                    self._ultimo_error[cand.proveedor] = err_llm.tipo
                    intentos_fallidos.append(
                        IntentoFallido(
                            proveedor=cand.proveedor,
                            modelo=modelo_activo,
                            intento=intento,
                            tipo=err_llm.tipo,
                            http_estado=err_llm.http_estado,
                            espera_s=err_llm.reintentar_en_s,
                        )
                    )
                    registrar_intento_telemetria(
                        self._repo_factory,
                        momento=self._reloj.ahora(),
                        trabajo_id=self._trabajo_id,
                        proveedor=cand.proveedor,
                        modelo=modelo_activo,
                        nivel=cand.nivel.value,
                        tarea=pedido.tarea.value,
                        seccion=pedido.etiqueta.value if pedido.etiqueta else None,
                        estado="error",
                        tipo_error=err_llm.tipo.value,
                        http_estado=err_llm.http_estado,
                        intento=intento,
                        respaldo_de=destino_fallido_previo,
                        latencia_ms=lat_err_ms,
                    )

                    if emitio_fragmento:
                        # Regla estricta §5: nunca mezclar texto parcial de dos modelos tras 1er fragmento
                        raise ErrorIA(
                            "Se interrumpió la respuesta parcial del modelo.",
                            codigo="sin_destino",
                            intentos=intentos_fallidos,
                        ) from exc

                    if err_llm.tipo == TipoError.RECHAZO:
                        raise ErrorIA(
                            err_llm.mensaje_publico,
                            codigo="rechazo",
                            intentos=intentos_fallidos,
                        )

                    if err_llm.tipo == TipoError.CLAVE:
                        self._claves_rechazadas.add(cand.proveedor)
                        self._emitir_aviso_unico(
                            f"clave:{cand.proveedor}",
                            "clave_rechazada",
                            f"La clave de {cand.proveedor} fue rechazada.",
                        )
                        ultimo_motivo_respaldo = err_llm.mensaje_publico
                        break

                    if err_llm.tipo == TipoError.CUOTA_AGOTADA:
                        hasta = err_llm.reinicio_cuota or self._reloj.ahora()
                        if hasta <= self._reloj.ahora():
                            from datetime import timedelta

                            hasta = self._reloj.ahora() + timedelta(seconds=self._config.cortacircuito.enfriamiento_s)
                        self._limitador.marcar_cuota_agotada(
                            proveedor=cand.proveedor,
                            clave_huella=huella,
                            modelo=modelo_activo,
                            hasta_utc=hasta,
                        )
                        self._emitir_aviso_unico(
                            f"cuota:{cand.proveedor}",
                            "cuota_agotada",
                            f"{cand.proveedor} agotó su cuota del día — usando respaldo.",
                        )
                        ultimo_motivo_respaldo = err_llm.mensaje_publico
                        break

                    if err_llm.tipo == TipoError.PEDIDO:
                        if _es_error_modelo_invalido(err_llm) and not recuperado_modelo_usado:
                            recuperado_modelo_usado = True
                            try:
                                disponibles = [m.id for m in adaptador.listar_modelos() if m.id != modelo_activo]
                            except Exception as exc_list:
                                log.warning(
                                    "IA: no pudo listar modelos de %s tras error de modelo: %s",
                                    cand.proveedor,
                                    exc_list,
                                )
                                disponibles = []
                            cfg_p_mem = self._config.proveedores.get(cand.proveedor)
                            nuevo_mod = elegir_modelo_disponible(
                                cand.proveedor,
                                None,
                                disponibles,
                                preferidos_con_precio=_preferidos_con_precio(cfg_p_mem),
                            )
                            if nuevo_mod and nuevo_mod != modelo_activo:
                                modelo_viejo = modelo_activo
                                log.warning(
                                    "Modelo %s no existe o venció en %s; reintentando con %s",
                                    modelo_viejo,
                                    cand.proveedor,
                                    nuevo_mod,
                                )
                                modelo_activo = nuevo_mod
                                destino_llave = f"{cand.proveedor}/{modelo_activo}"
                                if cfg_p_mem is not None:
                                    cfg_p_mem.modelo_principal = nuevo_mod
                                if self._on_modelo_actualizado is not None:
                                    try:
                                        self._on_modelo_actualizado(cand.proveedor, modelo_viejo, nuevo_mod)
                                    except Exception as exc_cb:
                                        log.warning("IA: no se pudo persistir el modelo actualizado: %s", exc_cb)
                                intento = max(0, intento - 1)
                                continue
                        ultimo_motivo_respaldo = err_llm.mensaje_publico
                        break

                    if err_llm.tipo == TipoError.SALIDA_INVALIDA:
                        if not reintento_esquema_usado:
                            reintento_esquema_usado = True
                            if "cortó por largo" in (err_llm.mensaje_publico or "").lower():
                                nuevo_max = min(65536, max(pedido_efectivo.max_tokens_salida * 2, 16384))
                                pedido_efectivo = pedido_efectivo.model_copy(update={"max_tokens_salida": nuevo_max})
                            continue
                        ultimo_motivo_respaldo = err_llm.mensaje_publico
                        break

                    if cand.proveedor == "local" and err_llm.tipo == TipoError.TRANSITORIO:
                        # Si ya había contestado, está prendido: el corte suele ser el runner reiniciándose.
                        if reintento_esquema_usado and not reintento_corte_local_usado:
                            reintento_corte_local_usado = True
                            self._reloj.dormir(reintentos_pol.base_s)
                            continue
                        self._sin_conexion.add("local")
                        ultimo_motivo_respaldo = err_llm.mensaje_publico
                        break

                    # LIMITE_RITMO, SOBRECARGA, TRANSITORIO
                    if err_llm.tipo in (TipoError.LIMITE_RITMO, TipoError.SOBRECARGA):
                        fallos_circuito_en_destino += 1
                        if self._circuito.registrar_fallo(destino_llave, self._reloj.monotonic()):
                            self._emitir_aviso_unico(
                                f"sat:{cand.proveedor}",
                                "proveedor_saturado",
                                f"{cand.proveedor} saturado — usando respaldo.",
                            )
                        if err_llm.tipo == TipoError.LIMITE_RITMO:
                            cuatro_29_seguidos += 1
                            if cuatro_29_seguidos >= 3:
                                ultimo_motivo_respaldo = err_llm.mensaje_publico
                                break
                        else:
                            cuatro_29_seguidos = 0

                    espera_s = calcular_espera_s(
                        intento=intento,
                        base_s=reintentos_pol.base_s,
                        tope_s=reintentos_pol.tope_s,
                        reintentar_en_s=err_llm.reintentar_en_s,
                        respetar_retry_after=reintentos_pol.respetar_retry_after,
                        rng=self._rng,
                    )
                    restante_luego = plazo_fin - self._reloj.monotonic()
                    if espera_s > reintentos_pol.max_espera_aceptada_s or espera_s >= restante_luego:
                        ultimo_motivo_respaldo = "Espera superior al máximo aceptado"
                        break
                    self._reloj.dormir(espera_s)

            if destino_fallido_previo is None:
                destino_fallido_previo = ultimo_motivo_respaldo and destino_llave or destino_llave

        msg_final = (
            f"Ningún proveedor de IA pudo completar el pedido ({ultimo_motivo_respaldo})."
            if ultimo_motivo_respaldo
            else "Ningún proveedor de IA pudo completar el pedido."
        )
        log.error("IA agotada (%s): %s", pedido.tarea.value, msg_final)
        raise ErrorIA(
            msg_final,
            codigo="sin_destino",
            intentos=intentos_fallidos,
        )

    def generar(self, pedido: PedidoLLM) -> RespuestaLLM:
        llave = clave_cache(pedido)
        if not pedido.sin_cache and pedido.tarea.value != "prueba":
            cached = self._cache.consultar(llave)
            if cached is not None:
                return cached

        def _correr() -> RespuestaLLM:
            final: RespuestaLLM | None = None
            for ev in self._ejecutar_en_candidatos(pedido, modo_stream=False):
                if isinstance(ev, RespuestaLLM):
                    final = ev
            assert final is not None
            if not pedido.sin_cache and pedido.tarea.value != "prueba":
                self._cache.guardar(llave, final)
            return final

        if pedido.sin_cache:
            return _correr()
        return self._cache.ejecutar_deduplicado(llave, _correr)

    def transmitir(self, pedido: PedidoLLM) -> Iterator[Fragmento | RespuestaLLM]:
        llave = clave_cache(pedido)
        if not pedido.sin_cache:
            cached = self._cache.consultar(llave)
            if cached is not None:
                yield cached
                return
        for ev in self._ejecutar_en_candidatos(pedido, modo_stream=True):
            if isinstance(ev, RespuestaLLM) and not pedido.sin_cache:
                self._cache.guardar(llave, ev)
            yield ev

    def estado(self) -> list[EstadoProveedor]:
        huellas, origenes = self._huellas_y_origenes()
        ahora_mono = self._reloj.monotonic()
        gasto = gasto_mes_actual_usd(self._repo_factory, self._reloj.ahora())
        resultado: list[EstadoProveedor] = []

        for pid in ("gemini", "claude", "openai", "openrouter", "local"):
            cfg_p = self._config.proveedores[pid]  # type: ignore[index]
            adaptador = self._proveedores.get(pid)  # type: ignore[arg-type]
            modelo_princ = cfg_p.modelo_principal
            modelo_cfg = buscar_modelo_config(cfg_p.modelos, modelo_princ)
            concurrencia_arr, esp_arr = valores_arranque_nivel(cfg_p.nivel)
            limites_cfg = (
                modelo_cfg.limites.get(cfg_p.nivel) if (modelo_cfg and modelo_cfg.limites) else None
            ) or Limites(concurrencia=concurrencia_arr, espaciado_min_s=esp_arr)
            precios_cfg = modelo_cfg.precios.get(cfg_p.nivel) if (modelo_cfg and modelo_cfg.precios) else None
            huella = huellas[pid] or "local"

            usados_hoy = 0
            if modelo_princ:
                usados_hoy, _ = self._limitador.consultar_cuota_diaria(
                    proveedor=pid,
                    clave_huella=huella,
                    modelo=modelo_princ,
                    reinicio=limites_cfg.reinicio_diario,
                )

            hasta: datetime | None = None
            estado_tipo: EstadoProveedorTipo
            if adaptador is None:
                estado_tipo = "no_instalado"
            elif not cfg_p.activo:
                estado_tipo = "desactivado"
            elif pid != "local" and huellas[pid] is None:
                estado_tipo = "sin_clave"
            elif pid in self._claves_rechazadas:
                estado_tipo = "clave_rechazada"
            elif pid in self._sin_conexion:
                estado_tipo = "sin_conexion"
            elif cfg_p.nivel == Nivel.PAGO and (precios_cfg is None or gasto >= self._config.tope_mensual_usd):
                estado_tipo = "sin_precio" if precios_cfg is None else "cuota_agotada"
            else:
                agotada_dt = (
                    self._limitador.esta_cuota_agotada(
                        proveedor=pid,
                        clave_huella=huella,
                        modelo=modelo_princ or "default",
                        rpd=limites_cfg.rpd,
                        reinicio=limites_cfg.reinicio_diario,
                    )
                    if modelo_princ
                    else None
                )
                destino_llave = f"{pid}/{modelo_princ}" if modelo_princ else pid
                cierre_mono = self._circuito.momento_cierre(destino_llave)
                if agotada_dt is not None:
                    estado_tipo = "cuota_agotada"
                    hasta = agotada_dt
                elif cierre_mono is not None and ahora_mono < cierre_mono:
                    estado_tipo = "saturado"
                    from datetime import timedelta

                    hasta = self._reloj.ahora() + timedelta(seconds=max(1, int(cierre_mono - ahora_mono)))
                else:
                    estado_tipo = "listo"

            resultado.append(
                EstadoProveedor(
                    proveedor=pid,  # type: ignore[arg-type]
                    activo=cfg_p.activo,
                    nivel=cfg_p.nivel,
                    estado=estado_tipo,
                    texto=_TEXTOS_ESTADO[estado_tipo],
                    hasta=hasta,
                    origen_clave=origenes[pid],  # type: ignore[arg-type]
                    modelo_principal=cfg_p.modelo_principal,
                    modelo_economico=cfg_p.modelo_economico,
                    limites_verificados=bool(modelo_cfg and limites_cfg.fuente is not None),
                    cuota_hoy_usados=usados_hoy,
                    cuota_hoy_limite=limites_cfg.rpd,
                    ultimo_error=self._ultimo_error.get(pid),  # type: ignore[arg-type]
                )
            )
        return resultado

    def estimar(self, pedidos: list[PedidoLLM]) -> Estimacion:
        costo_min = Decimal("0")
        costo_max = Decimal("0")
        falta_precio = False
        segs_min = 0
        avisos: list[str] = []
        elegidos: list[str] = []
        modelos_elegidos: list[str] = []

        for pedido in pedidos:
            cands, sin_busq = self._candidatos(pedido)
            if not cands:
                avisos.append(f"Sin proveedor disponible para {pedido.tarea.value}.")
                continue
            if sin_busq:
                avisos.append(f"{pedido.tarea.value} correrá sin búsqueda web.")
            cand = cands[0]
            if cand.proveedor not in elegidos:
                elegidos.append(str(cand.proveedor))
                modelos_elegidos.append(cand.modelo)
            if cand.nivel in (Nivel.GRATUITO, Nivel.LOCAL):
                esp = max(0.0, cand.limites.espaciado_min_s)
                segs_min += int(round(esp)) + 2
            elif cand.precios is not None:
                segs_min += 2
                est = (
                    Decimal(str(self._tokens_estimados(pedido)))
                    * (cand.precios.entrada_usd_por_millon + cand.precios.salida_usd_por_millon)
                    / Decimal("2000000")
                )
                costo_min += est
                costo_max += est * Decimal("1.5")
            else:
                falta_precio = True

        gasto = gasto_mes_actual_usd(self._repo_factory, self._reloj.ahora())
        entra_en_tope = None if falta_precio else (gasto + costo_max <= self._config.tope_mensual_usd)
        return Estimacion(
            pedidos=len(pedidos),
            costo_usd_min=costo_min.quantize(Decimal("0.0001")),
            costo_usd_max=None if falta_precio else costo_max.quantize(Decimal("0.0001")),
            segundos_min=segs_min,
            segundos_max=segs_min * 2 + 5,
            entra_en_tope=entra_en_tope,
            avisos=list(dict.fromkeys(avisos)),
            proveedores=elegidos,
            modelos=modelos_elegidos,
        )

    def probar(self, proveedor: str, generar: bool = False) -> ResultadoPrueba:
        pid: ProveedorId = proveedor  # type: ignore[assignment]
        adaptador = self._proveedores.get(pid)
        if adaptador is None:
            return ResultadoPrueba(
                proveedor=pid,
                ok=False,
                estado="no_instalado",
                aviso="El paquete del proveedor no está instalado.",
            )

        ahora = self._reloj.monotonic()
        with self._lock:
            prev = self._ultima_prueba.get(pid)
            if not generar and prev is not None and (ahora - prev[0]) < 10.0:
                return prev[1]

        try:
            res = adaptador.probar_conexion()
        except Exception as exc:
            err = adaptador.clasificar_error(exc)
            log.warning(
                "IA: fallo probar_conexion %s (%s, tipo=%s, http=%s): %s",
                pid,
                type(exc).__name__,
                err.tipo.value,
                err.http_estado,
                err.mensaje_publico,
            )
            if err.tipo == TipoError.CLAVE:
                self._claves_rechazadas.add(pid)
                estado_err: EstadoProveedorTipo = "clave_rechazada"
            elif pid == "local" and err.tipo == TipoError.TRANSITORIO:
                self._sin_conexion.add(pid)
                estado_err = "sin_conexion"
            elif err.tipo == TipoError.CUOTA_AGOTADA:
                estado_err = "cuota_agotada"
            else:
                estado_err = "limitado"
            return ResultadoPrueba(
                proveedor=pid,
                ok=False,
                estado=estado_err,
                aviso=err.mensaje_publico,
                genero=False,
            )
        if res.estado == "listo":
            self._claves_rechazadas.discard(pid)
            self._sin_conexion.discard(pid)
        elif res.estado == "clave_rechazada":
            self._claves_rechazadas.add(pid)

        cfg_p = self._config.proveedores[pid]
        disponibles = set(res.modelos_texto)
        faltan = [m for m in (cfg_p.modelo_principal, cfg_p.modelo_economico) if m and m not in disponibles]

        if not generar:
            res_final = res.model_copy(update={"faltan": faltan, "genero": False})
            log.info(
                "IA: probar_conexion %s -> ok=%s estado=%s modelos=%d",
                pid,
                res_final.ok,
                res_final.estado,
                len(res_final.modelos_texto),
            )
            with self._lock:
                self._ultima_prueba[pid] = (ahora, res_final)
            return res_final

        # "Probar generación" explícito con presupuesto acotado (256 tokens incluye razonamiento)
        from inversor.aplicacion.modelos_ia import Mensaje, TipoTarea

        modelo_configurado = cfg_p.modelo_economico or cfg_p.modelo_principal
        modelo_prueba = modelo_configurado or (res.modelos_texto[0] if res.modelos_texto else None)
        pref_precio = _preferidos_con_precio(cfg_p)
        aviso_actualizacion: str | None = None
        if modelo_prueba and res.modelos_texto and modelo_prueba not in disponibles:
            reemplazo = elegir_modelo_disponible(pid, None, list(res.modelos_texto), preferidos_con_precio=pref_precio)
            if reemplazo and reemplazo != modelo_prueba:
                anterior = modelo_prueba
                log.info(
                    "IA: modelo %s no figura disponible en %s; probando y actualizando a %s",
                    anterior,
                    pid,
                    reemplazo,
                )
                modelo_prueba = reemplazo
                cfg_p.modelo_principal = reemplazo
                if self._on_modelo_actualizado is not None:
                    try:
                        self._on_modelo_actualizado(pid, anterior, reemplazo)
                    except Exception as exc_cb:
                        log.warning("IA: no se pudo persistir actualización de modelo %s: %s", pid, exc_cb)
                aviso_actualizacion = f"Modelo actualizado automáticamente de {anterior} a {reemplazo}."

        if not modelo_prueba:
            log.warning("IA: probar_generacion %s sin modelo configurado ni disponible", pid)
            return res.model_copy(
                update={"ok": False, "aviso": "No hay modelo configurado ni disponible.", "genero": True}
            )
        pedido_prueba = PedidoLLM(
            tarea=TipoTarea.PRUEBA,
            mensajes=[Mensaje(rol="usuario", texto="Respondé únicamente: ok")],
            esfuerzo="bajo",
            max_tokens_salida=256,
            buscar=False,
            plazo_s=20.0,
            sin_cache=True,
        )
        t0 = self._reloj.monotonic()
        try:
            resp = adaptador.generar(modelo_prueba, pedido_prueba, 20.0)
            aviso_ok = "Generación de prueba correcta (consumió 1 pedido de cuota)."
            if aviso_actualizacion:
                aviso_ok = f"{aviso_ok} {aviso_actualizacion}"
            log.info(
                "IA: probar_generacion %s/%s -> ok (tokens=%d+%d)",
                pid,
                modelo_prueba,
                resp.uso.entrada,
                resp.uso.salida,
            )
            return ResultadoPrueba(
                proveedor=pid,
                ok=True,
                estado="listo",
                modelos_texto=res.modelos_texto,
                faltan=[m for m in faltan if m != modelo_prueba],
                aviso=aviso_ok,
                latencia_ms=max(1, int((self._reloj.monotonic() - t0) * 1000)),
                genero=True,
                uso=resp.uso,
            )
        except Exception as exc:
            err = adaptador.clasificar_error(exc)
            log.warning(
                "IA: fallo probar_generacion %s/%s (%s, tipo=%s, http=%s): %s",
                pid,
                modelo_prueba,
                type(exc).__name__,
                err.tipo.value,
                err.http_estado,
                err.mensaje_publico,
            )
            if _es_error_modelo_invalido(err) and res.modelos_texto:
                alternativos = [m for m in res.modelos_texto if m != modelo_prueba]
                reemplazo_vivo = elegir_modelo_disponible(pid, None, alternativos, preferidos_con_precio=pref_precio)
                if reemplazo_vivo:
                    try:
                        resp_alt = adaptador.generar(reemplazo_vivo, pedido_prueba, 20.0)
                        anterior_mod = modelo_prueba
                        cfg_p.modelo_principal = reemplazo_vivo
                        if self._on_modelo_actualizado is not None:
                            try:
                                self._on_modelo_actualizado(pid, anterior_mod, reemplazo_vivo)
                            except Exception as exc_cb:
                                log.warning("IA: no se pudo persistir modelo actualizado %s: %s", pid, exc_cb)
                        log.info(
                            "IA: probar_generacion recuperó %s: %s -> %s",
                            pid,
                            anterior_mod,
                            reemplazo_vivo,
                        )
                        return ResultadoPrueba(
                            proveedor=pid,
                            ok=True,
                            estado="listo",
                            modelos_texto=res.modelos_texto,
                            faltan=[],
                            aviso=(
                                f"El modelo {anterior_mod} ya no funciona; actualizamos automáticamente a "
                                f"{reemplazo_vivo} y la generación funcionó."
                            ),
                            latencia_ms=max(1, int((self._reloj.monotonic() - t0) * 1000)),
                            genero=True,
                            uso=resp_alt.uso,
                        )
                    except Exception as exc_alt:
                        err_alt = adaptador.clasificar_error(exc_alt)
                        log.warning(
                            "IA: también falló probar_generacion alternativo %s/%s (%s): %s",
                            pid,
                            reemplazo_vivo,
                            type(exc_alt).__name__,
                            err_alt.mensaje_publico,
                        )
            return ResultadoPrueba(
                proveedor=pid,
                ok=False,
                estado="clave_rechazada" if err.tipo == TipoError.CLAVE else "limitado",
                modelos_texto=res.modelos_texto,
                faltan=faltan,
                aviso=err.mensaje_publico,
                latencia_ms=max(1, int((self._reloj.monotonic() - t0) * 1000)),
                genero=True,
            )
