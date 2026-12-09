"""Aplicación de escritorio: ventana nativa WebView2, instancia única y modos de ejecución (`10` §8-§15)."""

from __future__ import annotations

import argparse
import ctypes
import io
import logging
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Callable

from inversor import __version__
from inversor.api import dependencias as deps
from inversor.api import servidor
from inversor.escritorio import instancia, modo, modo_seguro, ventana
from inversor.nucleo import rutas
from inversor.nucleo.huella import huella_codigo
from inversor.nucleo.registro import configurar_registro

log = logging.getLogger("inversor")
PUERTO = 8765
GUION = Path(__file__).with_name("acceso_directo.ps1")
AVISOS = {
    "ocupado": "Hay un informe generándose con la versión anterior. Inversor se va a actualizar cuando termine.",
    "no_sabe": "Quedó abierto Inversor en una versión anterior que no se puede cerrar sola.\n\n"
    "Cierra todas sus ventanas (y la consola, si lo abriste desde una), espera unos segundos y "
    "vuelve a abrirlo.",
}
ACCESOS = (
    ("Inversor", "inversor.ico", False),
    ("Inversor · Generar informe", "generar.ico", True),
)


def huella_actual(modo_app: str) -> str:
    """Huella comparable para decidir reemplazo en caliente (`huella_codigo` en desarrollo, `__version__` instalado)."""
    return huella_codigo() if modo_app == "desarrollo" else __version__


def _esperar_cierre_anterior(puerto: int, timeout_s: float) -> bool:
    limite = time.monotonic() + max(0.0, timeout_s)
    while time.monotonic() < limite:
        if instancia.salud(puerto) is None:
            return True
        time.sleep(0.05)
    return instancia.salud(puerto) is None


def _esperar_reemplazo_ocupado(puerto: int, token_control: str | None, plazo_ocupado: float) -> str:
    limite = time.monotonic() + max(0.0, plazo_ocupado)
    while time.monotonic() < limite:
        restante = limite - time.monotonic()
        time.sleep(min(0.25, max(0.01, restante)))
        if instancia.salud(puerto) is None:
            return "cerrando"
        estado = instancia.pedir_cierre(puerto, token_control)
        if estado == "cerrando":
            return "cerrando"
    return "ocupado"


def abrir(
    generar: bool = False,
    ejecutar_ui: Callable[[str], Any] | None = None,
    puerto: int | None = None,
    plazo: float = 20.0,
    plazo_ocupado: float = 900.0,
    aviso: Callable[[str], None] | None = None,
    sin_ventana: bool = False,
    esperar_cierre: bool = False,
    modo_app: str | None = None,
    rutas_app: rutas.Rutas | None = None,
) -> None:
    """Abre la aplicación respetando instancia única por carpeta `datos`."""
    inicio_t0 = time.perf_counter()
    modo_detectado = modo_app or modo.detectar()
    rutas_resueltas = rutas_app or rutas.resolver_rutas(modo_detectado)
    rutas_resueltas.local.mkdir(parents=True, exist_ok=True)
    rutas_resueltas.datos.mkdir(parents=True, exist_ok=True)
    rutas_resueltas.registro.mkdir(parents=True, exist_ok=True)

    avisador = aviso or avisar
    puerto_base = PUERTO if puerto is None else puerto
    destino = puerto_base
    huella_local = huella_actual(modo_detectado)
    mutex = instancia.MutexInstancia(rutas_resueltas.huella_datos, carpeta_local=rutas_resueltas.local)
    limite = time.monotonic() + plazo

    while True:
        activo = instancia.instancia_activa(rutas_resueltas.local, puerto_base)
        if activo is not None:
            puerto_activo, token_ctrl, huella_remota = activo
            desactualizado = huella_remota != huella_local
            cierre = instancia.pedir_cierre(puerto_activo, token_ctrl) if desactualizado else "al_dia"

            if cierre == "ocupado":
                avisador(AVISOS["ocupado"])
                if plazo_ocupado > 0:
                    cierre = _esperar_reemplazo_ocupado(puerto_activo, token_ctrl, plazo_ocupado)

            if cierre == "cerrando":
                log.info("Se reemplaza el Inversor anterior del puerto %s.", puerto_activo)
                _esperar_cierre_anterior(puerto_activo, min(plazo, 10.0))
                destino = puerto_activo
            elif cierre is not None:
                try:
                    url_ventana = instancia.avisar_mostrar(puerto_activo, generar, token_ctrl)
                except (OSError, ValueError, KeyError):
                    log.warning("El programa abierto no respondió; se vuelve a intentar.")
                else:
                    if ejecutar_ui is not None:
                        ejecutar_ui(url_ventana)
                    if cierre in AVISOS and cierre != "ocupado":
                        avisador(AVISOS[cierre])
                    return
        elif mutex.tomar():
            break

        if time.monotonic() > limite:
            raise RuntimeError("Inversor ya se está abriendo y no responde. Reinicia la computadora.")
        time.sleep(0.2)

    try:
        _atender(
            generar=generar,
            ejecutar_ui=ejecutar_ui,
            puerto=destino,
            sin_ventana=sin_ventana,
            esperar_cierre=esperar_cierre,
            modo_app=modo_detectado,
            rutas_app=rutas_resueltas,
            huella_local=huella_local,
            inicio_t0=inicio_t0,
        )
    finally:
        mutex.soltar()


