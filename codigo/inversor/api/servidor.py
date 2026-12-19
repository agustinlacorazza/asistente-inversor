"""Servidor local FastAPI sobre uvicorn (`127.0.0.1` únicamente)."""

from __future__ import annotations

import logging
import socket
import sys
import threading
import time
import webbrowser
from typing import Any

import uvicorn

from inversor.api import dependencias as deps
from inversor.api.app import crear_app
from inversor.aplicacion import planes as gestion_planes
from inversor.aplicacion.trabajos import ContextoTrabajo, GestorTrabajos
from inversor.nucleo.registro import configurar_registro

log = logging.getLogger("inversor")

PROGRESO: dict[str, Any] = {"corriendo": False, "mensajes": [], "error": None, "terminado": None}
_SERVIDOR_ACTIVO: Servidor | None = None


def _ejecutor_calculo_defecto(repo: Any, ctx: ContextoTrabajo, *, descargar: bool = True) -> dict[str, Any]:
    def avisar(tipo: str, paso: str, estado: str, **extra: Any) -> None:
        if tipo == "paso":
            ctx.paso(paso, estado, **extra)

    def anotar(texto: str) -> None:
        PROGRESO["mensajes"].append(texto)
        ctx.log(texto)

    PROGRESO.update(corriendo=True, mensajes=[], error=None, terminado=None)
    try:
        datos = deps.correr_mensual(
            repo,
            ia=False,
            actualizar_datos=descargar,
            log=anotar,
            guardar=True,
            avisar=avisar,
            cancelado=ctx.cancelado,
        )
        PROGRESO["terminado"] = deps.ahora_iso()
        return {"corrida_id": datos.get("corrida")}
    except Exception as exc:
        PROGRESO["error"] = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        PROGRESO["corriendo"] = False


def _ejecutor_planes_defecto(repo: Any, ctx: ContextoTrabajo) -> dict[str, Any]:
    ctx.paso("planes", "empieza")
    res = gestion_planes.generar_ahora(repo, log=ctx.log)
    ctx.paso("planes", "termina")
    return {"corrida_id": (res or {}).get("corrida")}


def _ejecutor_actualizar_defecto(repo: Any, ctx: ContextoTrabajo) -> dict[str, Any]:
    ctx.paso("descarga", "empieza")
    estado = deps.actualizar_fuentes_ahora(repo, log=ctx.log)
    repo.guardar_foto("fuentes", estado)
    repo.commit()
    ctx.paso("descarga", "termina")
    return {}


def _ejecutor_noticias_defecto(repo: Any, ctx: ContextoTrabajo) -> dict[str, Any]:
    trabajo = repo.leer_trabajo(ctx.trabajo_id) or {}
    opts = trabajo.get("opciones") or {}
    ctx.paso("descarga", "empieza")
    res = deps.ingestar_noticias_ahora(
        repo,
        fuente_id=opts.get("fuente"),
        completo=bool(opts.get("completo")),
        cancelar_cb=ctx.cancelado,
        progreso_cb=lambda paso, texto, avance=None, metricas=None: ctx.detalle(
            paso, texto, avance=avance, metricas=metricas
        ),
    )
    ctx.log(
        f"Noticias: {res['nuevos']} nuevos, {res['correcciones']} correcciones, "
        f"{res['duplicados']} duplicados ({res['fuentes_ok']}/{res['fuentes_procesadas']} fuentes)."
    )
    ctx.paso("descarga", "termina")
    return {}


