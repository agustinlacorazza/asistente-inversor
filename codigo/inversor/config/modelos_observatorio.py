"""Modelos de configuración del Observatorio económico (`15/06` §2.1 a §2.3).

Los tres archivos (`fuentes_noticias.json`, `ejes_economicos.json`, `observatorio.json`) se validan acá con
`extra="forbid"`. Las reglas que cruzan archivos (ejes sugeridos existentes) las aplica `config.carga`.
"""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

Clase = Literal["mercado_amplio", "tecnologia_ia", "energia", "refugio", "bonos_usd", "pesos"]
_PATRON_HOST = re.compile(r"^(?=.{1,253}$)[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)+$")


class _ModeloObservatorio(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _validar_https(valor: str) -> str:
    partes = urlsplit(valor)
    if partes.scheme != "https":
        raise ValueError("la dirección tiene que ser https")
    if not partes.hostname or partes.username or partes.password:
        raise ValueError("la dirección no puede llevar usuario ni clave")
    try:
        puerto = partes.port
    except ValueError as exc:
        raise ValueError("puerto inválido") from exc
    if puerto not in (None, 443):
        raise ValueError("solo se permite el puerto 443")
    if partes.fragment:
        raise ValueError("la dirección no puede llevar fragmento")
    return valor


HttpsUrl = Annotated[str, AfterValidator(_validar_https)]


def _validar_host(valor: str) -> str:
    if not _PATRON_HOST.match(valor):
        raise ValueError(f"host inválido: {valor!r} (nombre en minúscula, sin esquema, puerto ni ruta)")
    return valor


HostPermitido = Annotated[str, AfterValidator(_validar_host)]


class FuenteNoticias(_ModeloObservatorio):
    """Una fuente del catálogo (`15/01` §2). `url = null` significa «sin verificar» (s/d)."""

    id: str = Field(pattern=r"^[a-z0-9_]{3,40}$")
    nombre: str = Field(max_length=80)
    tipo: Literal["rss", "pagina_oficial"]
    url: HttpsUrl | None
    url_verificada: date | None
    host_permitidos: list[HostPermitido] = Field(min_length=1, max_length=5)
    ambito: Literal["nacional", "internacional"]
    idioma: Literal["es", "en", "pt"]
    oficial: bool
    texto_completo: bool
    ejes_sugeridos: list[str]
    activa: bool
    nota_terminos: str = Field(max_length=300)
    max_items: int = Field(default=200, ge=1, le=200)
    propia: bool = False

    @model_validator(mode="after")
    def _coherencia(self) -> FuenteNoticias:
        if self.texto_completo and not self.oficial:
            raise ValueError("texto_completo solo es válido en fuentes oficiales")
        if self.url is not None:
            host = urlsplit(self.url).hostname or ""
            if host.lower() not in self.host_permitidos:
                raise ValueError(f"el host de la url ({host}) tiene que estar en host_permitidos")
        if self.activa and (self.url is None or self.url_verificada is None):
            raise ValueError("una fuente activa necesita url y url_verificada")
        if self.url is None and self.url_verificada is not None:
            raise ValueError("url_verificada sin url")
        if not self.nota_terminos.strip():
            raise ValueError("nota_terminos no puede quedar vacía (usá 's/d')")
        return self


class CatalogoFuentes(_ModeloObservatorio):
    version: int = Field(ge=1)
    fuentes: list[FuenteNoticias]

    @model_validator(mode="after")
    def _ids_unicos(self) -> CatalogoFuentes:
        vistos: set[str] = set()
        for f in self.fuentes:
            if f.id in vistos:
                raise ValueError(f"id de fuente repetido: {f.id}")
            vistos.add(f.id)
        return self


class Eje(_ModeloObservatorio):
    """Un eje económico fijo (`15/02` §1, `15/06` §2.2)."""

    id: str = Field(pattern=r"^(AR|MU)-[A-Z]{3}$")
    nombre: str
    ambito: Literal["nacional", "internacional"]
    palabras: dict[str, Annotated[int, Field(ge=1, le=3)]]
    entidades: dict[str, list[str]]
    excluir: list[str]
    series: list[str]
    clases: list[Clase]

    @model_validator(mode="after")
    def _ambito_coherente(self) -> Eje:
        esperado = "nacional" if self.id.startswith("AR-") else "internacional"
        if self.ambito != esperado:
            raise ValueError(f"{self.id}: el ámbito tiene que ser {esperado}")
        return self


class CatalogoEjes(_ModeloObservatorio):
    version: int = Field(ge=1)
    ejes: list[Eje]

    @model_validator(mode="after")
    def _ids_unicos(self) -> CatalogoEjes:
        ids = [e.id for e in self.ejes]
        if len(ids) != len(set(ids)):
            raise ValueError("ids de eje repetidos")
        return self


class ClasificacionConfig(_ModeloObservatorio):
    umbral_eje: int = Field(ge=1)
    max_ejes_por_documento: int = Field(ge=1)
    bonus_eje_sugerido: int = Field(ge=0)


class HistoriasConfig(_ModeloObservatorio):
    ventana_horas: int = Field(ge=1)
    jaccard_minimo: Decimal = Field(ge=0, le=1)


class RelevanciaConfig(_ModeloObservatorio):
    oficial: int
    fuentes_tope: int
    instrumento: int
    eje_fuerte: int
    recencia_max: int
    recencia_vida_media_dias: int = Field(ge=1)


class IntensidadConfig(_ModeloObservatorio):
    semanas_base: int = Field(ge=1)
    semanas_minimas: int = Field(ge=1)
    baja: Decimal
    alta: Decimal


class DossierConfig(_ModeloObservatorio):
    dias_sin_corrida_previa: int = Field(ge=1)
    historias_por_eje: int = Field(ge=1)
    documentos_por_historia: int = Field(ge=1)
    resumen_medio_max: int = Field(ge=1)
    texto_oficial_max: int = Field(ge=1)
    agenda_dias: int = Field(ge=1)
    presupuesto_eje_tokens: int = Field(ge=1)
    presupuesto_eje_compacto: int = Field(ge=1)


class KSeguimiento(_ModeloObservatorio):
    leve: Decimal
    moderada: Decimal
    fuerte: Decimal


class SeguimientoConfig(_ModeloObservatorio):
    meses_sigma: int = Field(ge=1)
    ventanas_minimas: int = Field(ge=1)
    k: KSeguimiento
    observaciones_minimas: int = Field(ge=1)


class ConfigObservatorio(_ModeloObservatorio):
    """Parámetros de **diseño** del Observatorio (`15/06` §2.3): no se ajustan para mejorar un resultado."""

    version: int = Field(ge=1)
    activo: bool
    ventana_ingesta_dias: int = Field(ge=1)
    espera_ingesta_s: int = Field(ge=0)
    ingesta_min_intervalo_min: int = Field(ge=0)
    retencion_texto_meses: int = Field(ge=1)
    clasificacion: ClasificacionConfig
    historias: HistoriasConfig
    relevancia: RelevanciaConfig
    intensidad: IntensidadConfig
    dossier: DossierConfig
    seguimiento: SeguimientoConfig


TipoEventoAgenda = Literal["dato_publicado", "reunion_banco_central", "licitacion", "otro"]


class EventoAgenda(_ModeloObservatorio):
    """Evento macroeconómico oficial con fuente verificada (`15/06` §2.5)."""

    fecha: date
    tipo: TipoEventoAgenda
    titulo: str = Field(max_length=120)
    eje: str = Field(pattern=r"^(AR|MU)-[A-Z]{3}$")
    fuente: str = Field(max_length=80)
    referencia: HttpsUrl


class CatalogoAgenda(_ModeloObservatorio):
    """Catálogo de eventos oficiales próximos (`agenda.json`)."""

    version: int = Field(ge=1)
    eventos: list[EventoAgenda]
