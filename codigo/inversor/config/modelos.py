"""Modelos Pydantic v2 de configuración y traducción de errores a español."""

from __future__ import annotations

import math
from datetime import date
from typing import Annotated, Any, Literal

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    ValidationError,
    model_validator,
)

CLASES_PERFIL_ORDEN = (
    "mercado_amplio",
    "tecnologia_ia",
    "energia",
    "refugio",
    "bonos_usd",
    "pesos",
)


def _limpiar_prefijo_guion_bajo(valor: Any) -> Any:
    """Elimina recursivamente claves que empiezan con `_` (comentarios/notas)."""
    if isinstance(valor, dict):
        return {
            k: _limpiar_prefijo_guion_bajo(v)
            for k, v in valor.items()
            if not (isinstance(k, str) and k.startswith("_"))
        }
    if isinstance(valor, list):
        return [_limpiar_prefijo_guion_bajo(v) for v in valor]
    return valor


def _numero_finito_no_bool(valor: Any) -> float:
    if isinstance(valor, bool):
        raise ValueError("tiene que ser un número, no un booleano")
    if not isinstance(valor, (int, float)):
        raise ValueError("tiene que ser un número")
    num = float(valor)
    if not math.isfinite(num):
        raise ValueError("tiene que ser un número finito")
    return num


def _entero_no_bool(valor: Any) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ValueError("tiene que ser un número entero")
    return valor


NumeroFinito = Annotated[float, BeforeValidator(_numero_finito_no_bool)]
EnteroEstricto = Annotated[int, BeforeValidator(_entero_no_bool)]


class _ModeloBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="before")
    @classmethod
    def _descartar_notas(cls, data: Any) -> Any:
        if isinstance(data, dict):
            return _limpiar_prefijo_guion_bajo(data)
        return data


class ReglaPublicacion(_ModeloBase):
    """Rezago de publicación de una serie para evitar sesgo de futuro."""

    tipo: Literal["habiles", "fin_de_mes"]
    dias: EnteroEstricto = Field(ge=0, le=90)


class Universo(_ModeloBase):
    """Universo autorizado de instrumentos e indicadores."""

    version_config: EnteroEstricto = Field(default=1, ge=1)
    renta_variable: dict[str, tuple[str, str]]
    indicadores: dict[str, tuple[str, str]]
    adr_usd: dict[str, str]
    acciones_ar: dict[str, tuple[str, str]]
    bcra: dict[str, tuple[str, str, str]]
    publicacion: dict[str, ReglaPublicacion] = Field(default_factory=dict)


class CronogramaDetalle(_ModeloBase):
    """Cronograma de cupones y amortizaciones de una serie de bonos."""

    verificado: bool
    cupones: list[tuple[str, NumeroFinito]] = Field(min_length=1)
    primera_amortizacion: str
    cuotas: EnteroEstricto = Field(ge=1)
    primera_cuota_pct: NumeroFinito | None = Field(default=None, gt=0, le=100)

    @model_validator(mode="after")
    def _validar_fechas(self) -> CronogramaDetalle:
        for fecha_txt, tasa in self.cupones:
            date.fromisoformat(fecha_txt)
            if tasa < 0:
                raise ValueError("la tasa del cupón no puede ser negativa")
        date.fromisoformat(self.primera_amortizacion)
        return self


class BonoDefinicion(_ModeloBase):
    """Definición de un bono y su ley aplicable."""

    cronograma: str = Field(min_length=1)
    ley: Literal["local", "ny"]


class CronogramaBonos(_ModeloBase):
    """Cronogramas y bonos soberanos configurados."""

    version_config: EnteroEstricto = Field(default=1, ge=1)
    cronogramas: dict[str, CronogramaDetalle]
    bonos: dict[str, BonoDefinicion]
    feriados_fijos: list[str]

    @model_validator(mode="after")
    def _validar_referencias(self) -> CronogramaBonos:
        for ticker, bono in self.bonos.items():
            if bono.cronograma not in self.cronogramas:
                raise ValueError(
                    f"El bono {ticker} referencia el cronograma '{bono.cronograma}', que no existe en cronogramas."
                )
        for mm_dd in self.feriados_fijos:
            partes = mm_dd.split("-")
            if len(partes) != 2 or not (partes[0].isdigit() and partes[1].isdigit()):
                raise ValueError(f"Feriado fijo '{mm_dd}' debe tener formato MM-DD.")
            date(2024, int(partes[0]), int(partes[1]))
        return self


