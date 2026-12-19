"""Modelo de `estudio_economico.json`: las series macro que el sistema baja solo."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class _Modelo(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SerieMacro(_Modelo):
    clave: str = Field(pattern=r"^macro:[a-z0-9_]+$")
    fuente: Literal["BLS", "datos.gob.ar"]
    id: str = Field(min_length=3)
    nombre: str = Field(min_length=3)
    unidad: str
    frecuencia: Literal["mensual", "trimestral", "anual"]
    anios_historia: int = Field(ge=1, le=20)


class CatalogoEstudio(_Modelo):
    version: int = Field(ge=1)
    nota: str | None = Field(default=None, alias="_nota")
    series_macro: list[SerieMacro] = Field(min_length=1)

    @model_validator(mode="after")
    def _claves_unicas(self) -> CatalogoEstudio:
        claves = [s.clave for s in self.series_macro]
        if len(claves) != len(set(claves)):
            raise ValueError("Hay series macro repetidas en estudio_economico.json.")
        return self
