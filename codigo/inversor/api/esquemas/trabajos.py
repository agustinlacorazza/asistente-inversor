"""Esquemas Pydantic de trabajos en dos carriles y eventos SSE (`16` §2.3)."""

from __future__ import annotations

from enum import StrEnum
from typing import Any, Literal

from pydantic import Field

from inversor.aplicacion.modelos_ia import SeccionIA, TipoTarea

from .comunes import Fraccion, Modelo, Momento, ProveedorId, a_momento


class TipoTrabajo(StrEnum):
    INFORME_MENSUAL = "informe_mensual"
    PLANES = "planes"
    ACTUALIZAR_DATOS = "actualizar_datos"
    INGESTA_NOTICIAS = "ingesta_noticias"
    ANALISIS_IA = "analisis_ia"
    CONSULTA_IA = "consulta_ia"
    LECTURA_OBSERVATORIO = "lectura_observatorio"


class Carril(StrEnum):
    CALCULO = "calculo"
    IA = "ia"


class EstadoTrabajo(StrEnum):
    EN_COLA = "en_cola"
    CORRIENDO = "corriendo"
    TERMINADO = "terminado"
    FALLIDO = "fallido"
    CANCELADO = "cancelado"
    INTERRUMPIDO = "interrumpido"
    COLGADO = "colgado"


class Paso(StrEnum):
    RESPALDO = "respaldo"
    DESCARGA = "descarga"
    TARIFAS = "tarifas"
    CALIDAD = "calidad"
    METRICAS = "metricas"
    REGLAS = "reglas"
    CARTERA = "cartera"
    PROYECCION = "proyeccion"
    PLANES = "planes"
    GUARDADO = "guardado"


class TipoEvento(StrEnum):
    PASO = "paso"
    DETALLE = "detalle"
    AVISO = "aviso"
    SECCION_LISTA = "seccion_lista"
    PROPUESTA_LISTA = "propuesta_lista"
    FIN = "fin"
    LATIDO = "latido"
    IA_AVANCE = "ia_avance"


class OpcionesInforme(Modelo):
    descargar: bool = True
    ia: ProveedorId | None = None
    reutilizar_analistas: bool = False
    fuente: str | None = Field(default=None, max_length=60)
    completo: bool | None = None


class PedidoTrabajo(Modelo):
    tipo: Literal["informe_mensual", "planes", "actualizar_datos", "ingesta_noticias"]
    opciones: OpcionesInforme = OpcionesInforme()


class PedidoAnalisis(Modelo):
    proveedor: ProveedorId | None = None
    reutilizar_analistas: bool = False
    forzar: bool = False


class TrabajoCreado(Modelo):
    trabajo_id: str
    analisis_trabajo_id: str | None = None


class DatosPaso(Modelo):
    estado: Literal["empieza", "termina", "fallido", "omitido"]
    duracion_ms: int | None = None


class DatosDetalle(Modelo):
    texto: str = Field(max_length=200)
    avance: Fraccion | None = None
    metricas: dict[str, int | float | str] = Field(default_factory=dict)


class DatosLatido(Modelo):
    espera: str
    transcurrido_ms: int
    esperado_ms: int | None = None


class DatosAviso(Modelo):
    texto: str = Field(max_length=300)
    nivel: Literal["info", "aviso", "error"]
    codigo: str | None = None


class EtapaLineaTiempoAPI(Modelo):
    id: str
    etiqueta: str
    orden: int
    estado: Literal["hecha", "en_curso", "pendiente", "fallida", "omitida"]
    pasos_hechos: int
    pasos_totales: int
    duracion_estimada_s: int
    duracion_real_ms: int | None = None


class LineaTiempoIAAPI(Modelo):
    proveedor: str
    modelo: str
    perfil_hardware: str
    origen: Literal["calibrado", "prior_hardware"]
    p50_segundos: int
    p85_segundos: int
    etiqueta_rango: str
    paso_indice: int
    pasos_totales_estimados: int
    progreso_ponderado: float
    eta_p50_segundos: int
    eta_p85_segundos: int
    etiqueta_eta: str
    transcurrido_total_ms: int
    etapas: list[EtapaLineaTiempoAPI] = Field(default_factory=list)