def _atender(
    *,
    generar: bool,
    ejecutar_ui: Callable[[str], Any] | None,
    puerto: int,
    sin_ventana: bool,
    esperar_cierre: bool,
    modo_app: str,
    rutas_app: rutas.Rutas,
    huella_local: str,
    inicio_t0: float,
) -> None:
    configurar_registro(rutas_app.datos)
    deps.verificar_base()
    en_modo_seguro = modo_seguro.registrar_intento_arranque(rutas_app.local)
    activo = servidor.servir(puerto, abrir_navegador=False, modo=modo_app)
    activo.huella = huella_local
    try:
        instancia.escribir_instancia(
            rutas_app.local,
            puerto=activo.server_address[1],
            token_control=activo.token_control,
            huella_datos=rutas_app.huella_datos,
            huella=huella_local,
        )
        log.info("Abierto en %s (modo=%s)", activo.direccion, modo_app)
        if generar:
            servidor.iniciar_corrida(False, True)

        if ejecutar_ui is not None:
            ejecutar_ui(activo.url_arranque)
            if esperar_cierre:
                activo.esperar()
        elif sin_ventana:
            modo_seguro.marcar_ventana_mostrada(rutas_app.local)
            arranque_ms = int((time.perf_counter() - inicio_t0) * 1000)
            log.info("Inversor --sin-ventana listo arranque_ms=%d puerto=%d", arranque_ms, activo.server_address[1])
            activo.esperar()
        else:
            ventana.ejecutar_ventana(
                rutas_app=rutas_app,
                servidor_activo=activo,
                modo_seguro=en_modo_seguro,
                inicio_t0=inicio_t0,
                on_mostrada=lambda: modo_seguro.marcar_ventana_mostrada(rutas_app.local),
            )
    finally:
        instancia.archivo_instancia(rutas_app.local).unlink(missing_ok=True)
        activo.apagar()
        log.info("Cerrado.")


class _AlRegistro(io.TextIOBase):
    """Sin consola no hay stdout ni stderr: lo que se imprima va al registro."""

    def __init__(self, nivel: int) -> None:
        self.nivel = nivel

    def writable(self) -> bool:
        return True

    def write(self, texto: str) -> int:
        if texto.strip():
            log.log(self.nivel, texto.rstrip())
        return len(texto)


def preparar_registro(rutas_app: rutas.Rutas | None = None) -> Path:
    rutas_resueltas = rutas_app or rutas.resolver_rutas(modo.detectar())
    modo_seguro.habilitar_faulthandler(rutas_resueltas.registro)
    archivo = configurar_registro(rutas_resueltas.datos)
    if sys.stdout is None:
        sys.stdout = _AlRegistro(logging.INFO)
    if sys.stderr is None:
        logging.raiseExceptions = False
        sys.stderr = _AlRegistro(logging.ERROR)
    return archivo


