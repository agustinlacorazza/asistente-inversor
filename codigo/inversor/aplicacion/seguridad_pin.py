"""PIN de aplicación (`scrypt`), bloqueo en `contadores_seguridad` y migración de `ia.bin` (`09` §7.2-§7.3)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import math
import os
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

from inversor.nucleo.errores import Conflicto, ErrorConfiguracion, ErrorInversor
from inversor.nucleo.fechas import ahora_utc


def _parsear_utc(texto: str) -> datetime:
    dt = datetime.fromisoformat(str(texto).replace("Z", "+00:00"))
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


_SCRYPT_N = 2**15
_SCRYPT_R = 8
_SCRYPT_P = 1
_SCRYPT_MAXMEM = 64 * 1024 * 1024
_UMBRAL_FALLOS = 5
_ESPERA_INICIAL_S = 30
_ESPERA_MAX_S = 900  # 15 minutos
_CLAVE_PIN = "app_pin"
_CLAVE_BOVEDA = "boveda_vieja"


class PinIncorrecto(ErrorInversor):
    """El PIN o las respuestas de recuperación no coinciden."""


class DemasiadosIntentosSeguridad(ErrorInversor):
    """Demasiados intentos fallidos consecutivos; hay que esperar."""

    def __init__(self, mensaje: str, *, reintentar_en_s: int) -> None:
        super().__init__(mensaje)
        self.reintentar_en_s = int(reintentar_en_s)


class BovedaNoLegible(ErrorInversor):
    """Windows ya no puede abrir `ia.bin` con DPAPI (`16` S-05)."""


def cifrar_pin_scrypt(pin: str) -> str:
    sal = os.urandom(16)
    derivada = hashlib.scrypt(
        pin.encode("utf-8"),
        salt=sal,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        dklen=32,
        maxmem=_SCRYPT_MAXMEM,
    )
    return f"scrypt${base64.b64encode(sal).decode('ascii')}${base64.b64encode(derivada).decode('ascii')}"


def verificar_pin_scrypt(pin: str, guardado: str) -> bool:
    try:
        algoritmo, sal_b64, digest_b64 = guardado.split("$", 2)
        if algoritmo != "scrypt":
            return False
        sal = base64.b64decode(sal_b64.encode("ascii"))
        esperado = base64.b64decode(digest_b64.encode("ascii"))
    except Exception:
        return False
    derivada = hashlib.scrypt(
        pin.encode("utf-8"),
        salt=sal,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        dklen=len(esperado),
        maxmem=_SCRYPT_MAXMEM,
    )
    return hmac.compare_digest(derivada, esperado)


def _espera_para_fallos(intentos_fallidos: int) -> int:
    if intentos_fallidos < _UMBRAL_FALLOS:
        return 0
    exponente = intentos_fallidos - _UMBRAL_FALLOS
    return min(_ESPERA_MAX_S, _ESPERA_INICIAL_S * (2**exponente))


def _asegurar_no_bloqueado(repo: Any, clave: str, ahora: datetime) -> dict[str, Any]:
    cont = repo.leer_contador_seguridad(clave)
    bloqueado_raw = cont.get("bloqueado_hasta")
    if bloqueado_raw:
        hasta = _parsear_utc(bloqueado_raw)
        restante = (hasta - ahora).total_seconds()
        if restante > 0:
            espera_s = max(1, math.ceil(restante))
            raise DemasiadosIntentosSeguridad(
                f"Demasiados intentos fallidos. Esperá {espera_s} s para volver a intentar.",
                reintentar_en_s=espera_s,
            )
    return cont


def _registrar_fallo(repo: Any, clave: str, ahora: datetime) -> None:
    cont = repo.leer_contador_seguridad(clave)
    nuevos = int(cont.get("intentos_fallidos", 0)) + 1
    espera_s = _espera_para_fallos(nuevos)
    hasta_iso = (ahora + timedelta(seconds=espera_s)).strftime("%Y-%m-%dT%H:%M:%SZ") if espera_s > 0 else None
    repo.guardar_contador_seguridad(
        clave,
        intentos_fallidos=nuevos,
        bloqueado_hasta=hasta_iso,
        actualizado=ahora.strftime("%Y-%m-%dT%H:%M:%SZ"),
    )
    if espera_s > 0:
        raise DemasiadosIntentosSeguridad(
            f"Demasiados intentos fallidos. Esperá {espera_s} s para volver a intentar.",
            reintentar_en_s=espera_s,
        )


def _reiniciar_contador(repo: Any, clave: str, ahora: datetime) -> None:
    repo.guardar_contador_seguridad(
        clave,
        intentos_fallidos=0,
        bloqueado_hasta=None,
        actualizado=ahora.strftime("%Y-%m-%dT%H:%M:%SZ"),
    )


class ServicioPIN:
    """Gestión de PIN de aplicación (`app.pin`) con `scrypt` y bloqueos en `contadores_seguridad`."""

    def __init__(
        self,
        *,
        almacen: Any,
        repo_factory: Callable[[], Any],
        ahora_fn: Callable[[], datetime] = ahora_utc,
    ) -> None:
        self._almacen = almacen
        self._repo_factory = repo_factory
        self._ahora_fn = ahora_fn

    def configurado(self) -> bool:
        return self._almacen.leer_pin_hash() is not None

    def estado(self) -> dict[str, Any]:
        repo = self._repo_factory()
        try:
            cont = repo.leer_contador_seguridad(_CLAVE_PIN)
        finally:
            repo.cerrar()
        bloqueado = None
        if cont.get("bloqueado_hasta"):
            hasta = _parsear_utc(cont["bloqueado_hasta"])
            if hasta > self._ahora_fn():
                bloqueado = hasta
        return {"configurado": self.configurado(), "bloqueado_hasta": bloqueado}

    def verificar_pin(self, pin: str) -> bool:
        guardado = self._almacen.leer_pin_hash()
        if not guardado:
            raise ErrorConfiguracion("No hay ningún PIN configurado.")
        ahora = self._ahora_fn()
        repo = self._repo_factory()
        try:
            _asegurar_no_bloqueado(repo, _CLAVE_PIN, ahora)
            if not verificar_pin_scrypt(pin, guardado):
                _registrar_fallo(repo, _CLAVE_PIN, ahora)
                raise PinIncorrecto("El PIN ingresado es incorrecto.")
            _reiniciar_contador(repo, _CLAVE_PIN, ahora)
            return True
        finally:
            repo.cerrar()

    def definir_pin(self, pin_actual: str | None, pin_nuevo: str) -> None:
        limpio = pin_nuevo if isinstance(pin_nuevo, str) else ""
        if not (6 <= len(limpio) <= 64):
            raise ErrorConfiguracion("El PIN debe tener entre 6 y 64 caracteres.")
        guardado = self._almacen.leer_pin_hash()
        if guardado is not None:
            if not pin_actual:
                raise PinIncorrecto("Ingresá tu PIN actual para cambiarlo.")
            self.verificar_pin(pin_actual)
        self._almacen.guardar_pin_hash(cifrar_pin_scrypt(limpio))
        repo = self._repo_factory()
        try:
            repo.registrar_auditoria("seguridad.pin_configurado", "app.pin", {"cambio": guardado is not None})
        finally:
            repo.cerrar()

    def olvido_pin(self, confirmacion: str) -> None:
        if confirmacion != "BORRAR":
            raise ErrorConfiguracion("Para restablecer el PIN debés confirmar escribiendo BORRAR.")
        self._almacen.borrar_pin_y_broker()
        repo = self._repo_factory()
        try:
            _reiniciar_contador(repo, _CLAVE_PIN, self._ahora_fn())
            repo.registrar_auditoria("seguridad.pin_olvidado", "app.pin", {"claves_broker_borradas": True})
        finally:
            repo.cerrar()


class MigradorBovedaVieja:
    """Migra claves de `secretos/ia.bin` al Administrador de Windows sin modificar `ia.bin` (`16` S-04, S-05)."""

    def __init__(
        self,
        *,
        boveda: Any,
        almacen: Any,
        repo_factory: Callable[[], Any],
        ahora_fn: Callable[[], datetime] = ahora_utc,
    ) -> None:
        self._boveda = boveda
        self._almacen = almacen
        self._repo_factory = repo_factory
        self._ahora_fn = ahora_fn

    def estado_boveda(self) -> str:
        if not self._boveda.existe():
            repo = self._repo_factory()
            try:
                migrada = repo.listar_auditoria(limite=50)
                if any(f["accion"] == "ia.boveda_migrada" for f in migrada):
                    return "migrada"
            finally:
                repo.cerrar()
            return "no_hay"
        return "pendiente"

    def preguntas(self) -> list[str]:
        if not self._boveda.existe():
            raise ErrorConfiguracion("No existe una bóveda anterior para migrar.")
        try:
            return list(self._boveda.preguntas())
        except Exception as exc:
            raise BovedaNoLegible(
                "Windows ya no puede descifrar el archivo de claves anterior "
                "(posiblemente cambió la sesión de usuario). Podés borrarlo y volver a cargar las claves."
            ) from exc

    def migrar(self, *, pin: str | None = None, respuestas: tuple[str, str] | None = None) -> dict[str, Any]:
        if not self._boveda.existe():
            raise ErrorConfiguracion("No existe ninguna bóveda anterior para migrar.")
        if bool(pin) == bool(respuestas):
            raise ErrorConfiguracion("Indicá el PIN anterior o las dos respuestas de recuperación (no ambos).")

        # S-05: comprobar primero legibilidad DPAPI de las preguntas SIN incrementar fallos si no abre
        self.preguntas()

        ahora = self._ahora_fn()
        repo = self._repo_factory()
        try:
            _asegurar_no_bloqueado(repo, _CLAVE_BOVEDA, ahora)
            try:
                if pin:
                    secretos = self._boveda.desbloquear(pin)
                else:
                    secretos = self._boveda.descifrar_con_respuestas_sin_escribir(list(respuestas or ()))
            except Exception as exc:
                _registrar_fallo(repo, _CLAVE_BOVEDA, ahora)
                raise PinIncorrecto("Las credenciales anteriores no coinciden.") from exc

            _reiniciar_contador(repo, _CLAVE_BOVEDA, ahora)
        finally:
            repo.cerrar()

        escritas: list[str] = []
        try:
            for prov, valor in secretos.items():
                if not isinstance(valor, str) or not valor:
                    continue
                if prov not in ("gemini", "claude", "openai", "openrouter"):
                    continue
                self._almacen.guardar_clave_ia(prov, valor)
                relectura = self._almacen.leer_clave_ia(prov)
                if relectura != valor:
                    raise Conflicto(f"No coincidió la verificación de lectura al migrar la clave de {prov}.")
                escritas.append(prov)
        except Exception as exc:
            for prov in escritas:
                self._almacen.borrar_clave_ia(prov)
            raise Conflicto(f"Se revirtió la migración por error al verificar en Windows: {exc}") from exc

        repo2 = self._repo_factory()
        try:
            repo2.registrar_auditoria("ia.boveda_migrada", "ia.bin", {"proveedores": sorted(escritas)})
        finally:
            repo2.cerrar()

        return {"migradas": sorted(escritas), "falta_confirmar_borrado": True}

    def borrar_boveda(self, confirmacion: str) -> None:
        if confirmacion != "BORRAR":
            raise ErrorConfiguracion("Para borrar la bóveda anterior confirmá escribiendo BORRAR.")
        self._boveda.borrar()
        repo = self._repo_factory()
        try:
            repo.registrar_auditoria("ia.boveda_borrada", "ia.bin", {})
        finally:
            repo.cerrar()
