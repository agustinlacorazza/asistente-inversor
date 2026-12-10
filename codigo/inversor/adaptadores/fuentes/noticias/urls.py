"""Normalización, canonización y validación de URLs de noticias y comunicados (`15/01` §5.1, S-33, S-38)."""

from __future__ import annotations

import hashlib
import ipaddress
import socket
from collections.abc import Sequence
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from inversor.nucleo.errores import HostNoPermitido

_PARAMETROS_SEGUIMIENTO = frozenset({"fbclid", "gclid", "mc_cid", "mc_eid", "ref", "cmpid", "ito"})
_RED_CGNAT = ipaddress.ip_network("100.64.0.0/10")


def host_de_url(url: str) -> str:
    """Devuelve el host en minúsculas de una URL, o cadena vacía si es inválida."""
    try:
        return (urlsplit(url.strip()).hostname or "").lower()
    except ValueError:
        return ""


def canonizar_url(url: str) -> str:
    """Normaliza esquema y host en minúsculas, ordena parámetros limpios y quita fragmentos."""
    partes = urlsplit(url.strip())
    esquema = partes.scheme.lower()
    host = (partes.hostname or "").lower()
    try:
        puerto = partes.port
    except ValueError as exc:
        raise ValueError("URL con puerto inválido.") from exc

    netloc = host
    if puerto is not None and not ((esquema == "https" and puerto == 443) or (esquema == "http" and puerto == 80)):
        netloc = f"{host}:{puerto}"

    ruta = partes.path or "/"
    query_filtrada = [
        (k, v)
        for k, v in parse_qsl(partes.query, keep_blank_values=True)
        if not k.lower().startswith("utm_") and k.lower() not in _PARAMETROS_SEGUIMIENTO
    ]
    query_filtrada.sort(key=lambda par: (par[0], par[1]))
    query = urlencode(query_filtrada, doseq=True)
    return urlunsplit((esquema, netloc, ruta, query, ""))


def huella_url(url_canonica: str) -> str:
    """SHA-256 en hexadecimal de la URL canónica."""
    return hashlib.sha256(url_canonica.encode("utf-8")).hexdigest()


def es_enlace_pdf(url: str) -> bool:
    """Indica si la ruta de la URL termina en `.pdf` (sin importar mayúsculas)."""
    try:
        return urlsplit(url.strip()).path.lower().endswith(".pdf")
    except ValueError:
        return False


def validar_url_en_hosts(
    url: str,
    host_permitidos: Sequence[str],
    *,
    exigir_https: bool = True,
) -> str:
    """Comprueba https, puerto 443 (sin credenciales embebidas) y host en `host_permitidos` (S-33)."""
    try:
        partes = urlsplit(url.strip())
    except ValueError as exc:
        raise HostNoPermitido("Dirección URL mal formada.") from exc

    esquema = partes.scheme.lower()
    if exigir_https and esquema != "https":
        raise HostNoPermitido(f"Esquema no permitido ({esquema or 'vacío'}); solo se permite https.")
    if partes.username or partes.password:
        raise HostNoPermitido("La dirección no puede incluir usuario ni contraseña.")
    try:
        puerto = partes.port
    except ValueError as exc:
        raise HostNoPermitido("Puerto inválido en la URL.") from exc
    if exigir_https and puerto not in (None, 443):
        raise HostNoPermitido(f"Puerto {puerto} no permitido; solo se admite 443.")

    host = (partes.hostname or "").lower()
    permitidos = {h.lower() for h in host_permitidos}
    if not host or host not in permitidos:
        raise HostNoPermitido(f"El host '{host or '?'}' está fuera de host_permitidos.")
    return url


def _ip_no_publica(ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
        or (ip_obj.version == 4 and ip_obj in _RED_CGNAT)
    )


def validar_url_publica_https(url: str) -> str:
    """Fuente propia (DO-08, S-38): solo `https`, host público (nunca loopback/privado/CGNAT/reservado)."""
    try:
        partes = urlsplit(url.strip())
    except ValueError as exc:
        raise HostNoPermitido("Dirección URL mal formada.") from exc
    if partes.scheme != "https":
        raise HostNoPermitido(f"Esquema no permitido ({partes.scheme or 'vacío'}); solo se permite https.")
    if partes.username or partes.password:
        raise HostNoPermitido("La dirección no puede incluir usuario ni contraseña.")
    try:
        puerto = partes.port
    except ValueError as exc:
        raise HostNoPermitido("Puerto inválido en la URL.") from exc
    if puerto not in (None, 443):
        raise HostNoPermitido(f"Puerto {puerto} no permitido; solo se admite 443.")
    host = (partes.hostname or "").strip().lower()
    if not host:
        raise HostNoPermitido("Falta el host en la URL.")
    try:
        ip_obj_host = ipaddress.ip_address(host)
    except ValueError:
        ip_obj_host = None
    if ip_obj_host is not None and _ip_no_publica(ip_obj_host):
        raise HostNoPermitido(f"La dirección '{host}' no es un host público.")
    try:
        direcciones = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise HostNoPermitido(f"No se pudo resolver el host '{host}': {exc}") from exc
    if not direcciones:
        raise HostNoPermitido(f"El host '{host}' no resolvió a ninguna dirección.")
    for _, _, _, _, sockaddr in direcciones:
        ip_str = str(sockaddr[0]).split("%", 1)[0]
        if _ip_no_publica(ipaddress.ip_address(ip_str)):
            raise HostNoPermitido(f"El host '{host}' resuelve a una dirección no pública ({ip_str}).")
    return url


def clasificar_enlace(raw_url: str, *, oficial: bool) -> tuple[str, bool, list[str]] | None:
    """Clasifica el enlace de un ítem: `(url_canonica, url_segura, marcas)` o `None` si se descarta."""
    bruta = (raw_url or "").strip()
    if not bruta:
        return None
    try:
        partes = urlsplit(bruta)
    except ValueError:
        return None
    esquema = partes.scheme.lower()
    if not partes.hostname or esquema not in ("https", "http"):
        return None
    try:
        puerto = partes.port
    except ValueError:
        return None
    if esquema == "http" and not oficial:
        return None
    if esquema == "https" and puerto not in (None, 443):
        return None

    canon = canonizar_url(bruta)
    marcas: list[str] = []
    url_segura = esquema == "https"
    if not url_segura:
        marcas.append("inseguro")
    if es_enlace_pdf(canon):
        marcas.append("pdf")
    return canon, url_segura, marcas
