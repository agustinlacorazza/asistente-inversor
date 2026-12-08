"""Rutas, configuración, fechas y formato. No depende de ningún otro módulo del paquete."""

import hashlib
import json
import os
from bisect import bisect_right
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
CONFIG = RAIZ / "codigo" / "config"
SOFTWARE = RAIZ / "software"
WEB = SOFTWARE / "web"
DATOS = Path(os.environ.get("INVERSOR_DATOS") or SOFTWARE / "datos")
INFORMES = Path(os.environ.get("INVERSOR_INFORMES") or SOFTWARE / "informes")
BUENOS_AIRES = timezone(timedelta(hours=-3))


def huella_codigo(carpeta=None):
    """Cambia cuando cambia el código Python: reconoce un programa abierto antes de actualizar."""
    resumen = hashlib.sha256()
    for ruta in sorted((carpeta or Path(__file__).parent).glob("*.py")):
        resumen.update(ruta.name.encode("utf-8") + b"\0" + ruta.read_bytes())
    return resumen.hexdigest()[:16]


def config(nombre):
    return json.loads((CONFIG / f"{nombre}.json").read_text(encoding="utf-8"))


def _superponer(base, encima):
    """Fusión por claves: los objetos se combinan; el resto (y los instrumentos de cada clase) se reemplaza."""
    salida = dict(base)
    for clave, valor in encima.items():
        previo = salida.get(clave)
        if clave == "vehiculos" and isinstance(previo, dict) and isinstance(valor, dict):
            salida[clave] = {**previo, **valor}
        elif isinstance(previo, dict) and isinstance(valor, dict):
            salida[clave] = _superponer(previo, valor)
        else:
            salida[clave] = valor
    return salida


def perfil():
    """El perfil de ejemplo (`config/perfil.json`) con lo que cargó el usuario encima.

    El archivo del usuario vive fuera de git y solo necesita las claves que cambia."""
    ejemplo = config("perfil")
    ruta = DATOS / "perfil_usuario.json"
    if not ruta.is_file():
        return ejemplo
    try:
        propio = json.loads(ruta.read_text(encoding="utf-8-sig"))  # el Bloc de notas puede agregar BOM
    except (OSError, ValueError) as e:
        raise ValueError(f"No se pudo leer tu perfil ({ruta}): {e}") from e
    if not isinstance(propio, dict):
        raise ValueError(f"Tu perfil ({ruta}) tiene que ser un objeto JSON.")
    return _superponer(ejemplo, {"es_ejemplo": False, **propio})


def hoy():
    return datetime.now(BUENOS_AIRES).date()


def valor_en(serie, dia, tolerancia=10):
    """Último valor de [(fecha, valor)] en `dia` o antes; None si es más viejo que `tolerancia` días."""
    i = bisect_right(serie, (dia, float("inf")))
    if i == 0 or (dia - serie[i - 1][0]).days > tolerancia:
        return None
    return serie[i - 1][1]


def variacion(serie, dias, tolerancia=10):
    """Cambio relativo entre el último dato y el de `dias` antes."""
    if not serie:
        return None
    ultima, valor = serie[-1]
    antes = valor_en(serie, ultima - timedelta(days=dias), tolerancia)
    return valor / antes - 1 if antes else None


def sumar_meses(dia, meses):
    total = dia.year * 12 + dia.month - 1 + meses
    anio, mes = divmod(total, 12)
    ultimo = (date(anio + (mes == 11), (mes + 1) % 12 + 1, 1) - timedelta(days=1)).day
    return date(anio, mes + 1, min(dia.day, ultimo))


def a_fecha(texto):
    return date.fromisoformat(texto[:10])


def num(x, dec=0):
    """Formato argentino: 1.234,56."""
    if x is None:
        return "s/d"
    return f"{x:,.{dec}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def pct(x, signo=False, dec=1):
    """`x` en tanto por uno."""
    if x is None:
        return "s/d"
    return ("+" if signo and x > 0 else "") + num(100 * x, dec) + "%"