class AsignacionPerfil(_ModeloBase):
    """Distribución objetivo por clase en porcentaje (debe sumar 100)."""

    mercado_amplio: NumeroFinito = Field(ge=0, le=100)
    tecnologia_ia: NumeroFinito = Field(ge=0, le=100)
    energia: NumeroFinito = Field(ge=0, le=100)
    refugio: NumeroFinito = Field(ge=0, le=100)
    bonos_usd: NumeroFinito = Field(ge=0, le=100)
    pesos: NumeroFinito = Field(ge=0, le=100)

    @model_validator(mode="after")
    def _validar_suma_100(self) -> AsignacionPerfil:
        suma = self.mercado_amplio + self.tecnologia_ia + self.energia + self.refugio + self.bonos_usd + self.pesos
        if abs(suma - 100.0) > 0.01:
            raise ValueError(f"El reparto tiene que sumar 100% (actualmente suma {suma:.1f}%).")
        return self


class VehiculosPerfil(_ModeloBase):
    """Instrumentos fijos para las clases de renta variable."""

    mercado_amplio: dict[str, NumeroFinito] = Field(default_factory=dict)
    tecnologia_ia: dict[str, NumeroFinito] = Field(default_factory=dict)
    energia: dict[str, NumeroFinito] = Field(default_factory=dict)
    refugio: dict[str, NumeroFinito] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _validar_pesos_positivos(self) -> VehiculosPerfil:
        for clase in ("mercado_amplio", "tecnologia_ia", "energia", "refugio"):
            items: dict[str, float] = getattr(self, clase)
            for ticker, peso in items.items():
                if peso < 0:
                    raise ValueError(f"{clase}.{ticker}: el porcentaje no puede ser negativo.")
        return self


class LimitesPerfil(_ModeloBase):
    """Límites de riesgo y bandas de tolerancia del perfil."""

    max_deuda_tesoro_ar: NumeroFinito = Field(ge=0, le=60)
    max_por_instrumento: NumeroFinito = Field(ge=1, le=50)
    max_por_tema: NumeroFinito = Field(ge=0, le=40)
    min_liquidez: NumeroFinito = Field(ge=0, le=50)
    banda_clase_pp: NumeroFinito = Field(ge=0, le=15)
    banda_instrumento_pp: NumeroFinito = Field(ge=0, le=10)


class BonosConfigPerfil(_ModeloBase):
    cantidad: EnteroEstricto = Field(ge=1, le=20)
    duracion_maxima: NumeroFinito = Field(gt=0, le=30)
    al_menos_uno_ley_ny: bool


class PesosConfigPerfil(_ModeloBase):
    dias_minimos: EnteroEstricto = Field(ge=1, le=3650)
    dias_maximos: EnteroEstricto = Field(ge=1, le=3650)
    volumen_minimo_ars: NumeroFinito = Field(ge=0)

    @model_validator(mode="after")
    def _validar_rango_dias(self) -> PesosConfigPerfil:
        if self.dias_minimos > self.dias_maximos:
            raise ValueError("dias_minimos no puede ser mayor que dias_maximos.")
        return self


class BacktestConfigPerfil(_ModeloBase):
    costo_por_operacion_pct: NumeroFinito = Field(ge=0, le=10)
    ventana_meses: EnteroEstricto = Field(ge=6, le=240)
    minimo_ventanas_ganadas_pct: NumeroFinito = Field(ge=0, le=100)


class EscenariosPesos(_ModeloBase):
    acompaña_inflacion: NumeroFinito = Field(ge=0, le=100)
    va_al_techo_de_banda: NumeroFinito = Field(ge=0, le=100)
    salto_cambiario: NumeroFinito = Field(ge=0, le=100)

    @model_validator(mode="after")
    def _validar_suma_escenarios(self) -> EscenariosPesos:
        suma = self.acompaña_inflacion + self.va_al_techo_de_banda + self.salto_cambiario
        if abs(suma - 100.0) > 0.01:
            raise ValueError(f"Los escenarios de pesos tienen que sumar 100% (suman {suma:.1f}%).")
        return self


class EstresEscenario(_ModeloBase):
    nombre: str = Field(min_length=1)
    desde: str = Field(pattern=r"^\d{4}-\d{2}$")
    hasta: str = Field(pattern=r"^\d{4}-\d{2}$")
    bonos_pct: NumeroFinito = Field(ge=-100, le=100)
    pesos_pct: NumeroFinito = Field(ge=-100, le=100)


