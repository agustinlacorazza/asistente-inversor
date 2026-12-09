"""Casos de uso de búsqueda, descarga, aplicación y notas de actualización (`10` §7)."""

from __future__ import annotations

import logging
import os
import re
import threading
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlparse

from inversor import __version__
from inversor.aplicacion.puertos import PuertoActualizaciones
from inversor.nucleo.errores import Conflicto, ErrorActualizacion, ErrorConfiguracion
from inversor.nucleo.fechas import ahora_utc

log = logging.getLogger("inversor")


class EstadoActualizacion(StrEnum):
    DESACTIVADA = "desactivada"
    AL_DIA = "al_dia"
    BUSCANDO = "buscando"
    DESCARGANDO = "descargando"
    LISTA = "lista"
    AL_CERRAR = "al_cerrar"
    ERROR = "error"


def ocultar_usuario_en_ruta(origen: str) -> str:
    """Reemplaza la ruta del perfil del usuario por `%USERPROFILE%` sin exponer su nombre (`16` §2.8)."""
    if not origen:
        return origen
    salida = str(origen)
    perfil = os.environ.get("USERPROFILE")
    if perfil and perfil in salida:
        salida = salida.replace(perfil, "%USERPROFILE%")
    salida = re.sub(r"([A-Za-z]:\\Users\\)[^\\/\s]+", r"\1%USERPROFILE%", salida, flags=re.IGNORECASE)
    return salida


def validar_origen_actualizacion(origen: str) -> str:
    """Solo acepta una ruta absoluta local o una dirección `https://`; nunca `http://` (`10` §7.1)."""
    limpio = (origen or "").strip()
    if not limpio:
        raise ErrorConfiguracion("El origen de actualizaciones no puede estar vacío.")
    esquema = urlparse(limpio).scheme.lower()
    if esquema == "http":
        raise ErrorConfiguracion(
            "No se permiten orígenes http:// para actualizaciones; usá una carpeta local o https://."
        )
    if esquema == "https":
        if not urlparse(limpio).netloc:
            raise ErrorConfiguracion("La URL https:// de actualizaciones no tiene servidor válido.")
        return limpio
    if esquema and len(esquema) > 1:
        raise ErrorConfiguracion(f"Esquema de origen no permitido para actualizaciones: {esquema}://")
    ruta = Path(limpio)
    if not ruta.is_absolute():
        raise ErrorConfiguracion("El origen local de actualizaciones debe ser una ruta absoluta.")
    return str(ruta)


def leer_secciones_novedades(ruta_novedades: Path) -> list[tuple[str, str]]:
    """Devuelve lista de `(version, cuerpo_markdown)` leída desde `NOVEDADES.md`."""
    if not ruta_novedades.is_file():
        return []
    contenido = ruta_novedades.read_text(encoding="utf-8")
    secciones: list[tuple[str, str]] = []
    ver_actual: str | None = None
    lineas: list[str] = []
    patron = re.compile(r"^##\s+([0-9]+\.[0-9]+\.[0-9]+(?:-[A-Za-z0-9.]+)?)\b")
    for linea in contenido.splitlines():
        m = patron.match(linea.strip())
        if m:
            if ver_actual is not None:
                secciones.append((ver_actual, "\n".join(lineas).strip()))
            ver_actual = m.group(1)
            lineas = [linea]
        elif ver_actual is not None:
            lineas.append(linea)
    if ver_actual is not None:
        secciones.append((ver_actual, "\n".join(lineas).strip()))
    return secciones


def notas_version_novedades(version_objetivo: str, ruta_novedades: Path | None) -> str | None:
    if ruta_novedades is None:
        return None
    for ver, texto in leer_secciones_novedades(ruta_novedades):
        if ver == version_objetivo:
            return texto
    return None


