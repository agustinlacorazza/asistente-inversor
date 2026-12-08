"""Cliente HTTP con reintentos y copia local de respaldo por ejecución (sin estado global mutable)."""

import hashlib
import json
import time
import urllib.error
import urllib.request

from inversor.nucleo import rutas


class ErrorFuente(Exception):
    pass


def pedir(url, cuerpo=None, intentos=3, usar_copia=True, viejos=None):
    """GET (o POST con `cuerpo`) que devuelve JSON. Si falla, usa la última respuesta guardada."""
    clave = hashlib.sha1((url + str(cuerpo)).encode()).hexdigest()
    copia = rutas.DATOS / "cache" / f"{clave}.json"
    cabeceras = {"User-Agent": "Mozilla/5.0 (inversor-local)"}
    if cuerpo is not None:
        cabeceras["Content-Type"] = "application/json"
    datos = None if cuerpo is None else json.dumps(cuerpo).encode()
    error = None
    for intento in range(intentos):
        try:
            pedido = urllib.request.Request(url, data=datos, headers=cabeceras)
            with urllib.request.urlopen(pedido, timeout=30) as r:
                respuesta = json.loads(r.read().decode("utf-8"))
            if usar_copia:
                copia.parent.mkdir(parents=True, exist_ok=True)
                copia.write_text(json.dumps(respuesta), encoding="utf-8")
            return respuesta
        except urllib.error.HTTPError as e:
            error = e
            if e.code < 500 and e.code != 429:
                break
        except (OSError, ValueError) as e:
            error = e
        time.sleep(1.5 * (intento + 1))
    if usar_copia and copia.exists():
        if viejos is not None:
            viejos.append(url)
        return json.loads(copia.read_text(encoding="utf-8"))
    raise ErrorFuente(f"{url}: {error}")
