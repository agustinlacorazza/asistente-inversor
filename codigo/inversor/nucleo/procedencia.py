"""Trazabilidad y procedencia obligatoria de datos de mercado y cálculos."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Generic, TypeVar

T = TypeVar("T")


@dataclass(frozen=True, slots=True)
class Procedencia:
    """Origen verificable de un dato o resultado derivado."""

    fuente: str
    referencia: str
    fecha_dato: date | None = None
    obtenido: datetime | None = None
    metodo: str = "directo"
    insumos: tuple[Procedencia, ...] = ()


@dataclass(frozen=True, slots=True)
class Dato(Generic[T]):
    """Valor tipado acompañado por su procedencia."""

    valor: T
    procedencia: Procedencia