def registrar_actualizacion_si_corresponde(
    repo: Any,
    ruta_novedades: Path | None = None,
    *,
    marca_reinicio: Path | None = None,
    version_actual: str = __version__,
) -> str | None:
    """Registra `app.actualizada` una sola vez tras actualizar y devuelve notas si corresponde."""
    prefs = repo.leer_preferencias()
    version_previa = prefs.get("version_anterior")
    tiene_marca = bool(marca_reinicio and marca_reinicio.is_file())

    if version_previa is None:
        repo.guardar_preferencia("version_anterior", version_actual)
        if tiene_marca and marca_reinicio is not None:
            marca_reinicio.unlink(missing_ok=True)
        return None

    hubo_cambio = str(version_previa) != str(version_actual) or tiene_marca
    if not hubo_cambio:
        return None

    repo.guardar_preferencia("version_anterior", version_actual)
    repo.registrar_auditoria(
        "app.actualizada",
        str(version_actual),
        {"desde": str(version_previa), "hacia": str(version_actual)},
    )
    if marca_reinicio is not None:
        marca_reinicio.unlink(missing_ok=True)
    return notas_version_novedades(version_actual, ruta_novedades)


class ServicioActualizaciones:
    """Coordina búsqueda, descarga y aplicación segura de actualizaciones."""

    def __init__(
        self,
        *,
        modo: str,
        canal: str,
        origen_defecto: str,
        adaptador: PuertoActualizaciones | None,
        repo_factory: Callable[[], Any],
        ruta_novedades: Path | None = None,
        bloqueo_fn: Callable[[], str | None] | None = None,
        apagar_fn: Callable[[], None] | None = None,
        version_actual: str = __version__,
    ) -> None:
        self.modo = modo
        self.canal = canal
        self.version_actual = version_actual
        self._origen_defecto = origen_defecto
        self._adaptador = adaptador
        self._repo_factory = repo_factory
        self._ruta_novedades = ruta_novedades
        self._bloqueo_fn = bloqueo_fn or (lambda: None)
        self._apagar_fn = apagar_fn
        self._lock = threading.Lock()
        self._hilo: threading.Thread | None = None

        self._estado: EstadoActualizacion = (
            EstadoActualizacion.DESACTIVADA if modo == "desarrollo" else EstadoActualizacion.AL_DIA
        )
        self._ultima_busqueda: datetime | None = None
        self._disponible: str | None = None
        self._notas: str | None = None
        self._error: str | None = None
        self._info_pendiente: Any = None
        self._aplicar_al_cerrar_info: Any = None

    def _config_preferencias(self) -> tuple[str, bool]:
        repo = self._repo_factory()
        try:
            prefs = repo.leer_preferencias()
        finally:
            repo.cerrar()
        origen = str(prefs.get("actualizaciones_origen") or self._origen_defecto)
        automatica = bool(prefs.get("actualizaciones_automaticas", True))
        return origen, automatica

    def estado_actual(self) -> dict[str, Any]:
        origen, automatica = self._config_preferencias()
        bloqueo = self._bloqueo_fn()
        with self._lock:
            return {
                "modo": self.modo,
                "version": self.version_actual,
                "canal": self.canal,
                "origen": ocultar_usuario_en_ruta(origen),
                "automatica": automatica,
                "ultima_busqueda": self._ultima_busqueda,
                "disponible": self._disponible,
                "notas": self._notas,
                "estado": self._estado,
                "error": self._error,
                "bloqueo": bloqueo,
            }

    def buscar_en_hilo(self, *, origen: str | None = None, canal: str | None = None) -> None:
        if self.modo == "desarrollo":
            raise Conflicto("Las actualizaciones están desactivadas en modo desarrollo.")
        with self._lock:
            if self._estado in (EstadoActualizacion.BUSCANDO, EstadoActualizacion.DESCARGANDO):
                return
            self._estado = EstadoActualizacion.BUSCANDO
            self._error = None

        t = threading.Thread(
            target=self.buscar_sincrono,
            kwargs={"origen": origen, "canal": canal, "es_manual": True},
            daemon=True,
            name="inv-actualizaciones",
        )
        with self._lock:
            self._hilo = t
        t.start()

    def buscar_sincrono(
        self,
        *,
        origen: str | None = None,
        canal: str | None = None,
        es_manual: bool = False,
    ) -> dict[str, Any]:
        if self.modo == "desarrollo":
            raise Conflicto("Las actualizaciones están desactivadas en modo desarrollo.")
        if self._adaptador is None:
            raise ErrorActualizacion("No hay adaptador de actualizaciones configurado.")

        origen_efectivo = origen or self._config_preferencias()[0]
        origen_validado = validar_origen_actualizacion(origen_efectivo)
        canal_efectivo = canal or self.canal

        try:
            with self._lock:
                self._estado = EstadoActualizacion.BUSCANDO
                self._error = None

            hallazgo = self._adaptador.buscar(origen_validado, canal=canal_efectivo)
            ahora = ahora_utc()
            if not hallazgo:
                with self._lock:
                    self._ultima_busqueda = ahora
                    self._disponible = None
                    self._notas = None
                    self._info_pendiente = None
                    if self._estado != EstadoActualizacion.AL_CERRAR:
                        self._estado = EstadoActualizacion.AL_DIA
                return self.estado_actual()

            version_nueva = str(hallazgo["version"])
            notas = str(hallazgo.get("notas") or "") or notas_version_novedades(version_nueva, self._ruta_novedades)
            info_cruda = hallazgo["info"]

            with self._lock:
                self._ultima_busqueda = ahora
                self._disponible = version_nueva
                self._notas = notas or None
                self._estado = EstadoActualizacion.DESCARGANDO

            self._adaptador.descargar(origen_validado, info_cruda, canal=canal_efectivo)

            with self._lock:
                self._info_pendiente = info_cruda
                self._estado = EstadoActualizacion.LISTA
        except Exception as exc:
            log.warning("Error al buscar/descargar actualización (%s): %s", type(exc).__name__, exc)
            with self._lock:
                self._ultima_busqueda = ahora_utc()
                self._estado = EstadoActualizacion.ERROR
                if es_manual:
                    self._error = f"No se pudo buscar actualizaciones: {exc}"
                else:
                    self._error = "No se pudo comprobar si hay actualizaciones."
        return self.estado_actual()

    def _crear_respaldo_verificado(self, version_destino: str) -> str:
        repo = self._repo_factory()
        try:
            ruta_respaldo = repo.respaldo_para_actualizacion(version_destino)
            nombre = ruta_respaldo.name if ruta_respaldo else f"antes-de-actualizar-a-{version_destino}"
            repo.registrar_auditoria("actualizacion.respaldo", nombre, {"version": version_destino})
            return nombre
        finally:
            repo.cerrar()

    def aplicar(self, momento: str, *, reiniciar_en_segundo_plano: bool = True) -> dict[str, Any]:
        if momento not in ("ahora", "al_cerrar"):
            raise ValueError("momento debe ser 'ahora' o 'al_cerrar'.")
        bloqueo = self._bloqueo_fn()
        if bloqueo:
            raise Conflicto(bloqueo)

        with self._lock:
            info_cruda = self._info_pendiente
            version_nueva = self._disponible
        if info_cruda is None or not version_nueva:
            raise Conflicto("No hay ninguna actualización descargada lista para aplicar.")
        if self._adaptador is None:
            raise ErrorActualizacion("No hay adaptador de actualizaciones configurado.")

        self._crear_respaldo_verificado(version_nueva)

        if momento == "al_cerrar":
            with self._lock:
                self._aplicar_al_cerrar_info = info_cruda
                self._estado = EstadoActualizacion.AL_CERRAR
            return self.estado_actual()

        def _ejecutar_reinicio() -> None:
            if self._apagar_fn is not None:
                self._apagar_fn()
            self._adaptador.aplicar_y_reiniciar(info_cruda)  # type: ignore[union-attr]

        if reiniciar_en_segundo_plano:
            threading.Thread(target=_ejecutar_reinicio, daemon=True, name="inv-aplicar-act").start()
        else:
            _ejecutar_reinicio()
        return self.estado_actual()

    def aplicar_pendiente_al_cerrar_si_existe(self) -> bool:
        """Llamado al apagar la app si la persona eligió 'Después'."""
        with self._lock:
            info = self._aplicar_al_cerrar_info
            self._aplicar_al_cerrar_info = None
        if info is None or self._adaptador is None:
            return False
        self._adaptador.aplicar_al_cerrar(info)
        return True
