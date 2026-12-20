"""Tarifarios de brokers: un extractor por broker, solo para HTML (G25, B1).

IOL, PPI y el resumen de Bull se descargan con el cliente HTTP común (TLS activo, https/443, sin cookies, tope de
bytes, `robots.txt` respetado, sin datos de la persona). Balanz (JavaScript), Cocos (403 a clientes automáticos) e IEB
(PDF: leerlo exige una dependencia fuera de la lista cerrada, hace falta un ADR) quedan «sin dato» con su motivo y
**no se descargan**. Una lectura nunca lanza: devuelve una `TarifaBroker` con estado `ok`, `sin_dato` o `error`.

La estructura real de las páginas no está verificada (ver `tarifarios_html`): si no se encuentra lo esperado, la lectura
queda «sin dato» con el motivo, nunca con un valor inventado.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import urlsplit

from inversor.adaptadores.fuentes.http import ClienteHttp
from inversor.adaptadores.fuentes.noticias import robots, urls
from inversor.adaptadores.fuentes.tarifarios_html import aplanar, extraer
from inversor.dominio.costos.tarifa_modelos import TarifaBroker
from inversor.nucleo.errores import ErrorFuente, ErrorNoticias, RobotsProhibe
from inversor.nucleo.fechas import Reloj, ahora_ba

_TIPOS_HTML = ("text/html", "application/xhtml+xml")
_MAX_BYTES = 2 * 1024 * 1024
PLAN = "estandar"


@dataclass(frozen=True, slots=True)
class FuenteTarifa:
    broker: str
    nombre: str
    url: str
    legible: bool = True
    ignorar_banderas: bool = False
    motivo_no_legible: str | None = None


FUENTES: dict[str, FuenteTarifa] = {
    "iol": FuenteTarifa("iol", "IOL", "https://www.invertironline.com/tarifas"),
    "ppi": FuenteTarifa("ppi", "PPI", "https://portfoliopersonal.com/Contenido/comisiones"),
    # Bull publica un resumen «orientativo»; la tabla oficial está en un PDF. No se declara qué incluye (ambiguo).
    "bull": FuenteTarifa("bull", "Bull Market", "https://bullmarket.com.ar/aranceles/", ignorar_banderas=True),
    "balanz": FuenteTarifa(
        "balanz",
        "Balanz",
        "https://balanz.com/",
        legible=False,
        motivo_no_legible=(
            "Balanz no tiene una página de tarifas en HTML simple (probablemente se arma con JavaScript): no se baja. "
            "Cargá tu comisión a mano."
        ),
    ),
    "cocos": FuenteTarifa(
        "cocos",
        "Cocos",
        "https://cocos.capital/",
        legible=False,
        motivo_no_legible=(
            "El sitio de Cocos rechaza a los clientes automáticos (HTTP 403): no se baja. Cargá tu comisión a mano."
        ),
    ),
    "ieb": FuenteTarifa(
        "ieb",
        "IEB",
        "https://www.invertirenbolsa.com.ar/",
        legible=False,
        motivo_no_legible=(
            "IEB publica su tarifario en un PDF y leer PDF necesita una dependencia que no está aprobada (hace falta "
            "un ADR): no se baja. Cargá tu comisión a mano."
        ),
    ),
}


def ids_legibles() -> tuple[str, ...]:
    return tuple(b for b, f in FUENTES.items() if f.legible)


def motivo_no_legible(broker: str) -> str | None:
    f = FUENTES.get(broker)
    return f.motivo_no_legible if f else "Broker sin tarifario conocido."


def _decodificar(cuerpo: bytes) -> str:
    try:
        return cuerpo.decode("utf-8")
    except UnicodeDecodeError:
        return cuerpo.decode("latin-1", errors="replace")


def _base(fuente: FuenteTarifa, ahora: datetime, url: str | None = None) -> dict[str, object]:
    return {
        "broker": fuente.broker,
        "plan": PLAN,
        "url": url or fuente.url,
        "descargado_en": ahora.isoformat(timespec="seconds"),
        "fecha_lectura": ahora.date(),
    }


def tarifa_desde_html(
    fuente: FuenteTarifa, cuerpo: bytes | str, *, ahora: datetime, url: str | None = None
) -> TarifaBroker:
    """Extrae la tarifa de un HTML ya descargado (sin red: es lo que usan las pruebas con respuestas grabadas)."""
    html = cuerpo if isinstance(cuerpo, str) else _decodificar(cuerpo)
    ex = extraer(aplanar(html), ignorar_banderas=fuente.ignorar_banderas)
    base = _base(fuente, ahora, url)
    if not any(i.comision_pct is not None or i.tramos for i in ex.instrumentos):
        return TarifaBroker(
            **base,
            estado="sin_dato",
            motivo=(
                f"No se encontró la estructura esperada en la página de {fuente.nombre} (comisiones por tipo de "
                "instrumento): puede haber cambiado. No se usa ningún valor."
            ),
        )
    return TarifaBroker(
        **base,
        estado="ok",
        hash_fragmento=ex.hash_fragmento,
        vigente_desde=ex.vigente_desde,
        orientativo=ex.orientativo,
        instrumentos=ex.instrumentos,
        derechos_mercado=ex.derechos_mercado,
    )


def _fallo(fuente: FuenteTarifa, ahora: datetime, estado: str, motivo: str) -> TarifaBroker:
    return TarifaBroker(**_base(fuente, ahora), estado=estado, motivo=motivo[:300])


def _hosts(url: str) -> list[str]:
    host = (urlsplit(url).hostname or "").lower()
    base = host[4:] if host.startswith("www.") else host
    return sorted({host, base, f"www.{base}"})


def _validador(hosts: list[str]) -> Callable[[str], None]:
    def validar(url: str) -> None:
        urls.validar_url_en_hosts(url, hosts)

    return validar


def leer_tarifa(broker: str, cliente: ClienteHttp, *, reloj: Reloj | None = None) -> TarifaBroker:
    """Descarga y lee la tarifa de `broker`. Nunca lanza: un fallo es una lectura `error` o `sin_dato` con motivo."""
    ahora = ahora_ba(reloj)
    fuente = FUENTES.get(broker)
    if fuente is None:
        return TarifaBroker(
            broker=broker,
            url="",
            descargado_en=ahora.isoformat(timespec="seconds"),
            fecha_lectura=ahora.date(),
            estado="sin_dato",
            motivo="Broker sin tarifario conocido.",
        )
    if not fuente.legible:
        return _fallo(fuente, ahora, "sin_dato", fuente.motivo_no_legible or "No se puede leer.")
    hosts = _hosts(fuente.url)
    try:
        permitido, motivo_robots = robots.evaluar(cliente, fuente.url, host_permitidos=hosts)
        if not permitido:
            raise RobotsProhibe(motivo_robots)
        res = cliente.solicitar_bytes(
            fuente.url,
            fuente=f"tarifario:{broker}",
            host_permitidos=hosts,
            tipos_contenido=_TIPOS_HTML,
            usar_copia=True,
            intentos=2,
            max_bytes=_MAX_BYTES,
            validador_destino=_validador(hosts),
        )
    except RobotsProhibe as exc:
        return _fallo(fuente, ahora, "sin_dato", f"{fuente.nombre}: robots.txt no permite bajar la página. {exc}")
    except (ErrorNoticias, ErrorFuente) as exc:
        return _fallo(fuente, ahora, "error", f"No se pudo bajar la página de {fuente.nombre}: {exc}")
    except Exception as exc:  # noqa: BLE001 - un tarifario caído no puede detener la corrida
        return _fallo(fuente, ahora, "error", f"No se pudo bajar la página de {fuente.nombre} ({type(exc).__name__}).")
    try:
        return tarifa_desde_html(fuente, res.datos, ahora=ahora, url=fuente.url)
    except Exception as exc:  # noqa: BLE001
        return _fallo(
            fuente, ahora, "sin_dato", f"No se pudo leer la página de {fuente.nombre} ({type(exc).__name__})."
        )