class ProyeccionesConfigPerfil(_ModeloBase):
    caminos: EnteroEstricto = Field(ge=100, le=50_000)
    probabilidad_default_anual_pct: NumeroFinito = Field(ge=0, le=100)
    recupero_pct: NumeroFinito = Field(ge=0, le=100)
    escenarios_pesos: EscenariosPesos
    salto_cambiario_pct: NumeroFinito = Field(ge=0, le=500)
    inflacion_largo_plazo_pct: NumeroFinito = Field(ge=0, le=500)
    estres: list[EstresEscenario] = Field(min_length=1)


class PreciosIA(_ModeloBase):
    entrada_usd_por_millon: NumeroFinito = Field(ge=0)
    salida_usd_por_millon: NumeroFinito = Field(ge=0)
    busqueda_usd_por_mil: NumeroFinito = Field(ge=0)


class ProveedorIAConfig(_ModeloBase):
    modelo: str = Field(min_length=1)
    precios: PreciosIA


class IAConfigPerfil(_ModeloBase):
    proveedor: Literal["claude", "openai", "gemini"]
    modelo: str = Field(min_length=1)
    busquedas_por_analista: EnteroEstricto = Field(ge=0, le=50)
    precios: PreciosIA
    dominios: list[str]
    openai: ProveedorIAConfig | None = None
    gemini: ProveedorIAConfig | None = None
    claude: ProveedorIAConfig | None = None


class Perfil(_ModeloBase):
    """Perfil completo del inversor."""

    version_config: EnteroEstricto = Field(default=1, ge=1)
    es_ejemplo: bool = False
    aporte_mensual_ars: NumeroFinito = Field(gt=0, lt=10_000_000_000)
    asignacion: AsignacionPerfil
    vehiculos: VehiculosPerfil
    limites: LimitesPerfil
    bonos: BonosConfigPerfil
    pesos: PesosConfigPerfil
    backtest: BacktestConfigPerfil
    proyecciones: ProyeccionesConfigPerfil
    ia: IAConfigPerfil


class PrimaAccionesConfig(_ModeloBase):
    valor_anual_pct: NumeroFinito | None = Field(default=None, ge=0, le=12)
    fuente: str | None = None
    fecha: str | None = None

    @model_validator(mode="after")
    def _validar_fuente_y_fecha(self) -> PrimaAccionesConfig:
        if self.valor_anual_pct is not None and (not self.fuente or not self.fecha):
            raise ValueError("La prima de las acciones necesita fuente y fecha cuando tiene valor.")
        return self


class CostosPlanConfig(_ModeloBase):
    cedear: NumeroFinito | None = Field(default=None, ge=0, le=10)
    bonos_usd: NumeroFinito | None = Field(default=None, ge=0, le=10)
    pesos: NumeroFinito | None = Field(default=None, ge=0, le=10)
    acciones_ar: NumeroFinito | None = Field(default=None, ge=0, le=10)
    liquidez: NumeroFinito | None = Field(default=None, ge=0, le=10)


class GrillaPlanConfig(_ModeloBase):
    paso_grueso: EnteroEstricto = Field(ge=1, le=100)
    paso_fino: EnteroEstricto = Field(ge=1, le=100)
    vueltas_max: EnteroEstricto = Field(ge=1, le=20)
    puntos_frontera_max: EnteroEstricto = Field(ge=10, le=5000)

    @model_validator(mode="after")
    def _validar_divisibilidad(self) -> GrillaPlanConfig:
        if self.paso_grueso % self.paso_fino != 0 or 100 % self.paso_grueso != 0 or 100 % self.paso_fino != 0:
            raise ValueError("Los pasos de la grilla tienen que dividir a 100, y el fino al grueso.")
        return self


class InclinacionConfig(_ModeloBase):
    fraccion: NumeroFinito = Field(ge=0, le=1)
    maximo_pp_anual: NumeroFinito = Field(ge=0, le=50)


class LimitesPlanPerfil(_ModeloBase):
    renta_variable: NumeroFinito = Field(ge=0, le=100)
    argentina: NumeroFinito = Field(ge=0, le=100)
    por_instrumento: NumeroFinito = Field(ge=0, le=100)
    por_tema: NumeroFinito = Field(ge=0, le=100)
    cripto: NumeroFinito = Field(ge=0, le=100)
    acciones_ar: NumeroFinito = Field(ge=0, le=100)
    liquidez_minima: NumeroFinito = Field(ge=0, le=100)


