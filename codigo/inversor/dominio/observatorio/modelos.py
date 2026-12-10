"""Modelos Pydantic estrictos de salida de la IA del Observatorio (`15/06` §1)."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

Direccion = Literal["positivo", "negativo", "mixto", "neutral"]
TipoHecho = Literal[
    "dato_oficial",
    "decision",
    "anuncio",
    "declaracion",
    "expectativa",
    "analisis_de_terceros",
    "rumor",
]
Nivel3 = Literal["baja", "media", "alta"]
EstadoEje = Literal["mejora", "estable", "empeora", "incierto"]
Clase = Literal["mercado_amplio", "tecnologia_ia", "energia", "refugio", "bonos_usd", "pesos"]


class _ModeloEstricto(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Cita(_ModeloEstricto):
    doc: str = Field(pattern=r"^D[0-9a-fA-F]{1,12}$")
    texto: str = Field(min_length=8, max_length=200)


class CitaEnriquecida(_ModeloEstricto):
    doc: str
    fuente: str
    oficial: bool
    fecha: str | None
    titulo: str
    url: str | None
    texto: str


class Efecto(_ModeloEstricto):
    direccion: Direccion
    sobre: str = Field(max_length=20)


class HechoCrudo(_ModeloEstricto):
    afirmacion: str = Field(min_length=10, max_length=240)
    tipo: TipoHecho
    actores: list[str] = Field(max_length=5)
    efecto: Efecto
    citas: list[Cita] = Field(min_length=1, max_length=3)
    confianza: Nivel3


class HechosEje(_ModeloEstricto):
    """Herramienta `entregar_hechos` para lectores por eje."""

    eje: str
    hechos: list[HechoCrudo] = Field(max_length=8)
    sin_novedades: bool


class HechoValidado(_ModeloEstricto):
    codigo: str
    eje: str
    afirmacion: str
    tipo: TipoHecho
    actores: list[str]
    efecto: Efecto
    confianza: Nivel3
    fuentes_distintas: int
    citas: list[CitaEnriquecida]


class EjeTesis(_ModeloEstricto):
    eje: str
    estado: EstadoEje
    conviccion: Nivel3
    lectura: str = Field(max_length=500)
    a_favor: list[str] = Field(max_length=3)
    en_contra: list[str] = Field(max_length=3)
    cambiaria_mi_vision: str = Field(max_length=200)


class Implicancia(_ModeloEstricto):
    clase: Clase
    efecto: Literal["favorece", "neutral", "perjudica"]
    por_que: str = Field(max_length=200)


class Escenario(_ModeloEstricto):
    nombre: Literal["base", "favorable", "adverso"]
    verosimilitud: Literal["mas_probable", "posible", "poco_probable"]
    narrativa: str = Field(max_length=600)
    disparadores: list[str] = Field(max_length=3)
    implicancias: list[Implicancia] = Field(max_length=6)


class SenalPropuesta(_ModeloEstricto):
    serie: str = Field(pattern=r"^(ar|mundo)\.[a-z0-9_]+$")
    condicion: Literal["sube", "baja"]
    magnitud: Literal["leve", "moderada", "fuerte"]
    plazo_dias: Literal[30, 60, 90]
    escenario: Literal["base", "favorable", "adverso"]
    descripcion: str = Field(max_length=160)


class CambioTesis(_ModeloEstricto):
    eje: str
    antes: str = Field(max_length=120)
    ahora: str = Field(max_length=120)
    por_que: str = Field(max_length=240)


class Panorama(_ModeloEstricto):
    nacional: str = Field(max_length=900)
    internacional: str = Field(max_length=900)


class Tesis(_ModeloEstricto):
    """Herramienta `entregar_tesis` para el pensador económico."""

    panorama: Panorama
    ejes: list[EjeTesis] = Field(max_length=17)
    escenarios: list[Escenario] = Field(min_length=3, max_length=3)
    senales: list[SenalPropuesta] = Field(min_length=3, max_length=8)
    cambios_vs_anterior: list[CambioTesis] = Field(max_length=5)
    incertidumbres: list[str] = Field(max_length=5)
    autocritica: str = Field(max_length=400)


class ObservacionTesis(_ModeloEstricto):
    tipo: Literal[
        "contradiccion_con_datos",
        "evidencia_debil",
        "eje_ignorado",
        "sesgo_de_confirmacion",
        "senal_no_medible",
        "escenarios_sin_contraste",
    ]
    eje: str | None
    detalle: str = Field(max_length=240)


class RevisionTesis(_ModeloEstricto):
    """Herramienta `revisar_tesis` para el crítico de la tesis."""

    veredicto: Literal["aprobar", "observar"]
    observaciones: list[ObservacionTesis] = Field(max_length=6)


def _resolver_nodo_esquema(nodo: Any, defs: dict[str, Any]) -> Any:
    if not isinstance(nodo, dict):
        return nodo
    if "$ref" in nodo:
        clave = str(nodo["$ref"]).split("/")[-1]
        base = dict(defs.get(clave) or {})
        return _resolver_nodo_esquema(base, defs)

    salida: dict[str, Any] = {}
    for k, v in nodo.items():
        if k in ("$defs", "title"):
            continue
        if k == "properties" and isinstance(v, dict):
            props = {pk: _resolver_nodo_esquema(pv, defs) for pk, pv in v.items()}
            salida["properties"] = props
            salida["required"] = list(props.keys())
            salida["additionalProperties"] = False
        elif k == "items" and isinstance(v, dict):
            salida["items"] = _resolver_nodo_esquema(v, defs)
        elif k == "anyOf" and isinstance(v, list):
            salida["anyOf"] = [_resolver_nodo_esquema(item, defs) for item in v]
        else:
            salida[k] = v
    return salida


def esquema_strict_de_modelo(modelo: type[BaseModel]) -> dict[str, Any]:
    """Genera JSON Schema estricto sin `$defs` ni `$ref`, apto para tool-calling."""
    crudo = modelo.model_json_schema()
    defs = dict(crudo.get("$defs") or {})
    resuelto = _resolver_nodo_esquema(crudo, defs)
    assert isinstance(resuelto, dict)
    return resuelto
