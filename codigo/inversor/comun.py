"""Rutas, configuración, fechas y formato. No depende de ningún otro módulo del paquete."""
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


def config(nombre):
    return json.loads((CONFIG / f"{nombre}.json").read_text(encoding="utf-8"))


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
