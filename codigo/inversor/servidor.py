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

from . import __version__, comun, db, gestion_planes, informe, pipeline, proveedores, proyecciones, secretos
from .vigia import Vigia

log = logging.getLogger("inversor")
CERROJO = threading.Lock()
PROGRESO = {"corriendo": False, "mensajes": [], "error": None, "terminado": None}
TIPOS = {".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".svg": "image/svg+xml",
         ".json": "application/json", ".md": "text/markdown",
         ".png": "image/png", ".ico": "image/x-icon", ".webmanifest": "application/manifest+json"}
# El panel no carga nada de afuera; los scripts solo desde archivos propios.
POLITICA = ("default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; "
            "object-src 'none'; base-uri 'none'; frame-ancestors 'none'")


def _en_segundo_plano(tarea):
    def anotar(texto):
        PROGRESO["mensajes"].append(texto)

    base = None
    try:
        base = db.abrir()
        tarea(base, anotar)
        PROGRESO["terminado"] = db.ahora()
    except Exception as e:
        log.exception("Falló la corrida")
        PROGRESO["error"] = f"{type(e).__name__}: {e}"
    finally:
        if base:
            base.close()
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
    return _iniciar(lambda base, anotar: pipeline.mensual(base, ia=ia, actualizar=actualizar, log=anotar,
                                                          proveedor=proveedor))


def iniciar_planes():
    return _iniciar(lambda base, anotar: gestion_planes.generar_ahora(base, log=anotar))


def estado_actual(base):
    estado = db.ultima_corrida(base)
    if estado:
        estado["historial"] = informe.seguimiento(base)
        estado["aporte_del_mes"] = aporte_vigente(base, comun.hoy().isoformat()[:7])
    return estado


def aporte_vigente(base, mes):
    propio = db.aporte_del_mes(base, mes)
    return {"mes": mes, "monto": propio or comun.perfil()["aporte_mensual_ars"], "propio": propio is not None}


def guardar_aporte(base, pedido):
    mes, monto = pedido.get("mes"), pedido.get("monto")
    if not isinstance(mes, str) or not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", mes):
        raise ValueError("El mes va como AAAA-MM.")
    if not isinstance(monto, (int, float)) or isinstance(monto, bool) or not 0 < monto < 1e10:
        raise ValueError("El aporte tiene que ser mayor que cero y menor a 10.000 millones.")
    db.guardar_aporte(base, mes, float(monto))
    return aporte_vigente(base, mes)


def simular(base, pedido):
    perfil = comun.perfil()
    estado = db.ultima_corrida(base)
    if not estado or not estado.get("supuestos"):
        raise ValueError("Primero genera el informe del mes.")

    def numero(nombre, minimo, maximo, defecto):
        valor = pedido.get(nombre)
        return defecto if valor in (None, "") else max(minimo, min(maximo, float(valor)))

    pesos = {c: max(0.0, float(pedido.get("pesos", {}).get(c, 0))) for c in perfil["asignacion"]}
    supuestos = dict(estado["supuestos"])
    supuestos["prob_default"] = numero("prob_default", 0, 50, supuestos["prob_default"] * 100) / 100
    historia = proyecciones.retornos_mensuales(base, perfil)
    resultado = proyecciones.simular(
        historia, supuestos, pesos, numero("aporte", 0, 1e9, 0), inicial=numero("inicial", 0, 1e12, 0),
        anios=int(numero("anios", 1, 30, 10)), meta=numero("meta", 0, 1e12, 0) or None,
        caminos=perfil["proyecciones"]["caminos"])
    resultado["estres"] = proyecciones.estres(historia, perfil, pesos)
    return resultado


def _estado_ia():
    return proveedores.estado(comun.perfil()["ia"])


def _validar_alta_boveda(pedido):
    contrasena = pedido.get("contrasena")
    if not isinstance(contrasena, str) or len(contrasena.strip()) < secretos.MIN_CONTRASENA:
        raise ValueError(f"La contraseña o PIN tiene que tener al menos {secretos.MIN_CONTRASENA} caracteres.")
    for campo, nombre in (("preguntas", "preguntas"), ("respuestas", "respuestas")):
        lista = pedido.get(campo)
        if not isinstance(lista, list) or len(lista) != secretos.CANTIDAD_PREGUNTAS:
            raise ValueError(f"Se necesitan exactamente {secretos.CANTIDAD_PREGUNTAS} {nombre}.")
        if any(not isinstance(x, str) or not x.strip() for x in lista):
            raise ValueError(f"Completa las {secretos.CANTIDAD_PREGUNTAS} {nombre}.")