def _cuadro(mensaje: str, icono: int) -> None:
    if os.name == "nt":
        u32 = ctypes.WinDLL("user32", use_last_error=True)
        u32.MessageBoxW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint]
        u32.MessageBoxW.restype = ctypes.c_int
        u32.MessageBoxW(None, mensaje, "Inversor", icono)
    else:
        print(mensaje, file=sys.stderr)


def avisar_error(mensaje: str) -> None:
    _cuadro(mensaje, 0x10)


def avisar(mensaje: str) -> None:
    _cuadro(mensaje, 0x40)


def python_sin_consola(
    raiz: Path, which: Callable[[str], str | None] = shutil.which, ejecutable: str = sys.executable
) -> str:
    """El pythonw del entorno del proyecto; si no, el lanzador de Windows; si no, el de quien instala."""
    propio = Path(raiz) / ".venv" / "Scripts" / "pythonw.exe"
    if propio.is_file():
        return str(propio)
    return which("pyw") or str(Path(ejecutable).with_name("pythonw.exe"))


def accesos(quitar: bool = False, carpeta: Path | None = None) -> None:
    """Crea (o quita) los accesos del Escritorio y del menú Inicio. `carpeta`: otro destino."""
    rutas_resueltas = rutas.resolver_rutas(modo.detectar())
    objetivo = python_sin_consola(rutas.RAIZ)
    destinos = [("-Carpeta", str(carpeta))] if carpeta else [("-Lugar", "Escritorio"), ("-Lugar", "Inicio")]
    for destino in destinos:
        for nombre, icono, generar in ACCESOS:
            orden = [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(GUION),
                "-Nombre",
                nombre,
                *destino,
            ]
            if quitar:
                orden.append("-Quitar")
            else:
                orden += [
                    "-Objetivo",
                    objetivo,
                    "-Programa",
                    str(rutas.SOFTWARE / "Inversor.pyw"),
                    "-Icono",
                    str(rutas_resueltas.iconos / icono),
                ]
                if generar:
                    orden.append("-Generar")
            resultado = subprocess.run(
                orden,
                capture_output=True,
                timeout=60,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            if resultado.returncode != 0:
                detalle = resultado.stderr.decode("utf-8", "replace").strip()
                raise RuntimeError(f"No se pudo {'quitar' if quitar else 'crear'} «{nombre}»: {detalle}")


def main(argumentos: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="Inversor", description="Aplicación de escritorio.")
    parser.add_argument("--generar", action="store_true", help="abre y genera el informe del mes")
    parser.add_argument("--sin-ventana", action="store_true", help="levanta API sin ventana gráfica (pruebas)")
    parser.add_argument("--puerto", type=int, default=None, help="puerto preferido (0 para uno libre)")
    grupo = parser.add_mutually_exclusive_group()
    grupo.add_argument("--instalar", action="store_true", help="crea los accesos directos")
    grupo.add_argument("--quitar", action="store_true", help="borra los accesos directos")
    args = parser.parse_args(argumentos)
    rutas_resueltas = rutas.resolver_rutas(modo.detectar())
    try:
        preparar_registro(rutas_resueltas)
        if args.instalar or args.quitar:
            accesos(quitar=args.quitar)
            print(
                "Accesos directos quitados."
                if args.quitar
                else "Listo: «Inversor» y «Inversor · Generar informe» en el Escritorio y en el menú Inicio."
            )
        else:
            abrir(generar=args.generar, puerto=args.puerto, sin_ventana=args.sin_ventana, rutas_app=rutas_resueltas)
    except (Exception, SystemExit) as e:
        que = (
            "No se pudieron cambiar los accesos directos"
            if args.instalar or args.quitar
            else "No se pudo abrir Inversor"
        )
        log.exception(que)
        avisar_error(f"{que}: {str(e) or type(e).__name__}\n\nDetalle en {rutas_resueltas.registro / 'inversor.log'}")
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
