"""Servidor local del panel. Solo escucha en 127.0.0.1: nada queda expuesto en la red."""

import json
import logging
import mimetypes
import re
import secrets
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

from inversor import __version__
from inversor.api import dependencias as deps
from inversor.api.vigia import Vigia
from inversor.aplicacion import mercado
from inversor.aplicacion import planes as gestion_planes
from inversor.config.carga import perfil as cargar_perfil
from inversor.dominio.proyecciones.simulacion import estres
from inversor.dominio.proyecciones.simulacion import simular as simular_proyeccion
from inversor.nucleo import rutas
from inversor.nucleo.fechas import hoy as hoy_actual
from inversor.nucleo.huella import huella_codigo

log = logging.getLogger("inversor")
CERROJO = threading.Lock()
PROGRESO = {"corriendo": False, "mensajes": [], "error": None, "terminado": None}
TIPOS = {
    ".html": "text/html",
    ".css": "text/css",
    ".js": "text/javascript",
    ".svg": "image/svg+xml",
    ".json": "application/json",
    ".md": "text/markdown",
    ".png": "image/png",
    ".ico": "image/x-icon",
    ".webmanifest": "application/manifest+json",
}
POLITICA = (
    "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; "
    "object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
)


def _en_segundo_plano(tarea):
    def anotar(texto):
        PROGRESO["mensajes"].append(texto)

    repo = None
    try:
        repo = deps.abrir_repositorio()
        tarea(repo, anotar)
        PROGRESO["terminado"] = deps.ahora_iso()
    except Exception as e:
        log.exception("Falló la corrida")
        PROGRESO["error"] = f"{type(e).__name__}: {e}"
    finally:
        if repo:
            repo.cerrar()
        PROGRESO["corriendo"] = False


def _iniciar(tarea):
    """Una sola tarea larga por vez; su avance se lee en /api/progreso."""
    with CERROJO:
        if PROGRESO["corriendo"]:
            return False
        PROGRESO.update(corriendo=True, mensajes=[], error=None, terminado=None)
    threading.Thread(target=_en_segundo_plano, args=(tarea,), daemon=True).start()
    return True


def iniciar_corrida(ia=False, actualizar=True, proveedor=None):
    return _iniciar(
        lambda repo, anotar: deps.correr_mensual(
            repo, ia=ia, actualizar_datos=actualizar, log=anotar, proveedor=proveedor
        )
    )


def iniciar_planes():
    return _iniciar(lambda repo, anotar: gestion_planes.generar_ahora(repo, log=anotar))


def estado_actual(repo):
    estado = repo.ultima_corrida()
    if estado:
        estado["historial"] = mercado.seguimiento_informe(repo)
        estado["aporte_del_mes"] = aporte_vigente(repo, hoy_actual().isoformat()[:7])
    return estado


def aporte_vigente(repo, mes):
    propio = repo.aporte_del_mes(mes)
    return {"mes": mes, "monto": propio or cargar_perfil()["aporte_mensual_ars"], "propio": propio is not None}


def guardar_aporte(repo, pedido):
    mes, monto = pedido.get("mes"), pedido.get("monto")
    if not isinstance(mes, str) or not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", mes):
        raise ValueError("El mes va como AAAA-MM.")
    if not isinstance(monto, (int, float)) or isinstance(monto, bool) or not 0 < monto < 1e10:
        raise ValueError("El aporte tiene que ser mayor que cero y menor a 10.000 millones.")
    repo.guardar_aporte(mes, float(monto))
    return aporte_vigente(repo, mes)


def simular(repo, pedido):
    perfil = cargar_perfil()
    estado = repo.ultima_corrida()
    if not estado or not estado.get("supuestos"):
        raise ValueError("Primero genera el informe del mes.")

    def numero(nombre, minimo, maximo, defecto):
        valor = pedido.get(nombre)
        return defecto if valor in (None, "") else max(minimo, min(maximo, float(valor)))

    pesos = {c: max(0.0, float(pedido.get("pesos", {}).get(c, 0))) for c in perfil["asignacion"]}
    supuestos = dict(estado["supuestos"])
    supuestos["prob_default"] = numero("prob_default", 0, 50, supuestos["prob_default"] * 100) / 100
    historia = mercado.retornos_mensuales(repo, perfil)
    resultado = simular_proyeccion(
        historia,
        supuestos,
        pesos,
        numero("aporte", 0, 1e9, 0),
        inicial=numero("inicial", 0, 1e12, 0),
        anios=int(numero("anios", 1, 30, 10)),
        meta=numero("meta", 0, 1e12, 0) or None,
        caminos=perfil["proyecciones"]["caminos"],
    )
    resultado["estres"] = estres(historia, perfil, pesos)
    return resultado


