"""Jerarquía única de errores de Inversor."""

from __future__ import annotations


class ErrorInversor(Exception):
    """Error base del sistema."""


class ErrorDatos(ErrorInversor):
    """Inconsistencia de datos de mercado, monedas o cálculos."""


class ErrorFuente(ErrorInversor):
    """Falla al descargar o interpretar una fuente externa."""


class ErrorNoticias(ErrorFuente):
    """Falla de una fuente de noticias. El mensaje nunca lleva contenido del documento (`15/06` §6)."""

    codigo = "observatorio_error"


class XmlRechazado(ErrorNoticias):
    """El XML del feed se rechazó por las defensas de `15/01` §4 (DOCTYPE, tamaño, forma, profundidad)."""

    codigo = "observatorio_xml_rechazado"


class ExpatVieja(ErrorNoticias):
    """La biblioteca expat instalada es anterior a la mínima exigida: no se analiza ningún XML."""

    codigo = "observatorio_expat_vieja"


class HostNoPermitido(ErrorNoticias):
    """El pedido o una redirección salió de `host_permitidos` o de https/443 (S-33)."""

    codigo = "observatorio_host_no_permitido"


class RobotsProhibe(ErrorNoticias):
    """`robots.txt` no permite bajar la página pedida."""

    codigo = "observatorio_robots_prohibe"


class ErrorConfiguracion(ErrorInversor, ValueError):
    """Error de configuración en perfil, universo, bonos o planes."""


class FuenteNoEsFeed(ErrorConfiguracion):
    """La dirección de una fuente propia responde, pero es una página HTML y no un feed RSS o Atom."""

    def __init__(self, motivo: str, candidatos: tuple[object, ...] = ()) -> None:
        super().__init__(motivo)
        self.motivo = motivo
        self.candidatos = tuple(candidatos)


class FuenteNoLegible(ErrorConfiguracion):
    """La dirección de una fuente propia no se pudo leer (red, robots.txt, XML rechazado, etc.)."""

    def __init__(self, motivo: str) -> None:
        super().__init__(motivo)
        self.motivo = motivo


class ErrorIA(ErrorInversor):
    """Falla o límite excedido al consultar un proveedor de IA."""

    def __init__(
        self,
        mensaje: str = "",
        *,
        codigo: str = "sin_destino",
        intentos: list[object] | tuple[object, ...] = (),
    ) -> None:
        super().__init__(mensaje)
        self.codigo = codigo
        self.intentos = list(intentos)


class ErrorSecretos(ErrorInversor):
    """Falla al leer o guardar secretos en la bóveda del sistema."""


class ErrorBroker(ErrorInversor):
    """Falla o rechazo en comunicación con un broker."""


class LimiteViolado(ErrorInversor):
    """Violación de un límite operativo, regla o banda de riesgo."""


class Conflicto(ErrorInversor):
    """Conflicto de concurrencia o idempotencia en una operación."""


class CorridaYaAprobada(Conflicto):
    """La corrida ya había sido aprobada previamente."""


class RegistroNoEncontrado(ErrorInversor):
    """Recurso o identificador inexistente en la base."""


class ErrorEsquemaFuturo(ErrorInversor):
    """La base fue actualizada por una versión más nueva de Inversor."""

    def __init__(self, version_base: int, version_soportada: int) -> None:
        self.version_base = int(version_base)
        self.version_soportada = int(version_soportada)
        super().__init__(
            f"Tus datos fueron actualizados por una versión más nueva de Inversor (esquema {self.version_base}). "
            "Instalálos con esa versión o una posterior."
        )


class ErrorActualizacion(ErrorInversor):
    """Error al buscar, descargar o aplicar una actualización."""
