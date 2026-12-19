"""Formas estrictas de lo que entrega la IA en el estudio económico (módulo, síntesis del jefe, revisión del comité)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Nivel3 = Literal["baja", "media", "alta"]
EstadoModulo = Literal["mejora", "estable", "empeora", "incierto"]
Canal = Literal["tasas", "tipo_de_cambio", "expectativas", "fiscal", "externo", "precios_relativos", "actividad"]
Clase = Literal["mercado_amplio", "tecnologia_ia", "energia", "refugio", "bonos_usd", "pesos"]
Efecto = Literal["favorece", "neutral", "perjudica", "incierto"]
Verosimilitud = Literal["mas_probable", "posible", "poco_probable"]
NombreEscenario = Literal["base", "favorable", "adverso"]
CLASES: tuple[str, ...] = ("mercado_amplio", "tecnologia_ia", "energia", "refugio", "bonos_usd", "pesos")


class _Estricto(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Mecanismo(_Estricto):
    """Una relación causal con su evidencia: sin marca `{{est.*}}` no hay argumento."""

    causa: str = Field(min_length=20, max_length=300)
    efecto: str = Field(min_length=20, max_length=300)
    canal: Canal
    evidencia: list[str] = Field(min_length=1, max_length=5)


class ModuloEstudio(_Estricto):
    modulo: str = Field(pattern=r"^M[1-8]$")
    titulo: str = Field(min_length=3, max_length=80)
    tendencia: EstadoModulo
    conviccion: Nivel3
    diagnostico: str = Field(min_length=150, max_length=2600)
    mecanismos: list[Mecanismo] = Field(min_length=2, max_length=5)
    riesgos: list[str] = Field(min_length=1, max_length=4)
    que_cambiaria_el_cuadro: list[str] = Field(min_length=1, max_length=4)
    brechas_de_datos: list[str] = Field(max_length=4)


class Escenario(_Estricto):
    nombre: NombreEscenario
    verosimilitud: Verosimilitud
    narrativa: str = Field(min_length=40, max_length=900)
    disparadores: list[str] = Field(min_length=1, max_length=4)


class ImpactoClase(_Estricto):
    clase: Clase
    h3: Efecto
    h6: Efecto
    h12: Efecto
    motivo: str = Field(min_length=10, max_length=300)


class SintesisEstudio(_Estricto):
    tesis_central: str = Field(min_length=150, max_length=2600)
    interacciones: list[Mecanismo] = Field(min_length=2, max_length=6)
    escenarios: list[Escenario] = Field(min_length=3, max_length=3)
    por_clase: list[ImpactoClase] = Field(min_length=6, max_length=6)
    que_vigilar: list[str] = Field(min_length=1, max_length=6)
    limites: list[str] = Field(min_length=1, max_length=5)

    @field_validator("por_clase")
    @classmethod
    def _una_por_clase(cls, v: list[ImpactoClase]) -> list[ImpactoClase]:
        if {x.clase for x in v} != set(CLASES):
            raise ValueError("Hace falta exactamente una fila por cada clase de activo.")
        return v

    @model_validator(mode="after")
    def _escenarios(self) -> SintesisEstudio:
        if {e.nombre for e in self.escenarios} != {"base", "favorable", "adverso"}:
            raise ValueError("Los escenarios tienen que ser base, favorable y adverso.")
        if sum(e.verosimilitud == "mas_probable" for e in self.escenarios) != 1:
            raise ValueError("Tiene que haber un solo escenario «más probable».")
        return self


class ObjecionComite(_Estricto):
    modulo: str = Field(max_length=12)
    tipo: Literal["evidencia", "logica", "sesgo", "omision", "coherencia"]
    detalle: str = Field(min_length=10, max_length=300)


class RevisionEstudio(_Estricto):
    veredicto: Literal["aprobar", "observar"]
    objeciones: list[ObjecionComite] = Field(max_length=8)
