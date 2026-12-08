"""Cliente de cauciones en pesos de BYMA."""

from inversor.adaptadores.fuentes.http import pedir

BYMA = "https://open.bymadata.com.ar/vanoms-be-core/rest/api/bymadata/free/"


def caucion(viejos=None):
    """[(días, TNA %)] de cauciones en pesos con operaciones. Vacío con el mercado cerrado."""
    r = pedir(BYMA + "cauciones", cuerpo={"excludeZeroPxAndQty": False}, usar_copia=False, intentos=2, viejos=viejos)
    filas = r["data"] if isinstance(r, dict) else r
    salida = []
    for f in filas:
        tasa = f.get("trade") or f.get("closingPrice")
        if f.get("symbol", "").startswith("PESOS") and f.get("daysToMaturity", 0) > 0 and tasa:
            salida.append((f["daysToMaturity"], tasa))
    return sorted(salida)