def _ejecutor_ia_defecto(repo: Any, ctx: ContextoTrabajo) -> dict[str, Any]:
    corrida_id = getattr(ctx, "corrida_id", None)
    opts = getattr(ctx, "opts", {})
    if corrida_id is None:
        raise ValueError("Falta la corrida de referencia para el análisis con IA.")
    corrida = repo.leer_corrida(corrida_id)
    if not corrida:
        raise ValueError(f"No existe la corrida #{corrida_id}.")

    def avisar(tipo: str, paso: str, datos: dict[str, Any]) -> None:
        if tipo == "seccion_lista":
            if datos.get("motivo"):
                ctx.log(f"Sección {datos['seccion']} ({datos['estado']}): {datos['motivo']}")
            ctx.seccion_lista(datos["seccion"], datos["version"], datos["estado"])
        elif tipo == "propuesta_lista":
            ctx.propuesta_lista(int(datos["propuesta_id"]), str(datos["estado"]))
        elif tipo == "detalle" and datos.get("texto"):
            ctx.detalle(
                paso,
                str(datos["texto"]),
                avance=datos.get("avance"),
                metricas=datos.get("metricas"),
            )
        elif tipo == "ia_avance":
            ctx.ia_avance(
                str(datos.get("tarea") or paso),
                seccion=datos.get("seccion"),
                proveedor=str(datos.get("proveedor") or ""),
                modelo=str(datos.get("modelo") or ""),
                tokens_salida=int(datos.get("tokens_salida") or 0),
                palabras=int(datos.get("palabras") or 0),
                transcurrido_ms=int(datos.get("transcurrido_ms") or 0),
                extra=datos,
            )

    analisis = deps.correr_analisis_ia(
        repo,
        corrida_id,
        corrida,
        trabajo_id=ctx.trabajo_id,
        proveedor=opts.get("proveedor"),
        reutilizar_analistas=bool(opts.get("reutilizar_analistas")),
        forzar=bool(opts.get("forzar")),
        log=ctx.log,
        avisar=avisar,
        cancelado=ctx.cancelado,
    )
    return {"corrida_id": corrida_id, "analisis_version": analisis["version"]}


def iniciar_corrida(ia: bool = False, actualizar: bool = True, proveedor: str | None = None) -> bool:
    srv = _SERVIDOR_ACTIVO
    if srv is None:
        return False
    try:
        srv.gestor.lanzar(
            "informe_mensual",
            {"descargar": actualizar, "ia": (proveedor or "claude") if ia else None},
        )
        return True
    except Exception:
        return False


def iniciar_planes() -> bool:
    srv = _SERVIDOR_ACTIVO
    if srv is None:
        return False
    try:
        srv.gestor.lanzar("planes", {})
        return True
    except Exception:
        return False


def _ejecutor_consulta_ia_defecto(repo: Any, ctx: ContextoTrabajo) -> dict[str, Any]:
    return deps.ejecutar_consulta_ia_trabajo(repo, ctx)


def _ejecutor_estudio_defecto(repo: Any, ctx: ContextoTrabajo) -> dict[str, Any]:
    return deps.ejecutar_estudio_trabajo(repo, ctx)


def _ejecutor_lectura_defecto(repo: Any, ctx: ContextoTrabajo) -> dict[str, Any]:
    return deps.ejecutar_lectura_observatorio_trabajo(repo, ctx)


def _despachar_calculo(repo: Any, ctx: ContextoTrabajo) -> dict[str, Any]:
    trabajo = repo.leer_trabajo(ctx.trabajo_id) or {}
    opciones = trabajo.get("opciones") or {}
    return _ejecutor_calculo_defecto(repo, ctx, descargar=opciones.get("descargar", True) is not False)


