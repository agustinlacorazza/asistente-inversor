"""Limitador por `(proveedor, huella_clave, modelo)`: RPM, TPM, cuota diaria, concurrencia y espaciado (`15` §6)."""

from __future__ import annotations

import threading
import time
from collections import deque
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Iterator
from zoneinfo import ZoneInfo

from inversor.aplicacion.modelos_ia import LimitesInformados, ReinicioDiario


class TurnoNoDisponible(RuntimeError):
    """El turno supera la espera máxima o la cuota diaria ya está agotada."""

    def __init__(self, motivo: str, *, agotada_hasta: datetime | None = None) -> None:
        super().__init__(motivo)
        self.agotada_hasta = agotada_hasta


class RelojSistema:
    def ahora(self) -> datetime:
        return datetime.now(timezone.utc)

    def monotonic(self) -> float:
        return time.monotonic()

    def dormir(self, segundos: float) -> None:
        if segundos > 0:
            time.sleep(segundos)


def clave_dia_reinicio(ahora: datetime, reinicio: ReinicioDiario | None) -> tuple[str, datetime]:
    """Devuelve `(dia_clave, proximo_reinicio_utc)` según `ReinicioDiario` o ventana UTC (`15` §6.1)."""
    if reinicio is None:
        dia = ahora.astimezone(timezone.utc).date()
        prox = datetime(dia.year, dia.month, dia.day, tzinfo=timezone.utc) + timedelta(days=1)
        return dia.isoformat(), prox

    zona = ZoneInfo(reinicio.zona)
    local = ahora.astimezone(zona)
    hh, mm = (int(p) for p in reinicio.hora.split(":"))
    corte_hoy = local.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if local < corte_hoy:
        dia_ciclo = (local.date() - timedelta(days=1)).isoformat()
        proximo = corte_hoy.astimezone(timezone.utc)
    else:
        dia_ciclo = local.date().isoformat()
        proximo = (corte_hoy + timedelta(days=1)).astimezone(timezone.utc)
    return dia_ciclo, proximo


class _CuboDestino:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.pedidos_60s: deque[float] = deque()
        self.tokens_60s: deque[list[Any]] = deque()
        self.ultimo_inicio_mono: float | None = None
        self.rpm_aprendido: int | None = None
        self.aviso_80_enviado_dia: str | None = None
        self.agotado_hasta_utc: datetime | None = None


