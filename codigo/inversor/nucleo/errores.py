"""Jerarquía única de errores de Inversor."""

from __future__ import annotations


class ErrorInversor(Exception):
    """Error base del sistema."""


class ErrorDatos(ErrorInversor):
    """Inconsistencia de datos de mercado, monedas o cálculos."""


class ErrorFuente(ErrorInversor):
    """Falla al descargar o interpretar una fuente externa."""


class ErrorConfiguracion(ErrorInversor, ValueError):
    """Error de configuración en perfil, universo, bonos o planes."""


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
