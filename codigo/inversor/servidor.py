"""Servidor local del panel. Solo escucha en 127.0.0.1: nada queda expuesto en la red."""
import json
import mimetypes
import threading
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

from . import comun, db, informe, pipeline, proyecciones

CERROJO = threading.Lock()
PROGRESO = {"corriendo": False, "mensajes": [], "error": None, "terminado": None}
TIPOS = {".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".svg": "image/svg+xml",
         ".json": "application/json", ".md": "text/markdown"}


def _correr(ia, actualizar):
    def anotar(texto):
        PROGRESO["mensajes"].append(texto)

    base = None
    try:
        base = db.abrir()
        pipeline.mensual(base, ia=ia, actualizar=actualizar, log=anotar)
        PROGRESO["terminado"] = db.ahora()
    except Exception as e:
        traceback.print_exc()
        PROGRESO["error"] = f"{type(e).__name__}: {e}"
    finally:
        if base:
            base.close()
        PROGRESO["corriendo"] = False


def iniciar_corrida(ia=False, actualizar=True):
    with CERROJO:
        if PROGRESO["corriendo"]:
            return False
        PROGRESO.update(corriendo=True, mensajes=[], error=None, terminado=None)
    threading.Thread(target=_correr, args=(ia, actualizar), daemon=True).start()
    return True


def estado_actual(base):
    estado = db.ultima_corrida(base)
    if estado:
        estado["historial"] = informe.seguimiento(base)
    return estado


def simular(base, pedido):
    perfil = comun.config("perfil")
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


class Manejador(BaseHTTPRequestHandler):
    server_version = "Inversor"

    def log_message(self, formato, *args):  # sin ruido en la consola
        pass

    def _enviar(self, codigo, cuerpo, tipo="application/json"):
        datos = cuerpo if isinstance(cuerpo, bytes) else json.dumps(cuerpo, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", f"{tipo}; charset=utf-8")
        self.send_header("Content-Length", str(len(datos)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(datos)

    def _local(self):
        """Rechaza pedidos que no vengan de esta computadora (evita ataques desde otras páginas)."""
        puerto = self.server.server_address[1]
        validos = {f"127.0.0.1:{puerto}", f"localhost:{puerto}"}
        origen = self.headers.get("Origin")
        return (self.headers.get("Host") in validos
                and (origen is None or urlparse(origen).netloc in validos))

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
        if ruta == "/api/progreso":
            return self._enviar(200, PROGRESO)
        if ruta.startswith("/informes/"):
            return self._archivo(comun.INFORMES, ruta[len("/informes/"):])
        return self._archivo(comun.WEB, ruta.lstrip("/") or "index.html")

    def _archivo(self, carpeta, nombre):
        destino = (carpeta / nombre).resolve()
        if not destino.is_relative_to(carpeta.resolve()) or not destino.is_file():
            return self._enviar(404, {"error": "No existe."})
        tipo = TIPOS.get(destino.suffix) or mimetypes.guess_type(destino.name)[0] or "application/octet-stream"
        return self._enviar(200, destino.read_bytes(), tipo)

    def do_POST(self):
        if not self._local() or self.headers.get_content_type() != "application/json":
            return self._enviar(403, {"error": "Pedido no permitido."})
        try:
            largo = int(self.headers.get("Content-Length") or 0)
            if largo > 100_000:
                raise ValueError("Pedido demasiado grande.")
            pedido = json.loads(self.rfile.read(largo) or b"{}")
            if self.path == "/api/actualizar":
                iniciado = iniciar_corrida(bool(pedido.get("ia")), pedido.get("actualizar", True) is not False)
                return self._enviar(202 if iniciado else 409, {"iniciado": iniciado})
            base = db.abrir()
            try:
                if self.path == "/api/simular":
                    return self._enviar(200, simular(base, pedido))
                if self.path == "/api/aprobar":
                    return self._enviar(200, {"aprobada": db.aprobar(base, int(pedido["corrida"]))})
            finally:
                base.close()
            return self._enviar(404, {"error": "No existe."})
        except (ValueError, KeyError, TypeError) as e:
            return self._enviar(400, {"error": str(e)})
        except Exception as e:
            traceback.print_exc()
            return self._enviar(500, {"error": f"{type(e).__name__}: {e}"})


def servir(puerto=8765, abrir_navegador=True):
    for candidato in range(puerto, puerto + 10):
        try:
            servidor = ThreadingHTTPServer(("127.0.0.1", candidato), Manejador)
            break
        except OSError:
            continue
    else:
        raise SystemExit("No hay un puerto libre.")
    servidor.daemon_threads = True
    direccion = f"http://127.0.0.1:{servidor.server_address[1]}"
    print(f"Inversor abierto en {direccion}")
    print("Deja esta ventana abierta mientras lo usas. Para cerrar: Ctrl+C.")
    if abrir_navegador:
        threading.Timer(0.6, webbrowser.open, (direccion,)).start()
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nCerrado.")