class Servidor:
    """Instancia viva del servidor FastAPI/uvicorn con compatibilidad para `escritorio`."""

    def __init__(self, sock: socket.socket, *, modo: str = "desarrollo") -> None:
        self._socket = sock
        puerto = int(sock.getsockname()[1])
        self.server_address = ("127.0.0.1", puerto)
        self.direccion = f"http://127.0.0.1:{puerto}"
        self.gestor = GestorTrabajos(
            deps.abrir_repositorio,
            ejecutor_calculo=_despachar_calculo,
            ejecutor_planes=_ejecutor_planes_defecto,
            ejecutor_actualizar=_ejecutor_actualizar_defecto,
            ejecutor_noticias=_ejecutor_noticias_defecto,
            ejecutor_ia=_ejecutor_ia_defecto,
            ejecutor_consulta_ia=_ejecutor_consulta_ia_defecto,
            ejecutor_lectura=_ejecutor_lectura_defecto,
            ejecutor_estudio=_ejecutor_estudio_defecto,
        )
        self.app = crear_app(
            puerto=puerto,
            gestor=self.gestor,
            modo=modo,  # type: ignore[arg-type]
            apagar_cb=self.apagar,
            ocupado_cb=lambda: bool(PROGRESO.get("corriendo")),
        )
        self._estado = self.app.state.inversor
        self._config = uvicorn.Config(
            self.app,
            host="127.0.0.1",
            port=puerto,
            log_config=None,
            access_log=False,
            lifespan="off",
        )
        self._uvicorn = uvicorn.Server(self._config)
        self.hilo = threading.Thread(
            target=self._uvicorn.run,
            kwargs={"sockets": [self._socket]},
            daemon=True,
            name=f"inv-http-{puerto}",
        )
        self._apagado = False
        self._cerrojo_apagado = threading.Lock()

    @property
    def secreto_arranque(self) -> str:
        return self._estado.sesion.secreto_inicial

    @property
    def url_arranque(self) -> str:
        return f"{self.direccion}/#k={self.secreto_arranque}"

    @property
    def token_control(self) -> str:
        return self._estado.sesion.token_control

    @property
    def token(self) -> str:
        return self._estado.sesion.token_sesion

    @property
    def huella(self) -> str:
        return self._estado.huella

    @huella.setter
    def huella(self, valor: str) -> None:
        self._estado.huella = valor

    def definir_traer_al_frente(self, callback: Any) -> None:
        self._estado.traer_al_frente_cb = callback

    def arrancar(self) -> None:
        self.hilo.start()
        limite = time.monotonic() + 10.0
        while not self._uvicorn.started and self.hilo.is_alive():
            if time.monotonic() > limite:
                raise RuntimeError("El servidor FastAPI no arrancó a tiempo.")
            time.sleep(0.01)

    def apagar(self) -> None:
        """Se puede llamar desde cualquier hilo (idempotente)."""
        global _SERVIDOR_ACTIVO
        with self._cerrojo_apagado:
            if self._apagado:
                return
            self._apagado = True
        self._uvicorn.should_exit = True
        if threading.current_thread() is not self.hilo and self.hilo.is_alive():
            self.hilo.join(timeout=10)
        try:
            self._socket.close()
        except OSError:
            pass
        self.gestor.cerrar(esperar=True)
        if _SERVIDOR_ACTIVO is self:
            _SERVIDOR_ACTIVO = None

    def esperar(self) -> None:
        """Bloquea hasta que se apague; con tramos cortos para que Ctrl+C funcione en Windows."""
        while self.hilo.is_alive():
            self.hilo.join(0.5)


def servir(puerto: int = 8765, abrir_navegador: bool = True, *, modo: str = "desarrollo") -> Servidor:
    """Levanta el servidor FastAPI en un hilo aparte y lo devuelve. `puerto=0`: cualquiera libre."""
    global _SERVIDOR_ACTIVO
    configurar_registro(deps.carpeta_datos())
    repo = deps.abrir_repositorio()
    try:
        deps.migrar_comisiones_si_aplica(repo)
    finally:
        repo.cerrar()

    sock: socket.socket | None = None
    for candidato in range(puerto, puerto + 10) if puerto else (0,):
        prueba = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if sys.platform != "win32":
            prueba.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            prueba.bind(("127.0.0.1", candidato))
            prueba.listen(128)
            sock = prueba
            break
        except OSError:
            prueba.close()
            continue
    if sock is None:
        raise SystemExit("No hay un puerto libre.")

    srv = Servidor(sock, modo=modo)
    srv.arrancar()
    _SERVIDOR_ACTIVO = srv
    if abrir_navegador:
        threading.Timer(0.6, webbrowser.open, (srv.url_arranque,)).start()
    return srv
