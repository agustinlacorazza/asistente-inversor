"""Cliente de estadísticas del BCRA."""

from inversor.adaptadores.fuentes.http import pedir
from inversor.nucleo.fechas import a_fecha

BCRA = "https://api.bcra.gob.ar/estadisticas/v4.0/monetarias"


def bcra(variable, desde, viejos=None):
    salida, desplazamiento = [], 0
    while True:
        r = pedir(f"{BCRA}/{variable}?desde={desde}&limit=3000&offset={desplazamiento}", viejos=viejos)
        detalle = r["results"][0]["detalle"] if r.get("results") else []
        salida += [(a_fecha(x["fecha"]), float(x["valor"])) for x in detalle]
        desplazamiento += len(detalle)
        if not detalle or desplazamiento >= r["metadata"]["resultset"]["count"]:
            return sorted(salida)