class PerfilPlanConfig(_ModeloBase):
    referencia: dict[str, NumeroFinito]
    limites: LimitesPlanPerfil

    @model_validator(mode="after")
    def _validar_referencia(self) -> PerfilPlanConfig:
        if set(self.referencia) - {"SPY", "^IRX"} or abs(sum(self.referencia.values()) - 100.0) > 0.01:
            raise ValueError("La referencia tiene que combinar SPY y ^IRX y sumar 100.")
        return self


class ConfigPlanes(_ModeloBase):
    """Configuración de optimización y seguimiento de planes a 3 y 6 meses."""

    version_config: EnteroEstricto = Field(default=1, ge=1)
    horizontes: list[EnteroEstricto] = Field(min_length=1)
    nivel_cvar: NumeroFinito = Field(ge=0.8, le=0.99)
    peso_estres_pct: NumeroFinito = Field(ge=0, le=20)
    permitir_dolares: bool
    inicio_comun: str | None = None
    inicio_validacion_anios_despues: EnteroEstricto = Field(ge=0, le=30)
    sustitutos: dict[str, str]
    prima_acciones: PrimaAccionesConfig
    costos_ida_y_vuelta_pct: CostosPlanConfig
    grilla: GrillaPlanConfig
    robustez_pp: NumeroFinito = Field(ge=0, le=50)
    sensibilidad_pp: NumeroFinito = Field(ge=0, le=100)
    inclinacion: InclinacionConfig
    liquidez_orden_pct_volumen: NumeroFinito = Field(gt=0, le=100)
    duracion_maxima_bonos: dict[str, NumeroFinito]
    acciones_ar_cantidad: EnteroEstricto = Field(ge=0, le=20)
    perfiles: dict[Literal["moderado", "alto"], PerfilPlanConfig]

    @model_validator(mode="after")
    def _validar_horizontes_y_perfiles(self) -> ConfigPlanes:
        for h in self.horizontes:
            if not 1 <= h <= 24:
                raise ValueError("Los horizontes tienen que ser meses enteros entre 1 y 24.")
            dur = self.duracion_maxima_bonos.get(str(h))
            if dur is None or not 0.5 <= dur <= 20:
                raise ValueError(f"Falta o es inválida la duración máxima de bonos para {h} meses.")
        for requerido in ("moderado", "alto"):
            if requerido not in self.perfiles:
                raise ValueError(f"Falta definir el perfil de plan '{requerido}'.")
        return self


def _traducir_error(err: dict[str, Any]) -> str:
    tipo = str(err.get("type", ""))
    ctx = err.get("ctx") or {}
    msg = str(err.get("msg", "valor inválido"))
    if tipo == "missing":
        return "falta este campo obligatorio"
    if tipo == "extra_forbidden":
        return "clave desconocida o mal escrita (no se permiten claves extra)"
    if tipo == "greater_than":
        return f"tiene que ser mayor que {ctx.get('gt')}"
    if tipo == "greater_than_equal":
        return f"tiene que ser mayor o igual que {ctx.get('ge')}"
    if tipo == "less_than":
        return f"tiene que ser menor que {ctx.get('lt')}"
    if tipo == "less_than_equal":
        return f"tiene que ser menor o igual que {ctx.get('le')}"
    if tipo == "bool_type":
        return "tiene que ser verdadero o falso (true/false)"
    if tipo == "dict_type":
        return "tiene que ser un objeto JSON"
    if tipo == "list_type":
        return "tiene que ser una lista"
    if tipo == "literal_error":
        return f"valor no permitido (permitidos: {ctx.get('expected')})"
    if tipo == "value_error":
        return msg.removeprefix("Value error, ").strip()
    return msg


def formatear_errores_pydantic(exc: ValidationError, archivo: str | None = None) -> list[str]:
    """Convierte un ValidationError en mensajes legibles en español con archivo y campo."""
    prefijo = f"{archivo} → " if archivo else ""
    salida: list[str] = []
    for err in exc.errors(include_url=False):
        loc = ".".join(str(p) for p in err.get("loc", ())) or "(raíz)"
        detalle = _traducir_error(dict(err))
        salida.append(f"{prefijo}{loc}: {detalle}")
    return salida
