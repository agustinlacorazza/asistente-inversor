"""Fábrica de la aplicación FastAPI de Inversor (`03` §9, `16` §2)."""

from __future__ import annotations

import threading
from typing import Any, Callable, Literal

from fastapi import FastAPI

from inversor import __version__
from inversor.api.errores import registrar_manejadores
from inversor.api.rutas import (
    actualizaciones as rutas_actualizaciones,
)
from inversor.api.rutas import (
    analisis,
    cartera,
    costos,
    decidir,
    estaticos,
    ia,
    informes,
    mercado,
    observatorio,
    ordenes,
    planes,
    sesion,
    sistema,
    trabajos,
)
from inversor.api.seguridad import GestorSesion, MiddlewareSeguridad
from inversor.aplicacion.trabajos import GestorTrabajos
from inversor.nucleo.huella import huella_codigo
from inversor.nucleo.registro import asegurar_manejador_memoria, silenciar_bibliotecas


class EstadoApp:
    """Estado compartido del proceso servidor."""

    def __init__(
        self,
        *,
        puerto: int,
        gestor: GestorTrabajos,
        huella: str | None = None,
        modo: Literal["instalado", "desarrollo", "prueba"] = "desarrollo",
        apagar_cb: Callable[[], None] | None = None,
        ping_sse_s: float = 15.0,
        ocupado_cb: Callable[[], bool] | None = None,
        traer_al_frente_cb: Callable[[], None] | None = None,
        actualizaciones: Any | None = None,
    ) -> None:
        self.puerto = int(puerto)
        self.sesion = GestorSesion(self.puerto)
        self.gestor = gestor
        self.huella = huella or huella_codigo()
        self.modo = modo
        self.apagar_cb = apagar_cb
        self.ping_sse_s = ping_sse_s
        self.ocupado_cb = ocupado_cb
        self.traer_al_frente_cb = traer_al_frente_cb
        self.actualizaciones = actualizaciones
        self.accesos_viejos_cb: Callable[[], list[str]] | None = None
        self.quitar_accesos_viejos_cb: Callable[[list[str] | None], int] | None = None
        self._sse_cerrojo = threading.Lock()
        self._sse_activas = 0

    def intentar_abrir_sse(self, maximo: int) -> bool:
        with self._sse_cerrojo:
            if self._sse_activas >= maximo:
                return False
            self._sse_activas += 1
            return True

    def cerrar_sse(self) -> None:
        with self._sse_cerrojo:
            self._sse_activas = max(0, self._sse_activas - 1)


def crear_app(
    *,
    puerto: int = 8765,
    gestor: GestorTrabajos | None = None,
    huella: str | None = None,
    modo: Literal["instalado", "desarrollo", "prueba"] = "desarrollo",
    apagar_cb: Callable[[], None] | None = None,
    ping_sse_s: float = 15.0,
    ocupado_cb: Callable[[], bool] | None = None,
    traer_al_frente_cb: Callable[[], None] | None = None,
    abrir_repo: Callable[[], Any] | None = None,
    actualizaciones: Any | None = None,
) -> FastAPI:
    """Construye la aplicación FastAPI con OpenAPI estricto, rutas v1, compatibilidad y seguridad."""
    silenciar_bibliotecas()
    asegurar_manejador_memoria()
    from inversor.api import dependencias as deps

    if gestor is None:
        gestor = GestorTrabajos(abrir_repo or deps.abrir_repositorio)

    if actualizaciones is None:

        def _motivo_bloqueo() -> str | None:
            progreso = gestor.estado_progreso_legado()
            if progreso.get("corriendo") or (ocupado_cb is not None and ocupado_cb()):
                return "Hay un informe generándose"
            return None

        servicio_act = deps.crear_servicio_actualizaciones(
            modo=modo,
            bloqueo_fn=_motivo_bloqueo,
            apagar_cb=apagar_cb,
        )
    else:
        servicio_act = actualizaciones

    estado = EstadoApp(
        puerto=puerto,
        gestor=gestor,
        huella=huella,
        modo=modo,
        apagar_cb=apagar_cb,
        ping_sse_s=ping_sse_s,
        ocupado_cb=ocupado_cb,
        traer_al_frente_cb=traer_al_frente_cb,
        actualizaciones=servicio_act,
    )

    app = FastAPI(
        title="Inversor API",
        version=__version__,
        docs_url=None,
        redoc_url=None,
    )
    app.state.inversor = estado
    registrar_manejadores(app)

    for modulo in (
        sesion,
        informes,
        trabajos,
        analisis,
        decidir,
        planes,
        cartera,
        costos,
        mercado,
        ia,
        observatorio,
        ordenes,
        sistema,
        rutas_actualizaciones,
        estaticos,
    ):
        app.include_router(modulo.router)

    app.add_middleware(MiddlewareSeguridad, estado=estado)
    return app