def _probar_ia(pedido):
    proveedor = pedido.get("proveedor")
    if not isinstance(proveedor, str) or proveedor not in proveedores.CLASES:
        raise ValueError("Proveedor de IA desconocido.")
    clave_bruta = pedido.get("clave")
    if clave_bruta is not None and not isinstance(clave_bruta, str):
        raise ValueError("La clave de API tiene que ser texto.")
    clave_nueva = (clave_bruta or "").strip()
    ia = comun.perfil()["ia"]
    if not clave_nueva:
        clave = proveedores.clave_activa(proveedor)
        if not clave:
            raise ValueError("Ingresa tu clave de API.")
        resultado = proveedores.probar(proveedor, clave, ia)
        return {"ok": True, "aviso": resultado["aviso"], "ia": _estado_ia()}
    boveda = secretos.BOVEDA_IA
    estado_b = boveda.estado()
    if estado_b["disponible"]:
        if estado_b["existe"] and not estado_b["desbloqueada"]:
            raise secretos.BovedaBloqueada("Desbloquea tus claves guardadas antes de agregar una nueva.")
        if not estado_b["existe"]:
            _validar_alta_boveda(pedido)
    resultado = proveedores.probar(proveedor, clave_nueva, ia)
    if estado_b["disponible"]:
        if not estado_b["existe"]:
            boveda.crear({proveedor: clave_nueva}, pedido.get("contrasena"), pedido.get("preguntas"),
                         pedido.get("respuestas"))
        else:
            actuales = boveda.obtener()
            actuales[proveedor] = clave_nueva
            boveda.actualizar(actuales)
    return {"ok": True, "aviso": resultado["aviso"], "ia": _estado_ia()}


def _desbloquear_ia(pedido):
    secretos.BOVEDA_IA.desbloquear(pedido.get("contrasena"))
    return {"ok": True, "ia": _estado_ia()}


def _recuperar_ia(pedido):
    secretos.BOVEDA_IA.recuperar(pedido.get("respuestas"), pedido.get("nueva_contrasena"))
    return {"ok": True, "ia": _estado_ia()}


def _borrar_ia(pedido):
    if pedido.get("todas") is True:
        secretos.BOVEDA_IA.borrar()
        return {"ok": True, "ia": _estado_ia()}
    proveedor = pedido.get("proveedor")
    if not isinstance(proveedor, str) or proveedor not in proveedores.CLASES:
        raise ValueError("Proveedor de IA desconocido.")
    if not secretos.BOVEDA_IA.desbloqueada():
        raise secretos.BovedaBloqueada("Desbloquea tus claves guardadas antes de quitarlas.")
    actuales = secretos.BOVEDA_IA.obtener()
    actuales.pop(proveedor, None)
    secretos.BOVEDA_IA.actualizar(actuales)
    return {"ok": True, "ia": _estado_ia()}