def _estado_ia():
    return deps.estado_ia(cargar_perfil()["ia"])


def _validar_alta_boveda(pedido):
    contrasena = pedido.get("contrasena")
    if not isinstance(contrasena, str) or len(contrasena.strip()) < deps.MIN_CONTRASENA:
        raise ValueError(f"La contraseña o PIN tiene que tener al menos {deps.MIN_CONTRASENA} caracteres.")
    for campo, nombre in (("preguntas", "preguntas"), ("respuestas", "respuestas")):
        lista = pedido.get(campo)
        if not isinstance(lista, list) or len(lista) != deps.CANTIDAD_PREGUNTAS:
            raise ValueError(f"Se necesitan exactamente {deps.CANTIDAD_PREGUNTAS} {nombre}.")
        if any(not isinstance(x, str) or not x.strip() for x in lista):
            raise ValueError(f"Completa las {deps.CANTIDAD_PREGUNTAS} {nombre}.")


def _probar_ia(pedido):
    proveedor = pedido.get("proveedor")
    if not deps.proveedor_valido(proveedor):
        raise ValueError("Proveedor de IA desconocido.")
    clave_bruta = pedido.get("clave")
    if clave_bruta is not None and not isinstance(clave_bruta, str):
        raise ValueError("La clave de API tiene que ser texto.")
    clave_nueva = (clave_bruta or "").strip()
    ia = cargar_perfil()["ia"]
    if not clave_nueva:
        resultado = deps.probar_ia(proveedor, "", ia)
        return {"ok": True, "aviso": resultado["aviso"], "ia": _estado_ia()}
    boveda = deps.boveda_ia()
    estado_b = boveda.estado()
    if estado_b["disponible"]:
        if estado_b["existe"] and not estado_b["desbloqueada"]:
            raise deps.BovedaBloqueada("Desbloquea tus claves guardadas antes de agregar una nueva.")
        if not estado_b["existe"]:
            _validar_alta_boveda(pedido)
    resultado = deps.probar_ia(proveedor, clave_nueva, ia)
    if estado_b["disponible"]:
        if not estado_b["existe"]:
            boveda.crear(
                {proveedor: clave_nueva}, pedido.get("contrasena"), pedido.get("preguntas"), pedido.get("respuestas")
            )
        else:
            boveda.guardar_clave(proveedor, clave_nueva)
    return {"ok": True, "aviso": resultado["aviso"], "ia": _estado_ia()}


def _desbloquear_ia(pedido):
    deps.boveda_ia().desbloquear(pedido.get("contrasena"))
    return {"ok": True, "ia": _estado_ia()}


def _recuperar_ia(pedido):
    deps.boveda_ia().recuperar(pedido.get("respuestas"), pedido.get("nueva_contrasena"))
    return {"ok": True, "ia": _estado_ia()}


def _borrar_ia(pedido):
    if pedido.get("todas") is True:
        deps.boveda_ia().borrar()
        return {"ok": True, "ia": _estado_ia()}
    proveedor = pedido.get("proveedor")
    if not deps.proveedor_valido(proveedor):
        raise ValueError("Proveedor de IA desconocido.")
    deps.boveda_ia().quitar_clave(proveedor)
    return {"ok": True, "ia": _estado_ia()}