class DatosIAAvance(Modelo):
    tarea: TipoTarea
    seccion: SeccionIA | None = None
    proveedor: ProveedorId
    modelo: str
    tokens_salida: int
    palabras: int
    transcurrido_ms: int
    paso_indice: int | None = None
    pasos_totales_estimados: int | None = None
    progreso_ponderado: float | None = None
    eta_p50_segundos: int | None = None
    eta_p85_segundos: int | None = None
    etiqueta_eta: str | None = None
    detalle_subpaso: str | None = None
    etapas: list[EtapaLineaTiempoAPI] | None = None


class DatosSeccionLista(Modelo):
    seccion: SeccionIA
    version: int
    estado: Literal["lista", "parcial", "fallida", "no_disponible"]
    nivel: Literal["info", "aviso", "error"] | None = None
    motivo: str | None = None
    texto: str | None = None


class DatosPropuestaLista(Modelo):
    propuesta_id: int
    estado: Literal["aplicable", "acotada", "contradice_tesis", "sin_respaldo", "fuera_de_cartera"]


class DatosFin(Modelo):
    estado: EstadoTrabajo
    corrida_id: int | None = None
    analisis_version: int | None = None
    resumen: str


class EventoAPI(Modelo):
    trabajo_id: str
    orden: int | None = None
    momento: Momento
    tipo: TipoEvento
    paso: str
    datos: (
        DatosPaso
        | DatosDetalle
        | DatosLatido
        | DatosAviso
        | DatosIAAvance
        | DatosSeccionLista
        | DatosPropuestaLista
        | DatosFin
    )


class TrabajoAPI(Modelo):
    id: str
    tipo: TipoTrabajo
    carril: Carril
    estado: EstadoTrabajo
    padre_id: str | None = None
    creado: Momento
    iniciado: Momento | None = None
    terminado: Momento | None = None
    error: str | None = None
    corrida_id: int | None = None
    analisis: tuple[int, int] | None = None
    paso_actual: str | None = None
    pasos_hechos: int
    pasos_total: int
    avance: Fraccion | None = None


class TrabajoDetalleAPI(TrabajoAPI):
    eventos: list[EventoAPI] = Field(default_factory=list)
    linea_tiempo: LineaTiempoIAAPI | None = None


class ListaActividadAPI(Modelo):
    items: list[TrabajoAPI]


def evento_dict_a_api(ev: dict[str, Any]) -> EventoAPI:
    return EventoAPI(
        trabajo_id=str(ev["trabajo_id"]),
        orden=ev.get("orden"),
        momento=a_momento(ev["momento"]),  # type: ignore[arg-type]
        tipo=TipoEvento(ev["tipo"]),
        paso=str(ev["paso"]),
        datos=ev["datos"],
    )


def trabajo_dict_a_api(t: dict[str, Any]) -> TrabajoAPI:
    return TrabajoAPI(
        id=str(t["id"]),
        tipo=TipoTrabajo(t["tipo"]),
        carril=Carril(t["carril"]),
        estado=EstadoTrabajo(t["estado"]),
        padre_id=t.get("padre_id"),
        creado=a_momento(t["creado"]),  # type: ignore[arg-type]
        iniciado=a_momento(t.get("iniciado")),
        terminado=a_momento(t.get("terminado")),
        error=t.get("error"),
        corrida_id=t.get("corrida_id"),
        analisis=tuple(t["analisis"]) if t.get("analisis") else None,  # type: ignore[arg-type]
        paso_actual=t.get("paso_actual"),
        pasos_hechos=int(t.get("pasos_hechos") or 0),
        pasos_total=int(t.get("pasos_total") or 1),
        avance=t.get("avance"),
    )