class Manejador(BaseHTTPRequestHandler):
    server_version = "Inversor"

    def log_message(self, formato, *args):  # sin ruido en la consola
        pass

    def _enviar(self, codigo, cuerpo, tipo="application/json", etiqueta=None):
        datos = cuerpo if isinstance(cuerpo, bytes) else json.dumps(cuerpo, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", f"{tipo}; charset=utf-8")
        self.send_header("Content-Length", str(len(datos)))
        if etiqueta:  # el navegador puede guardarlo, pero pregunta siempre si cambió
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
        return (self.headers.get("Host") in validos
                and (origen is None or urlparse(origen).netloc in validos))

    def _con_token(self):
        """Los POST llevan el token de este arranque: otra página no puede leerlo."""
        enviado = self.headers.get("X-Inversor", "")
        return secrets.compare_digest(enviado.encode("utf-8", "replace"), self.server.token.encode("ascii"))

    def do_GET(self):
        if not self._local():
            return self._enviar(403, {"error": "Solo acceso local."})
        ruta = unquote(urlparse(self.path).path)
        if ruta == "/api/estado":
            base = db.abrir()
            try:
                return self._enviar(200, {"informe": estado_actual(base)})
            finally:
                base.close()
        if ruta == "/api/plan/paquete":
            return self._paquete(parse_qs(urlparse(self.path).query))
        if ruta == "/api/planes" or re.fullmatch(r"/api/planes/\d{1,12}", ruta):
            base = db.abrir()
            try:
                if ruta == "/api/planes":
                    return self._enviar(200, gestion_planes.guardados(base))
                plan = db.leer_plan(base, int(ruta.rsplit("/", 1)[1]))
                return self._enviar(200, plan) if plan else self._enviar(404, {"error": "No existe."})
            finally:
                base.close()
        if ruta == "/api/ia":
            return self._enviar(200, _estado_ia())
        if ruta == "/api/ia/preguntas":
            if not secretos.BOVEDA_IA.existe():
                return self._enviar(404, {"error": "Todavía no hay claves guardadas."})
            try:
                return self._enviar(200, {"preguntas": secretos.BOVEDA_IA.preguntas()})
            except secretos.ErrorSecretos as e:
                return self._enviar(400, {"error": str(e)})
        if ruta == "/api/salud":
            return self._enviar(200, {"app": "inversor", "version": __version__, "huella": self.server.huella})
        if ruta == "/api/sesion":
            return self._enviar(200, {"token": self.server.token})
        if ruta == "/api/progreso":
            return self._enviar(200, PROGRESO)
        if ruta.startswith("/informes/"):
            return self._archivo(comun.INFORMES, ruta[len("/informes/"):])
        return self._archivo(comun.WEB, ruta.lstrip("/") or "index.html")

    def _paquete(self, consulta):
        corrida = consulta.get("corrida", [None])[0]
        if corrida is not None and not re.fullmatch(r"\d{1,12}", corrida):
            return self._enviar(400, {"error": "Corrida no válida."})
        base = db.abrir()
        try:
            registro = db.leer_paquete(base, None if corrida is None else int(corrida))
        finally:
            base.close()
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
        cuerpo = self.rfile.read(largo)  # antes de rechazar, para que el cliente reciba la respuesta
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
                self.server.vigia.latido(ventana)  # si el programa se actualizó, la ventana se recarga
                return self._enviar(200, {"huella": self.server.huella})
            if self.path == "/api/cerrar":  # lo pide el icono cuando este programa quedó viejo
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
                if elegido is not None and (not isinstance(elegido, str) or elegido not in proveedores.CLASES):
                    raise ValueError("Proveedor de IA desconocido.")
                iniciado = iniciar_corrida(bool(pedido.get("ia")), pedido.get("actualizar", True) is not False,
                                           **({"proveedor": elegido} if elegido else {}))
                return self._enviar(202 if iniciado else 409, {"iniciado": iniciado})
            if self.path == "/api/planes/generar":
                iniciado = iniciar_planes()
                return self._enviar(202 if iniciado else 409, {"iniciado": iniciado})
            base = db.abrir()
            try:
                if self.path == "/api/planes/guardar":
                    return self._enviar(200, gestion_planes.guardar_ajuste(base, pedido))
                if self.path == "/api/aporte":
                    return self._enviar(200, guardar_aporte(base, pedido))
                if self.path == "/api/simular":
                    return self._enviar(200, simular(base, pedido))
                if self.path == "/api/aprobar":
                    return self._enviar(200, {"aprobada": db.aprobar(base, int(pedido["corrida"]))})
            finally:
                base.close()
            return self._enviar(404, {"error": "No existe."})
        except gestion_planes.PlanInvalido as e:
            return self._enviar(422, {"error": str(e), "infracciones": e.infracciones})
        except secretos.ClaveIncorrecta as e:
            return self._enviar(401, {"ok": False, "error": str(e)})
        except secretos.BovedaBloqueada as e:
            return self._enviar(409, {"ok": False, "error": str(e)})
        except (proveedores.ErrorIA, secretos.ErrorSecretos, ValueError, KeyError, TypeError) as e:
            return self._enviar(400, {"ok": False, "error": str(e)})
        except Exception as e:
            log.exception("Error en %s", self.path)
            return self._enviar(500, {"error": f"{type(e).__name__}: {e}"})


class Servidor(ThreadingHTTPServer):
    daemon_threads = True
    # En Windows, reutilizar la dirección deja que dos programas escuchen el mismo puerto.
    allow_reuse_address = sys.platform != "win32"

    def __init__(self, puerto):
        super().__init__(("127.0.0.1", puerto), Manejador)
        self.token = secrets.token_urlsafe(32)
        self.huella = comun.huella_codigo()  # del código con el que arrancó
        self.direccion = f"http://127.0.0.1:{self.server_address[1]}"
        self.hilo = threading.Thread(target=self.serve_forever, daemon=True)
        self.vigia = Vigia()  # lo consulta la aplicación de escritorio para apagarse sola

    def handle_error(self, request, client_address):
        if isinstance(sys.exc_info()[1], ConnectionError):
            return  # la ventana se cerró a mitad de la respuesta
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
