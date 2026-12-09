"""Aplicación de escritorio: ventana propia, instancia única y accesos directos (Windows)."""

import argparse
import ctypes
import http.client
import io
import json
import logging
import os
import shutil
import socket
import subprocess
import sys
import time
import webbrowser
from logging.handlers import RotatingFileHandler
from pathlib import Path

from inversor.api import dependencias as deps
from inversor.api import servidor
from inversor.nucleo import rutas
from inversor.nucleo.huella import huella_codigo

log = logging.getLogger("inversor")
PUERTO = 8765
VENTANA = "--window-size=1440,920"
SIN_CUENTA = ("--disable-features=msImplicitSignin", "--disable-sync")
NAVEGADORES = (
    ("msedge.exe", ("Microsoft", "Edge", "Application")),
    ("chrome.exe", ("Google", "Chrome", "Application")),
)
GUION = Path(__file__).with_name("acceso_directo.ps1")
AVISOS = {
    "ocupado": "Inversor está generando un informe con la versión anterior, así que se abre esa.\n\n"
    "Cuando termine, cierra la ventana y vuelve a abrirlo.",
    "no_sabe": "Quedó abierto Inversor en una versión anterior que no se puede cerrar sola.\n\n"
    "Cierra todas sus ventanas (y la consola, si lo abriste desde una), espera unos segundos y "
    "vuelve a abrirlo.",
}
ACCESOS = (
    ("Inversor", "inversor.ico", False),
    ("Inversor · Generar informe", "generar.ico", True),
)


def _del_registro(nombre):
    """Ruta registrada en Windows para un programa (clave App Paths), o None."""
    try:
        import winreg
    except ImportError:
        return None
    clave = rf"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\{nombre}"
    for raiz in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            return winreg.QueryValue(raiz, clave).strip('"')
        except OSError:
            pass
    return None


