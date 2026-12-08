"""Contratos base para adaptadores de fuentes externas."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Protocol

from inversor.nucleo.procedencia import Procedencia


@dataclass(frozen=True, slots=True)
class PedidoFuente:
    """Solicitud normalizada hacia una fuente externa."""

    serie: str
    simbolo: str
    desde: date | None = None
    completo: bool = False


@dataclass(frozen=True, slots=True)
class ResultadoFuente:
    """Datos validados devueltos por una fuente con trazabilidad completa."""

    series: dict[str, Sequence[tuple[date, float]]] = field(default_factory=dict)
    fotos: dict[str, Any] = field(default_factory=dict)
    procedencia: Procedencia | None = None
    bytes_descargados: int = 0
    desde_copia: bool = False
    obtenido: datetime | None = None


class AdaptadorFuente(Protocol):
    """Protocolo común para las fuentes externas."""

    nombre: str

    def descargar(self, pedido: PedidoFuente, http: Any) -> ResultadoFuente: ...
