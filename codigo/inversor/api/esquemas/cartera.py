"""Esquemas Pydantic estrictos para `/api/v1/cartera` (`16` §2.11 y `05` §9)."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from inversor.api.esquemas.comunes import BrokerId, DecimalTexto, Fraccion, Modelo, ProcedenciaAPI


class PosicionValuadaAPI(Modelo):
    id: int | None
    fecha: str
    broker: str
    ticker: str
    clase: str
    en_universo: bool
    cantidad: DecimalTexto
    moneda: Literal["ARS", "USD"]
    precio_ars: DecimalTexto | None
    valor_ars: DecimalTexto | None
    valor_usd: DecimalTexto | None
    procedencia: ProcedenciaAPI
    motivo_sd: str | None = None


class DesvioClaseAPI(Modelo):
    clase: str
    nombre: str
    valor_ars: DecimalTexto
    valor_usd: DecimalTexto
    peso_actual_pct: Fraccion
    peso_objetivo_pct: Fraccion
    desvio_pp: Fraccion


class CompraSugeridaAPI(Modelo):
    clase: str
    nombre: str
    valor_actual_usd: DecimalTexto
    peso_actual_pct: Fraccion
    peso_objetivo_pct: Fraccion
    desvio_pp: Fraccion
    compra_usd: DecimalTexto
    compra_ars: DecimalTexto
    venta_usd: DecimalTexto
    venta_ars: DecimalTexto
    costo_venta_ars: DecimalTexto | None
    peso_final_pct: Fraccion


class ResultadoHorizonteAPI(Modelo):
    recomendado_pct: float | None
    fija_pct: float | None
    diferencia_pp: float | None


class ResultadoCorridaAPI(Modelo):
    corrida_id: int
    fecha: str
    horizontes: dict[str, ResultadoHorizonteAPI]


class EstadoCarteraAPI(Modelo):
    ccl_ars: DecimalTexto | None
    total_ars: DecimalTexto
    total_usd: DecimalTexto
    aporte_ars: DecimalTexto
    permitir_ventas: bool
    tenencias: list[PosicionValuadaAPI]
    desvios: list[DesvioClaseAPI]
    rebalanceo: list[CompraSugeridaAPI]
    resultados: list[ResultadoCorridaAPI]


class AltaTenenciaPedido(Modelo):
    fecha: str = Field(min_length=8, max_length=10)
    broker: BrokerId = "otro"
    ticker: str = Field(min_length=1, max_length=20)
    cantidad: float = Field(gt=0, le=1e12)
    moneda: Literal["ARS", "USD"] = "ARS"
    precio_promedio: DecimalTexto | None = None


class PrevisualizarCsvPedido(Modelo):
    contenido_csv: str = Field(min_length=1, max_length=950_000)
    mapeo: dict[str, str] | None = None
    broker_defecto: BrokerId = "otro"


class FilaCsvValidadaAPI(Modelo):
    fila_origen: int
    fecha: str
    broker: str
    ticker: str
    cantidad: float
    moneda: Literal["ARS", "USD"]
    precio_promedio: str | None = None


class PrevisualizarCsvResp(Modelo):
    archivo_huella: str
    delimitador: str
    cabeceras: list[str]
    mapeo_sugerido: dict[str, str]
    filas_muestra: list[dict[str, str]]
    filas_validas: list[FilaCsvValidadaAPI]
    advertencias: list[str]


class ConfirmarCsvPedido(Modelo):
    contenido_csv: str = Field(min_length=1, max_length=950_000)
    mapeo: dict[str, str]
    broker_defecto: BrokerId = "otro"
    guardar_mapeo_nombre: str | None = Field(default=None, max_length=60)


class ConfirmarCsvResp(Modelo):
    importacion_id: int
    archivo_huella: str
    filas_importadas: int
    mapeo_id: int | None = None


class MapeoImportacionAPI(Modelo):
    id: int
    nombre: str
    broker: str | None
    columnas: dict[str, str]
    creado: str


class PedidoRebalanceo(Modelo):
    aporte_ars: DecimalTexto | None = None
    permitir_ventas: bool = False


class ListaMapeosAPI(Modelo):
    items: list[MapeoImportacionAPI]


class ListaResultadosAPI(Modelo):
    items: list[ResultadoCorridaAPI]
