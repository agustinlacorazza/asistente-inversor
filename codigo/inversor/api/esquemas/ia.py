"""Esquemas Pydantic de IA y seguridad/PIN en la API (`16` §2.7 y §2.9)."""

from __future__ import annotations

from typing import Literal

from pydantic import Field, SecretStr, model_validator

from inversor.aplicacion.modelos_ia import (
    EstadoProveedor,
    ModeloDisponible,
    Nivel,
    ResultadoPrueba,
    TipoTarea,
)
from inversor.config.modelos_ia import Ruta

from .comunes import DecimalTexto, Fraccion, Modelo, Momento, ProveedorId
from .trabajos import EtapaLineaTiempoAPI


class EstadoIAAPI(Modelo):
    """Respuesta de `GET /api/v1/ia` y `PUT /api/v1/ia` (`16` §2.7)."""

    proveedores: list[EstadoProveedor]
    rutas: dict[TipoTarea, Ruta]
    respaldo_general: list[ProveedorId]
    respaldo_puede_gastar: bool
    tope_mensual_usd: DecimalTexto
    gasto_mes_usd: DecimalTexto
    boveda_vieja: Literal["no_hay", "pendiente", "migrada"]


class ConfigIAEntrada(Modelo):
    """Cuerpo de `PUT /api/v1/ia` para actualizar preferencias globales de pasarela."""

    respaldo_puede_gastar: bool | None = None
    tope_mensual_usd: DecimalTexto | None = Field(default=None, ge=0, le=10000)
    respaldo_general: list[ProveedorId] | None = None


class ProveedorEntrada(Modelo):
    """Cuerpo de `PUT /api/v1/ia/proveedores/{proveedor}` (nunca incluye clave)."""

    activo: bool
    nivel: Nivel
    modelo_principal: str | None = Field(default=None, max_length=120)
    modelo_economico: str | None = Field(default=None, max_length=120)
    url_base: str | None = Field(default=None, max_length=300)
    usar_gpu: bool | None = None
    contexto_tokens: int | None = Field(default=None, ge=2048, le=131072)


class ClaveEntrada(Modelo):
    """Cuerpo de `PUT /api/v1/ia/claves/{proveedor}`."""

    clave: SecretStr = Field(min_length=8, max_length=1000)
    probar: bool = True

    @model_validator(mode="after")
    def _sin_espacios(self) -> ClaveEntrada:
        cruda = self.clave.get_secret_value()
        if any(c.isspace() for c in cruda):
            raise ValueError("La clave no puede tener espacios ni saltos de línea.")
        return self


class RutasIAEntrada(Modelo):
    """Cuerpo de `PUT /api/v1/ia/rutas`."""

    rutas: dict[TipoTarea, Ruta] | None = None
    respaldo_general: list[ProveedorId] | None = None
    respaldo_puede_gastar: bool | None = None


class ModelosProveedorResp(Modelo):
    """Respuesta de `GET /api/v1/ia/proveedores/{proveedor}/modelos`."""

    proveedor: ProveedorId
    modelos: list[ModeloDisponible]
    verificado_en_vivo: bool = False
    modelo_actualizado: str | None = None
    modelo_anterior: str | None = None


class AgregadoTelemetria(Modelo):
    """Fila agregada de `GET /api/v1/ia/telemetria?periodo=24h|30d`."""

    proveedor: ProveedorId
    modelo: str
    pedidos: int
    exito: Fraccion
    latencia_p50_ms: int | None = None
    latencia_p95_ms: int | None = None
    errores_429: int = 0
    errores_503_529: int = 0
    respaldos: int = 0
    tokens_entrada: int = 0
    tokens_salida: int = 0
    costo_usd: DecimalTexto
    cuota_usada: int = 0
    cuota_limite: int | None = None


class PreguntasBoveda(Modelo):
    """Respuesta de `GET /api/v1/ia/boveda-vieja/preguntas`."""

    preguntas: tuple[str, str]


class MigracionBoveda(Modelo):
    """Cuerpo de `POST /api/v1/ia/boveda-vieja/migracion`."""

    pin: SecretStr | None = Field(default=None, min_length=4, max_length=64)
    respuestas: tuple[SecretStr, SecretStr] | None = None

    @model_validator(mode="after")
    def _exactamente_uno(self) -> MigracionBoveda:
        tiene_pin = self.pin is not None
        tiene_resp = self.respuestas is not None
        if tiene_pin == tiene_resp:
            raise ValueError("Indicá tu PIN anterior O tus dos respuestas, no ambos.")
        return self


class ResultadoMigracionBoveda(Modelo):
    """Respuesta de `POST /api/v1/ia/boveda-vieja/migracion`."""

    migradas: list[ProveedorId]
    falta_confirmar_borrado: bool


class ConfirmacionBorrado(Modelo):
    """Cuerpo de `POST /api/v1/ia/boveda-vieja/borrado` y `/api/v1/seguridad/pin/olvido`."""

    confirmacion: Literal["BORRAR"]


