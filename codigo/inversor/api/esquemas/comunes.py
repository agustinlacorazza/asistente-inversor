"""Convenciones Pydantic compartidas para `/api/v1` (`16` §2.1)."""

from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Annotated, Any, Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer

T = TypeVar("T")


def _serializar_momento(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _serializar_decimal(val: Decimal) -> str:
    return format(val, "f")


class Modelo(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


Momento = Annotated[datetime, PlainSerializer(_serializar_momento, return_type=str, when_used="json")]
DecimalTexto = Annotated[Decimal, PlainSerializer(_serializar_decimal, return_type=str, when_used="json")]
Fraccion = Annotated[float, Field(ge=-1e6, le=1e6)]
BrokerId = Literal["balanz", "cocos", "iol", "bull", "ppi", "ieb", "otro"]
ProveedorId = Literal["gemini", "claude", "openai", "openrouter", "local"]


class ProcedenciaAPI(Modelo):
    fuente: str
    referencia: str
    fecha_dato: date | None = None
    obtenido: Momento | None = None
    metodo: Literal["directo", "calculado", "copia_local", "usuario", "citado"]
    insumos: list[ProcedenciaAPI] = Field(default_factory=list)


class Cifra(Modelo, Generic[T]):
    valor: T | None
    procedencia: ProcedenciaAPI


def a_momento(valor: Any) -> datetime | None:
    if valor is None or valor == "":
        return None
    if isinstance(valor, datetime):
        return valor if valor.tzinfo is not None else valor.replace(tzinfo=timezone.utc)
    if isinstance(valor, date):
        return datetime(valor.year, valor.month, valor.day, tzinfo=timezone.utc)
    texto = str(valor).strip()
    if not texto:
        return None
    try:
        dt = datetime.fromisoformat(texto.replace("Z", "+00:00"))
        return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        pass
    for fmt in ("%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M", "%d/%m/%Y"):
        try:
            return datetime.strptime(texto, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def proc_defecto(
    fuente: str, referencia: str, fecha_dato: date | None = None, metodo: str = "calculado"
) -> ProcedenciaAPI:
    return ProcedenciaAPI(
        fuente=fuente,
        referencia=referencia,
        fecha_dato=fecha_dato,
        obtenido=None,
        metodo=metodo,  # type: ignore[arg-type]
        insumos=[],
    )
