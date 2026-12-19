"""Control de `robots.txt` con caché de 24 horas en `respuestas_fuente` (`15/01` §7)."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

from inversor.adaptadores.fuentes.http import ClienteHttp, _clave_cache, _parsear_dt
from inversor.nucleo.errores import ErrorNoticias, HostNoPermitido
from inversor.nucleo.fechas import ahora_utc

AGENTE_ROBOTS = "Inversor"
_VENTANA_ROBOTS = timedelta(hours=24)


def puede_descargar(
    cliente: ClienteHttp,
    url_pagina: str,
    *,
    host_permitidos: Sequence[str] | None = None,
    ahora: datetime | None = None,
) -> bool:
    """Consulta `robots.txt` del host (caché 24 h): 404 permite, 5xx o `Disallow` prohíbe."""
    return evaluar(cliente, url_pagina, host_permitidos=host_permitidos, ahora=ahora)[0]


def evaluar(
    cliente: ClienteHttp,
    url_pagina: str,
    *,
    host_permitidos: Sequence[str] | None = None,
    ahora: datetime | None = None,
) -> tuple[bool, str]:
    """Igual que `puede_descargar`, pero devuelve también el motivo legible cuando no se puede (`""` si se puede)."""
    partes = urlsplit(url_pagina.strip())
    host = (partes.hostname or "").lower()
    if not host or partes.scheme.lower() != "https":
        return False, "La dirección tiene que ser https."

    url_robots = f"https://{host}/robots.txt"
    ahora_ref = ahora or ahora_utc(getattr(cliente, "_reloj", None))
    if ahora_ref.tzinfo is None:
        ahora_ref = ahora_ref.replace(tzinfo=timezone.utc)

    clave = _clave_cache("GET", url_robots, None)
    previo = cliente._leer_cache(clave)
    cuerpo_bytes: bytes | None = None
    if previo is not None:
        obtenido_prev = _parsear_dt(previo.get("obtenido"))
        if obtenido_prev is not None and (ahora_ref - obtenido_prev) < _VENTANA_ROBOTS:
            cuerpo_bytes = bytes(previo["cuerpo"])

    if cuerpo_bytes is None:
        permitidos = tuple(dict.fromkeys([*(host_permitidos or ()), host]))
        try:
            res = cliente.solicitar_bytes(
                url_robots,
                fuente=f"robots:{host}",
                host_permitidos=permitidos,
                tipos_contenido=("text/",),
                usar_copia=True,
                intentos=1,
                max_bytes=256 * 1024,
                condicional=True,
            )
            cuerpo_bytes = res.datos
        except HostNoPermitido:
            return False, f"El host {host} no está permitido para pedir su robots.txt."
        except ErrorNoticias as exc:
            if "HTTP 404" in str(exc):
                return True, ""
            return False, (
                f"No se pudo comprobar el robots.txt de {host} ({str(exc)[:120]}); sin esa comprobación no se descarga."
            )

    texto = cuerpo_bytes.decode("utf-8", errors="replace")
    rp = RobotFileParser()
    rp.parse(texto.splitlines())
    if rp.can_fetch(AGENTE_ROBOTS, url_pagina):
        return True, ""
    return False, f"El robots.txt de {host} no autoriza descargar {urlsplit(url_pagina.strip()).path or '/'}."