class EstadoPinAPI(Modelo):
    """Respuesta de `GET /api/v1/seguridad/pin` (`16` §2.9)."""

    configurado: bool
    bloqueado_hasta: Momento | None = None


class DefinirPinEntrada(Modelo):
    """Cuerpo de `PUT /api/v1/seguridad/pin`."""

    pin_actual: SecretStr | None = Field(default=None, min_length=6, max_length=64)
    pin_nuevo: SecretStr = Field(min_length=6, max_length=64)


class VerificarPinEntrada(Modelo):
    """Cuerpo de `POST /api/v1/seguridad/pin/verificar`."""

    pin: SecretStr = Field(min_length=6, max_length=64)


class RespuestaPruebaWrapper(Modelo):
    """Alias exportable para tests o respuestas compuestas si aplica."""

    resultado: ResultadoPrueba


class GpuLocalAPI(Modelo):
    tiene_nvidia: bool
    nombre: str | None = None
    vram_mb: int | None = None
    driver: str | None = None
    usar_gpu_recomendado: bool


class ModeloLocalRecomendadoAPI(Modelo):
    id: str
    nombre: str
    orden: int
    tamano_gb: float
    contexto_tokens: int
    vram_min_mb: int
    licencia: str
    descripcion: str
    instalado: bool
    cabe_en_gpu: bool
    perfil: str = "gpu_alta"
    ram_min_gb: int = 12


class ActualizacionLocalAPI(Modelo):
    disponible: bool
    modelo_actual: str | None = None
    modelo_sugerido: str | None = None
    motivo: str | None = None


class ProgresoDescargaLocalAPI(Modelo):
    en_curso: bool
    modelo: str | None = None
    estado: str
    etapa: str = "inactivo"
    paso_actual: int = 0
    pasos_totales: int = 0
    porcentaje: int = 0
    bytes_descargados: int = 0
    bytes_totales: int = 0
    detalle: str | None = None
    error: str | None = None


class EstadoLocalAPI(Modelo):
    ollama_instalado: bool
    ollama_corriendo: bool
    ruta_ollama: str | None = None
    carpeta_modelos: str
    url_descarga_ollama: str
    gpu: GpuLocalAPI
    perfil_hardware: Literal["gpu_alta", "gpu_media", "cpu_estandar"] = "cpu_estandar"
    etiqueta_perfil: str = "Modo CPU"
    ram_total_gb: float | None = None
    cpu_nucleos: int | None = None
    contexto_recomendado: int = 8192
    usar_gpu_configurado: bool
    contexto_tokens: int
    modelo_configurado: str | None = None
    modelo_listo: bool
    modelos_instalados: list[str]
    recomendados: list[ModeloLocalRecomendadoAPI]
    catalogo_completo: list[ModeloLocalRecomendadoAPI] = Field(default_factory=list)
    actualizacion: ActualizacionLocalAPI
    descarga: ProgresoDescargaLocalAPI


class PrepararLocalPedido(Modelo):
    modelo: str = Field(min_length=1, max_length=120)
    usar_gpu: bool = True
    contexto_tokens: int | None = Field(default=None, ge=2048, le=131072)
    instalar_ollama_auto: bool = True


class DesgloseEstimacionIAAPI(Modelo):
    llamadas_totales: int
    llamadas_cacheadas: int
    lectores_observatorio: int
    analistas_y_secciones: int
    incluye_carga_modelo: bool


class EstimacionIAAPI(Modelo):
    proveedor: ProveedorId
    modelo: str
    perfil_hardware: str
    es_local: bool
    es_modelo_razonador: bool
    paralelismo: int
    p50_segundos: int
    p85_segundos: int
    etiqueta_rango: str
    origen: Literal["calibrado", "prior_hardware"]
    muestras_equipo: int
    tok_s_salida_estimado: float
    desglose: DesgloseEstimacionIAAPI
    advertencia_cpu: str | None = None
    nota_razonamiento: str | None = None
    nota_transparencia: str
    etapas: list[EtapaLineaTiempoAPI] = Field(default_factory=list)


class FilaCalidadProveedorRolAPI(Modelo):
    proveedor: str
    modelo: str
    rol: str
    llamadas: int
    tokens_entrada: int
    tokens_salida: int
    costo_usd: str | None = None
    tasa_respaldo_pct: float
    tasa_esquema_invalido_pct: float


class FilaCalidadAnalisisAPI(Modelo):
    analisis_id: int
    corrida_id: int
    version: int
    proveedor: str | None = None
    modelo: str | None = None
    estado: str
    creado: str
    pct_citas_validas: float
    marcas_invalidas_reemplazadas: int
    sin_respaldo: int
    acotadas: int
    aplicables: int
    total_propuestas: int


class CalidadIAMetricasAPI(Modelo):
    meses: int
    gastado_mes_usd: str
    tope_mensual_usd: str
    proyeccion_fin_mes_usd: str
    tope_agotado: bool
    por_proveedor_rol: list[FilaCalidadProveedorRolAPI]
    por_analisis: list[FilaCalidadAnalisisAPI]
    alerta_sin_respaldo: bool