class Manejador(BaseHTTPRequestHandler):
    server_version = "Inversor"

    def log_message(self, formato, *args):
        pass

    def _enviar(self, codigo, cuerpo, tipo="application/json", etiqueta=None):
        datos = cuerpo if isinstance(cuerpo, bytes) else json.dumps(cuerpo, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", f"{tipo}; charset=utf-8")
        self.send_header("Content-Length", str(len(datos)))
        if etiqueta:
            self.send_header("ETag", etiqueta)
        self.send_header("Cache-Control", "no-cache" if etiqueta else "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", POLITICA)
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.end_headers()
        self.wfile.write(datos)

    def _local(self):
        """Rechaza pedidos que no vengan de esta computadora (evita ataques desde otras páginas)."""
        puerto = self.server.server_address[1]
        validos = {f"127.0.0.1:{puerto}", f"localhost:{puerto}"}
        origen = self.headers.get("Origin")
        return self.headers.get("Host") in validos and (origen is None or urlparse(origen).netloc in validos)

    def _con_token(self):
        """Los POST llevan el token de este arranque: otra página no puede leerlo."""
        enviado = self.headers.get("X-Inversor", "")
        return secrets.compare_digest(enviado.encode("utf-8", "replace"), self.server.token.encode("ascii"))

    def do_GET(self):
        if not self._local():
            return self._enviar(403, {"error": "Solo acceso local."})
        ruta = unquote(urlparse(self.path).path)
        if ruta == "/api/estado":
            repo = deps.abrir_repositorio()
            try:
                return self._enviar(200, {"informe": estado_actual(repo)})
            finally:
                repo.cerrar()
        if ruta == "/api/plan/paquete":
            return self._paquete(parse_qs(urlparse(self.path).query))
        if ruta == "/api/planes" or re.fullmatch(r"/api/planes/\d{1,12}", ruta):
            repo = deps.abrir_repositorio()
            try:
                if ruta == "/api/planes":
                    return self._enviar(200, gestion_planes.guardados(repo))
                plan = repo.leer_plan(int(ruta.rsplit("/", 1)[1]))
                return self._enviar(200, plan) if plan else self._enviar(404, {"error": "No existe."})
            finally:
                repo.cerrar()
        if ruta == "/api/ia":
            return self._enviar(200, _estado_ia())
        if ruta == "/api/ia/preguntas":
            boveda = deps.boveda_ia()
            if not boveda.existe():
                return self._enviar(404, {"error": "Todavía no hay claves guardadas."})
            try:
                return self._enviar(200, {"preguntas": boveda.preguntas()})
            except deps.ErrorSecretos as e:
                return self._enviar(400, {"error": str(e)})
        if ruta == "/api/salud":
            return self._enviar(200, {"app": "inversor", "version": __version__, "huella": self.server.huella})
        if ruta == "/api/sesion":
            return self._enviar(200, {"token": self.server.token})
        if ruta == "/api/progreso":
            return self._enviar(200, PROGRESO)
        if ruta.startswith("/informes/"):
            return self._archivo(rutas.INFORMES, ruta[len("/informes/") :])
        return self._archivo(rutas.WEB, ruta.lstrip("/") or "index.html")

    def _paquete(self, consulta):
        corrida = consulta.get("corrida", [None])[0]
        if corrida is not None and not re.fullmatch(r"\d{1,12}", corrida):
            return self._enviar(400, {"error": "Corrida no válida."})
        repo = deps.abrir_repositorio()
        try:
            registro = repo.leer_paquete(None if corrida is None else int(corrida))
        finally:
            repo.cerrar()
        if not registro:
            return self._enviar(404, {"error": "Todavía no hay planes: genera el informe del mes."})
        etiqueta = f'"{registro["paquete"]["huella"]}"'
        if self.headers.get("If-None-Match") == etiqueta:
            return self._enviar(304, b"", etiqueta=etiqueta)
        return self._enviar(200, registro["paquete"], etiqueta=etiqueta)

    def _archivo(self, carpeta, nombre):
        destino = (carpeta / nombre).resolve()
        if not destino.is_relative_to(carpeta.resolve()) or not destino.is_file():
            return self._enviar(404, {"error": "No existe."})
        tipo = TIPOS.get(destino.suffix) or mimetypes.guess_type(destino.name)[0] or "application/octet-stream"
        return self._enviar(200, destino.read_bytes(), tipo)

    def do_POST(self):
        try:
            largo = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            largo = -1
        if not 0 <= largo <= 100_000:
            return self._enviar(400, {"error": "Tamaño de pedido no válido."})
        cuerpo = self.rfile.read(largo)
        if not (self._local() and self.headers.get_content_type() == "application/json" and self._con_token()):
            return self._enviar(403, {"error": "Pedido no permitido."})
        try:
            pedido = json.loads(cuerpo or b"{}")
            if not isinstance(pedido, dict):
                raise ValueError("El pedido tiene que ser un objeto.")
            if self.path in ("/api/latido", "/api/adios"):
                ventana = pedido.get("ventana")
                if not isinstance(ventana, str) or not 0 < len(ventana) <= 64:
                    raise ValueError("Falta el identificador de la ventana.")
                if self.path == "/api/adios":
                    self.server.vigia.adios(ventana)
                    return self._enviar(200, {})
                self.server.vigia.latido(ventana)
                return self._enviar(200, {"huella": self.server.huella})
            if self.path == "/api/cerrar":
                if PROGRESO["corriendo"]:
                    return self._enviar(409, {"cerrando": False})
                self._enviar(200, {"cerrando": True})
                threading.Thread(target=self.server.apagar, daemon=True).start()
                return None
            if self.path == "/api/abrir":
                self.server.vigia.esperar_ventana()
                return self._enviar(200, {})
            if self.path == "/api/ia/desbloquear":
                return self._enviar(200, _desbloquear_ia(pedido))
            if self.path == "/api/ia/recuperar":
                return self._enviar(200, _recuperar_ia(pedido))
            if self.path == "/api/ia/probar":
                return self._enviar(200, _probar_ia(pedido))
            if self.path == "/api/ia/borrar":
                return self._enviar(200, _borrar_ia(pedido))
            if self.path == "/api/actualizar":
                elegido = pedido.get("proveedor") or None
                if elegido is not None and not deps.proveedor_valido(elegido):
                    raise ValueError("Proveedor de IA desconocido.")
                iniciado = iniciar_corrida(
                    bool(pedido.get("ia")),
                    pedido.get("actualizar", True) is not False,
                    **({"proveedor": elegido} if elegido else {}),
                )
                return self._enviar(202 if iniciado else 409, {"iniciado": iniciado})
            if self.path == "/api/planes/generar":
                iniciado = iniciar_planes()
                return self._enviar(202 if iniciado else 409, {"iniciado": iniciado})
            repo = deps.abrir_repositorio()
            try:
                if self.path == "/api/planes/guardar":
                    return self._enviar(200, gestion_planes.guardar_ajuste(repo, pedido))
                if self.path == "/api/aporte":
                    return self._enviar(200, guardar_aporte(repo, pedido))
                if self.path == "/api/simular":
                    return self._enviar(200, simular(repo, pedido))
                if self.path == "/api/aprobar":
                    return self._enviar(200, {"aprobada": repo.aprobar(int(pedido["corrida"]))})
            finally:
                repo.cerrar()
            return self._enviar(404, {"error": "No existe."})
        except gestion_planes.PlanInvalido as e:
            return self._enviar(422, {"error": str(e), "infracciones": e.infracciones})
        except deps.ClaveIncorrecta as e:
            return self._enviar(401, {"ok": False, "error": str(e)})
        except deps.BovedaBloqueada as e:
            return self._enviar(409, {"ok": False, "error": str(e)})
        except (deps.ErrorIA, deps.ErrorSecretos, ValueError, KeyError, TypeError) as e:
            return self._enviar(400, {"ok": False, "error": str(e)})
        except Exception as e:
            log.exception("Error en %s", self.path)
            return self._enviar(500, {"error": f"{type(e).__name__}: {e}"})


class Servidor(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = sys.platform != "win32"

    def __init__(self, puerto):
        super().__init__(("127.0.0.1", puerto), Manejador)
        self.token = secrets.token_urlsafe(32)
        self.huella = huella_codigo()
        self.direccion = f"http://127.0.0.1:{self.server_address[1]}"
        self.hilo = threading.Thread(target=self.serve_forever, daemon=True)
        self.vigia = Vigia()

    def handle_error(self, request, client_address):
        if isinstance(sys.exc_info()[1], ConnectionError):
            return
        log.exception("Error atendiendo un pedido")

    def apagar(self):
        """Se puede llamar desde cualquier hilo."""
        self.shutdown()
        self.server_close()
        self.hilo.join(timeout=10)

    def esperar(self):
        """Bloquea hasta que se apague; con tramos cortos para que Ctrl+C funcione en Windows."""
        while self.hilo.is_alive():
            self.hilo.join(0.5)


def servir(puerto=8765, abrir_navegador=True):
    """Levanta el servidor en un hilo aparte y lo devuelve. `puerto=0`: cualquiera libre."""
    for candidato in range(puerto, puerto + 10) if puerto else (0,):
        try:
            servidor = Servidor(candidato)
            break
        except OSError:
            continue
    else:
        raise SystemExit("No hay un puerto libre.")
    servidor.hilo.start()
    if abrir_navegador:
        threading.Timer(0.6, webbrowser.open, (servidor.direccion,)).start()
    return servidor