def buscar_navegador(entorno=os.environ, existe=os.path.isfile, registro=_del_registro):
    """Edge primero, Chrome después. Devuelve la ruta del ejecutable o None."""
    carpetas = [entorno[v] for v in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA") if entorno.get(v)]
    for nombre, subcarpetas in NAVEGADORES:
        for carpeta in carpetas:
            ruta = str(Path(carpeta, *subcarpetas, nombre))
            if existe(ruta):
                return ruta
        ruta = registro(nombre)
        if ruta and existe(ruta):
            return ruta
    return None


def abrir_ventana(url, navegador=None):
    """Abre el panel en su propia ventana. Devuelve el proceso, o None si usó el navegador común."""
    navegador = navegador or buscar_navegador()
    if navegador:
        try:
            return subprocess.Popen(
                [
                    navegador,
                    f"--app={url}",
                    f"--user-data-dir={rutas.DATOS / 'ventana'}",
                    VENTANA,
                    "--no-first-run",
                    "--no-default-browser-check",
                    *SIN_CUENTA,
                ]
            )
        except OSError:
            log.exception("No se pudo lanzar %s", navegador)
    webbrowser.open(url)
    return None


class Cerrojo:
    """Solo un proceso a la vez levanta el servidor. El sistema lo libera aunque el proceso muera."""

    def __init__(self, ruta):
        self.ruta = Path(ruta)
        self.archivo = None

    def tomar(self):
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        archivo = open(self.ruta, "a+b")
        try:
            if os.name == "nt":
                import msvcrt

                archivo.seek(0)
                msvcrt.locking(archivo.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(archivo, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            archivo.close()
            return False
        self.archivo = archivo
        return True

    def soltar(self):
        if not self.archivo:
            return
        if os.name == "nt":
            import msvcrt

            self.archivo.seek(0)
            msvcrt.locking(self.archivo.fileno(), msvcrt.LK_UNLCK, 1)
        self.archivo.close()
        self.archivo = None


def _archivo_instancia():
    return rutas.DATOS / "instancia.json"


def _pedir(puerto, metodo, ruta, cuerpo=None, token=None, espera=1.0, token_control=None):
    conexion = http.client.HTTPConnection("127.0.0.1", puerto, timeout=espera)
    try:
        cabeceras = {"Host": f"127.0.0.1:{puerto}"}
        if cuerpo is not None or metodo != "GET":
            cabeceras["Content-Type"] = "application/json"
            cabeceras["X-Inversor"] = "1"
        if token:
            cabeceras["X-Inversor"] = token
        if token_control:
            cabeceras["X-Inversor-Control"] = token_control
        conexion.request(metodo, ruta, None if cuerpo is None else json.dumps(cuerpo), cabeceras)
        respuesta = conexion.getresponse()
        return respuesta.status, json.loads(respuesta.read() or b"{}")
    finally:
        conexion.close()


def _leer_instancia():
    try:
        datos = json.loads(_archivo_instancia().read_text(encoding="utf-8"))
        return int(datos["puerto"]), datos.get("token_control")
    except (OSError, ValueError, KeyError, TypeError):
        return None, None


def salud(puerto):
    """Lo que cuenta de sí el Inversor de ese puerto, o None si ahí no hay uno."""
    try:
        codigo, datos = _pedir(puerto, "GET", "/api/salud")
    except (OSError, ValueError, http.client.HTTPException):
        return None
    return datos if codigo == 200 and isinstance(datos, dict) and datos.get("app") == "inversor" else None


def es_inversor(puerto):
    return salud(puerto) is not None


def _ocupado(puerto):
    """Probar a escuchar es inmediato; conectar a un puerto cerrado en Windows tarda."""
    with socket.socket() as prueba:
        try:
            prueba.bind(("127.0.0.1", puerto))
        except OSError:
            return True
    return False


def instancia_activa(puerto_habitual):
    """Puerto de un Inversor ya abierto, o None."""
    try:
        anotado = int(json.loads(_archivo_instancia().read_text(encoding="utf-8"))["puerto"])
    except (OSError, ValueError, KeyError, TypeError):
        anotado = None
    if anotado and es_inversor(anotado):
        return anotado
    if puerto_habitual and _ocupado(puerto_habitual) and es_inversor(puerto_habitual):
        return puerto_habitual
    return None


def _desactualizado(puerto):
    datos = salud(puerto)
    return datos is not None and datos.get("huella") != huella_codigo()


def _pedir_cierre(puerto, token_control=None):
    """ "cerrando", "ocupado", "no_sabe" (versión sin esa función) o None si no respondió."""
    if not token_control:
        token_control = _leer_instancia()[1]
    if not token_control:
        return "no_sabe"
    try:
        codigo, _ = _pedir(puerto, "POST", "/api/v1/app/cierre", {}, espera=5, token_control=token_control)
    except (ValueError, KeyError, TypeError):
        return "no_sabe"
    except (OSError, http.client.HTTPException):
        return None
    return {200: "cerrando", 409: "ocupado"}.get(codigo, "no_sabe")


def _avisar_instancia(puerto, generar, token_control=None):
    """Le avisa al programa abierto que viene una ventana y, si corresponde, que genere el informe."""
    if not token_control:
        token_control = _leer_instancia()[1]
    if not token_control:
        return f"http://127.0.0.1:{puerto}"
    codigo, resp = _pedir(
        puerto,
        "POST",
        "/api/v1/app/mostrar",
        {"generar": bool(generar)},
        espera=5,
        token_control=token_control,
    )
    if codigo == 200 and isinstance(resp, dict) and resp.get("url"):
        return str(resp["url"])
    return f"http://127.0.0.1:{puerto}"


def abrir(generar=False, ventana=None, vigia=None, puerto=None, intervalo=1.0, plazo=20, aviso=None):
    """Abre la aplicación. Vuelve cuando este proceso ya no tiene nada que atender."""
    ventana = ventana or abrir_ventana
    aviso = aviso or avisar
    puerto = PUERTO if puerto is None else puerto
    destino = puerto
    cerrojo = Cerrojo(rutas.DATOS / "instancia.lock")
    limite = time.monotonic() + plazo
    while True:
        activo = instancia_activa(puerto)
        if activo:
            _, token_ctrl = _leer_instancia()
            cierre = _pedir_cierre(activo, token_ctrl) if _desactualizado(activo) else "al_dia"
            if cierre == "cerrando":
                log.info("Se reemplaza el Inversor anterior del puerto %s.", activo)
                destino = activo
            elif cierre is not None:
                try:
                    url_ventana = _avisar_instancia(activo, generar, token_ctrl)
                except (OSError, ValueError, KeyError, http.client.HTTPException):
                    log.warning("El programa abierto no respondió; se vuelve a intentar.")
                else:
                    ventana(url_ventana)
                    if cierre in AVISOS:
                        aviso(AVISOS[cierre])
                    return
        elif cerrojo.tomar():
            break
        if time.monotonic() > limite:
            raise RuntimeError("Inversor ya se está abriendo y no responde. Reinicia la computadora.")
        time.sleep(0.2)
    try:
        _atender(generar, ventana, vigia, destino, intervalo)
    finally:
        cerrojo.soltar()


def _atender(generar, ventana, vigia, puerto, intervalo):
    deps.verificar_base()
    activo = servidor.servir(puerto, abrir_navegador=False)
    if vigia:
        activo.vigia = vigia
    try:
        _archivo_instancia().write_text(
            json.dumps(
                {
                    "puerto": activo.server_address[1],
                    "pid": os.getpid(),
                    "iniciado": deps.ahora_iso(),
                    "token_control": activo.token_control,
                }
            ),
            encoding="utf-8",
        )
        log.info("Abierto en %s", activo.direccion)
        if generar:
            servidor.iniciar_corrida(False, True)
        proceso = ventana(activo.url_arranque)
        while activo.hilo.is_alive() and not activo.vigia.hay_que_apagar(
            ocupado=bool(servidor.PROGRESO["corriendo"] or activo.gestor.estado_progreso_legado()["corriendo"]),
            navegador_vivo=proceso is not None and proceso.poll() is None,
        ):
            time.sleep(intervalo)
    finally:
        _archivo_instancia().unlink(missing_ok=True)
        activo.apagar()
        log.info("Cerrado.")


class _AlRegistro(io.TextIOBase):
    """Sin consola no hay stdout ni stderr: lo que se imprima va al registro."""

    def __init__(self, nivel):
        self.nivel = nivel

    def writable(self):
        return True

    def write(self, texto):
        if texto.strip():
            log.log(self.nivel, texto.rstrip())
        return len(texto)


def preparar_registro():
    rutas.DATOS.mkdir(parents=True, exist_ok=True)
    manejador = RotatingFileHandler(rutas.DATOS / "registro.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    manejador.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(manejador)
    log.setLevel(logging.INFO)
    if sys.stdout is None:
        sys.stdout = _AlRegistro(logging.INFO)
    if sys.stderr is None:
        logging.raiseExceptions = False
        sys.stderr = _AlRegistro(logging.ERROR)


def _cuadro(mensaje, icono):
    if os.name == "nt":
        ctypes.windll.user32.MessageBoxW(None, mensaje, "Inversor", icono)
    else:
        print(mensaje, file=sys.stderr)


def avisar_error(mensaje):
    _cuadro(mensaje, 0x10)


def avisar(mensaje):
    _cuadro(mensaje, 0x40)


def python_sin_consola(raiz, which=shutil.which, ejecutable=sys.executable):
    """El pythonw del entorno del proyecto; si no, el lanzador de Windows; si no, el de quien instala."""
    propio = Path(raiz) / ".venv" / "Scripts" / "pythonw.exe"
    if propio.is_file():
        return str(propio)
    return which("pyw") or str(Path(ejecutable).with_name("pythonw.exe"))


def accesos(quitar=False, carpeta=None):
    """Crea (o quita) los accesos del Escritorio y del menú Inicio. `carpeta`: otro destino."""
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
                    str(rutas.WEB / "iconos" / icono),
                ]
                if generar:
                    orden.append("-Generar")
            resultado = subprocess.run(
                orden, capture_output=True, timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
            )
            if resultado.returncode != 0:
                detalle = resultado.stderr.decode("utf-8", "replace").strip()
                raise RuntimeError(f"No se pudo {'quitar' if quitar else 'crear'} «{nombre}»: {detalle}")


def main(argumentos=None):
    parser = argparse.ArgumentParser(prog="Inversor", description="Aplicación de escritorio.")
    parser.add_argument("--generar", action="store_true", help="abre y genera el informe del mes")
    grupo = parser.add_mutually_exclusive_group()
    grupo.add_argument("--instalar", action="store_true", help="crea los accesos directos")
    grupo.add_argument("--quitar", action="store_true", help="borra los accesos directos")
    args = parser.parse_args(argumentos)
    try:
        preparar_registro()
        if args.instalar or args.quitar:
            accesos(quitar=args.quitar)
            print(
                "Accesos directos quitados."
                if args.quitar
                else "Listo: «Inversor» y «Inversor · Generar informe» en el Escritorio y en el menú Inicio."
            )
        else:
            abrir(generar=args.generar)
    except (Exception, SystemExit) as e:
        que = (
            "No se pudieron cambiar los accesos directos"
            if args.instalar or args.quitar
            else "No se pudo abrir Inversor"
        )
        log.exception(que)
        avisar_error(f"{que}: {str(e) or type(e).__name__}\n\nDetalle en {rutas.DATOS / 'registro.log'}")
        sys.exit(1)
