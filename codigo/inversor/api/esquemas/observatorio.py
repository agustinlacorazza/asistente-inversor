"""Esquemas Pydantic de la API del Observatorio económico (E29, `15/06` §5)."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import Field

from inversor.dominio.observatorio.modelos import Clase, Direccion, EstadoEje, Nivel3, TipoHecho

from .comunes import Cifra, Modelo, ProveedorId

CondicionSenal = Literal["sube", "baja"]
MagnitudSenal = Literal["leve", "moderada", "fuerte"]
EscenarioNombre = Literal["base", "favorable", "adverso"]
ResultadoSenal = Literal["cumplida", "no_cumplida", "sin_datos", "pendiente"]
Ambito = Literal["nacional", "internacional"]


class CitaAPI(Modelo):
    doc: str
    fuente: str
    oficial: bool
    fecha: str | None
    titulo: str
    url: str | None
    texto: str


class EfectoAPI(Modelo):
    direccion: Direccion
    sobre: str


class HechoAPI(Modelo):
    codigo: str
    eje: str
    afirmacion: str
    tipo: TipoHecho
    actores: list[str]
    efecto: EfectoAPI
    confianza: Nivel3
    fuentes_distintas: int
    citas: list[CitaAPI]


class DocumentoAPI(Modelo):
    id: int
    fuente: str
    titulo: str
    resumen: str | None
    idioma: str
    ambito: Ambito
    oficial: bool
    url: str | None
    url_segura: bool
    publicado: str | None
    obtenido: str | None
    ejes: list[str]
    instrumentos: list[str]
    marcas: list[str]


class DocumentoDetalleAPI(DocumentoAPI):
    extracto: str | None


class ListaDocumentosAPI(Modelo):
    items: list[DocumentoAPI]
    siguiente: int | None


class HistoriaAPI(Modelo):
    eje: str
    titulo: str
    oficial: bool
    relevancia: float
    ultima_fecha: str
    fuentes_unicas: int
    documentos: list[int]


class EventoAgendaAPI(Modelo):
    fecha: str
    tipo: str
    titulo: str
    eje: str
    fuente: str
    referencia: str


class DossierAPI(Modelo):
    corrida_id: int
    fecha: str
    contenido: dict


class EjeTesisAPI(Modelo):
    eje: str
    estado: EstadoEje
    conviccion: Nivel3
    lectura: str
    a_favor: list[str]
    en_contra: list[str]
    cambiaria_mi_vision: str


class ImplicanciaAPI(Modelo):
    clase: Clase
    efecto: Literal["favorece", "neutral", "perjudica"]
    por_que: str


class EscenarioAPI(Modelo):
    nombre: EscenarioNombre
    verosimilitud: Literal["mas_probable", "posible", "poco_probable"]
    narrativa: str
    disparadores: list[str]
    implicancias: list[ImplicanciaAPI]


class SenalPropuestaAPI(Modelo):
    serie: str
    condicion: CondicionSenal
    magnitud: MagnitudSenal
    plazo_dias: int
    escenario: EscenarioNombre
    descripcion: str


class CambioTesisAPI(Modelo):
    eje: str
    antes: str
    ahora: str
    por_que: str


class PanoramaAPI(Modelo):
    nacional: str
    internacional: str


class TesisAPI(Modelo):
    id: int
    analisis_id: int
    corrida_id: int
    fecha: str
    estado: str
    panorama: PanoramaAPI
    ejes: list[EjeTesisAPI]
    escenarios: list[EscenarioAPI]
    senales: list[SenalPropuestaAPI]
    cambios_vs_anterior: list[CambioTesisAPI]
    incertidumbres: list[str]
    autocritica: str
    hechos: list[HechoAPI]


class ResumenEjeAPI(Modelo):
    eje: str | None
    estado: EstadoEje | None
    conviccion: Nivel3 | None


class ResumenTesisAPI(Modelo):
    id: int
    corrida_id: int
    fecha: str
    estado: str
    mapa_ejes: list[ResumenEjeAPI]


class SenalAPI(Modelo):
    id: int
    tesis_id: int
    corrida_id: int
    codigo: str
    serie: str
    condicion: CondicionSenal
    magnitud: MagnitudSenal
    escenario: EscenarioNombre
    descripcion: str
    vence: str
    resultado: ResultadoSenal
    cambio_en_sigmas: Cifra[float] | None = None


class EscenarioAciertosAPI(Modelo):
    evaluadas: int
    cumplidas: int


class TableroAciertosAPI(Modelo):
    pocas_observaciones: bool
    total_evaluadas: int
    cumplidas: int
    por_escenario: dict[str, EscenarioAciertosAPI] = Field(default_factory=dict)
    escenario_mas_parecido: EscenarioNombre | None


class SaludFuenteAPI(Modelo):
    ultimo_ok: str | None = None
    ultimo_error: str | None = None
    feeds_vacios_consecutivos: int = 0
    detalle: str | None = None


class FuenteAPI(Modelo):
    id: str
    nombre: str
    tipo: Literal["rss", "pagina_oficial"]
    url: str | None
    ambito: Ambito
    idioma: str
    oficial: bool
    activa: bool
    propia: bool
    salud: SaludFuenteAPI | None = None


class CandidatoFeedAPI(Modelo):
    url: str
    titulo: str


class PruebaFuenteAPI(Modelo):
    """Resultado de «Probar ahora»: el estado ya quedó registrado en la salud de la fuente."""

    fuente: FuenteAPI
    es_feed: bool
    items: int
    titulo: str | None
    motivo: str | None
    candidatos: list[CandidatoFeedAPI]


class EjeAPI(Modelo):
    id: str
    nombre: str
    ambito: Ambito


class EstadoObservatorioAPI(Modelo):
    ultima_ingesta: str | None
    ingesta_en_curso: bool
    fuentes_activas: int
    documentos_del_periodo: int
    tamano_mb: float | None
    salud: dict[str, dict]


class IngestaPedido(Modelo):
    fuente: str | None = None
    completo: bool = False


class IngestaRespuesta(Modelo):
    trabajo_id: str


class FuentePatchPedido(Modelo):
    activa: bool


class FuentePostPedido(Modelo):
    nombre: str = Field(max_length=80)
    url: str
    ambito: Ambito
    idioma: Literal["es", "en", "pt"]


class PedidoLecturaAPI(Modelo):
    """Rehacer solo la lectura del Observatorio con el motor elegido (`planes/inversor6` §2.3)."""

    corrida_id: int | None = Field(default=None, ge=1)
    proveedor: ProveedorId | None = None
    permitir_respaldo_externo: bool = False


class LecturaLanzadaAPI(Modelo):
    trabajo_id: str


class PedidoEstudioAPI(Modelo):
    """Hacer el estudio económico completo con el motor elegido (`planes/inversor6` §3)."""

    proveedor: ProveedorId | None = None
    permitir_respaldo_externo: bool = False


class ProveedorEstudioAPI(Modelo):
    proveedor: str
    modelo: str | None = None


class EstudioResumenAPI(Modelo):
    id: int
    fecha: str
    estado: str
    version: str
    costo_usd: str
    creado: str
    proveedores: list[ProveedorEstudioAPI]


class EstudioGuardadoAPI(Modelo):
    id: int
    fecha: str
    estado: str
    version: str
    costo_usd: str
    creado: str
    contenido: dict[str, Any]


class EstudioVigenteAPI(Modelo):
    """El último estudio que sirve, o `estudio: null` si todavía no se hizo ninguno."""

    estudio: EstudioGuardadoAPI | None = None