class LimitadorIA:
    """Coordina límites RPM/TPM, concurrencia, espaciado y cuota diaria persistente."""

    def __init__(
        self,
        *,
        repo_factory: Callable[[], Any],
        reloj: Any | None = None,
        max_espera_turno_s: float = 90.0,
    ) -> None:
        self._repo_factory = repo_factory
        self._reloj = reloj or RelojSistema()
        self._max_espera_turno_s = float(max_espera_turno_s)
        self._cubos: dict[tuple[str, str, str], _CuboDestino] = {}
        self._semaforos: dict[tuple[str, int], threading.Semaphore] = {}
        self._meta_lock = threading.Lock()

    def _cubo(self, clave: tuple[str, str, str]) -> _CuboDestino:
        with self._meta_lock:
            cubo = self._cubos.get(clave)
            if cubo is None:
                cubo = _CuboDestino()
                self._cubos[clave] = cubo
            return cubo

    def _semaforo(self, proveedor: str, concurrencia: int) -> threading.Semaphore:
        llave = (proveedor, max(1, int(concurrencia)))
        with self._meta_lock:
            sem = self._semaforos.get(llave)
            if sem is None:
                sem = threading.Semaphore(llave[1])
                self._semaforos[llave] = sem
            return sem

    def consultar_cuota_diaria(
        self,
        *,
        proveedor: str,
        clave_huella: str,
        modelo: str,
        reinicio: ReinicioDiario | None = None,
    ) -> tuple[int, datetime]:
        dia, prox = clave_dia_reinicio(self._reloj.ahora(), reinicio)
        repo = self._repo_factory()
        try:
            usados, _ = repo.leer_cuota_ia(proveedor, clave_huella, modelo, dia)
        finally:
            repo.cerrar()
        return int(usados), prox

    def marcar_cuota_agotada(
        self,
        *,
        proveedor: str,
        clave_huella: str,
        modelo: str,
        hasta_utc: datetime,
    ) -> None:
        cubo = self._cubo((proveedor, clave_huella, modelo))
        with cubo.lock:
            cubo.agotado_hasta_utc = hasta_utc

    def esta_cuota_agotada(
        self,
        *,
        proveedor: str,
        clave_huella: str,
        modelo: str,
        rpd: int | None,
        reinicio: ReinicioDiario | None,
    ) -> datetime | None:
        cubo = self._cubo((proveedor, clave_huella, modelo))
        ahora = self._reloj.ahora()
        with cubo.lock:
            if cubo.agotado_hasta_utc and ahora < cubo.agotado_hasta_utc:
                return cubo.agotado_hasta_utc
            if cubo.agotado_hasta_utc and ahora >= cubo.agotado_hasta_utc:
                cubo.agotado_hasta_utc = None

        if rpd is not None and rpd > 0:
            usados, prox = self.consultar_cuota_diaria(
                proveedor=proveedor,
                clave_huella=clave_huella,
                modelo=modelo,
                reinicio=reinicio,
            )
            if usados >= rpd:
                return prox
        return None

    def aplicar_limites_informados(
        self,
        *,
        proveedor: str,
        clave_huella: str,
        modelo: str,
        limites: LimitesInformados | None,
    ) -> None:
        if limites is None:
            return
        cubo = self._cubo((proveedor, clave_huella, modelo))
        with cubo.lock:
            if limites.alcance == "dia" and limites.pedidos_restantes == 0 and limites.reinicio_pedidos:
                cubo.agotado_hasta_utc = limites.reinicio_pedidos
            if limites.alcance == "minuto" and limites.pedidos_restantes is not None and limites.pedidos_restantes == 0:
                cubo.rpm_aprendido = max(1, len(cubo.pedidos_60s))

    @contextmanager
    def adquirir(
        self,
        *,
        proveedor: str,
        clave_huella: str,
        modelo: str,
        rpm: int | None,
        tpm: int | None,
        rpd: int | None,
        concurrencia: int,
        espaciado_min_s: float,
        tokens_estimados: int,
        plazo_s: float,
        reinicio: ReinicioDiario | None = None,
        on_espera: Callable[[float], None] | None = None,
        on_alerta_80: Callable[[int, int], None] | None = None,
    ) -> Iterator[Callable[[int], None]]:
        agotada = self.esta_cuota_agotada(
            proveedor=proveedor,
            clave_huella=clave_huella,
            modelo=modelo,
            rpd=rpd,
            reinicio=reinicio,
        )
        if agotada is not None:
            raise TurnoNoDisponible("Cuota diaria agotada.", agotada_hasta=agotada)

        sem = self._semaforo(proveedor, concurrencia)
        tope_espera = min(float(plazo_s), self._max_espera_turno_s)
        if not sem.acquire(timeout=max(0.05, tope_espera)):
            raise TurnoNoDisponible("Sin lugar de concurrencia dentro del tiempo máximo.")

        cubo = self._cubo((proveedor, clave_huella, modelo))
        registro_tokens: list[Any] | None = None
        tokens_registrados = max(0, int(tokens_estimados))
        try:
            esperado_total = 0.0
            while True:
                with cubo.lock:
                    t_ahora = float(self._reloj.monotonic())
                    rpm_ef = rpm
                    if cubo.rpm_aprendido is not None:
                        rpm_ef = min(rpm_ef, cubo.rpm_aprendido) if rpm_ef else cubo.rpm_aprendido

                    while cubo.pedidos_60s and cubo.pedidos_60s[0] <= t_ahora - 60.0:
                        cubo.pedidos_60s.popleft()
                    while cubo.tokens_60s and cubo.tokens_60s[0][0] <= t_ahora - 60.0:
                        cubo.tokens_60s.popleft()

                    espera_necesaria = 0.0
                    if espaciado_min_s > 0 and cubo.ultimo_inicio_mono is not None:
                        delta_esp = (cubo.ultimo_inicio_mono + espaciado_min_s) - t_ahora
                        if delta_esp > espera_necesaria:
                            espera_necesaria = delta_esp

                    if rpm_ef is not None and rpm_ef > 0 and len(cubo.pedidos_60s) >= rpm_ef:
                        delta_rpm = (cubo.pedidos_60s[0] + 60.0) - t_ahora
                        if delta_rpm > espera_necesaria:
                            espera_necesaria = delta_rpm

                    if tpm is not None and tpm > 0 and tokens_registrados <= tpm:
                        usado_tok = sum(int(item[1]) for item in cubo.tokens_60s)
                        if usado_tok + tokens_registrados > tpm and cubo.tokens_60s:
                            delta_tpm = (cubo.tokens_60s[0][0] + 60.0) - t_ahora
                            if delta_tpm > espera_necesaria:
                                espera_necesaria = delta_tpm

                    if espera_necesaria <= 1e-9:
                        cubo.pedidos_60s.append(t_ahora)
                        cubo.ultimo_inicio_mono = t_ahora
                        registro_tokens = [t_ahora, tokens_registrados]
                        cubo.tokens_60s.append(registro_tokens)
                        break

                if esperado_total + espera_necesaria > tope_espera:
                    raise TurnoNoDisponible("La espera en el limitador supera el máximo permitido.")
                if on_espera is not None:
                    on_espera(espera_necesaria)
                self._reloj.dormir(espera_necesaria)
                esperado_total += espera_necesaria

            dia, _ = clave_dia_reinicio(self._reloj.ahora(), reinicio)
            repo = self._repo_factory()
            try:
                usados, _ = repo.sumar_cuota_ia(
                    proveedor,
                    clave_huella,
                    modelo,
                    dia,
                    pedidos=1,
                    tokens=tokens_registrados,
                )
            finally:
                repo.cerrar()

            if rpd is not None and rpd > 0 and on_alerta_80 is not None:
                if usados >= int(rpd * 0.8) and usados < rpd:
                    with cubo.lock:
                        if cubo.aviso_80_enviado_dia != dia:
                            cubo.aviso_80_enviado_dia = dia
                            on_alerta_80(max(0, rpd - usados), rpd)

            def _ajustar_tokens(reales: int) -> None:
                delta = int(reales) - tokens_registrados
                with cubo.lock:
                    if registro_tokens is not None:
                        registro_tokens[1] = max(0, int(reales))
                if delta != 0:
                    r2 = self._repo_factory()
                    try:
                        r2.sumar_cuota_ia(proveedor, clave_huella, modelo, dia, pedidos=0, tokens=delta)
                    finally:
                        r2.cerrar()

            yield _ajustar_tokens
        finally:
            sem.release()
