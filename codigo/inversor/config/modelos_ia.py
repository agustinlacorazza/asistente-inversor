"""Modelos tipados de configuración multi-proveedor de IA (`15` §4)."""

from __future__ import annotations

from decimal import Decimal
from typing import Literal
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, model_validator

from inversor.nucleo.procedencia import Procedencia
from inversor.nucleo.tipos_ia import Capacidades, Nivel, ProveedorId, ReinicioDiario, TipoTarea

_HOSTS_LOCALES = frozenset({"127.0.0.1", "::1", "localhost"})


class _ModeloConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Limites(_ModeloConfig):
    rpm: int | None = Field(default=None, ge=1)
    tpm: int | None = Field(default=None, ge=1)
    rpd: int | None = Field(default=None, ge=1)
    concurrencia: int = Field(default=1, ge=1, le=32)
    espaciado_min_s: float = Field(default=0.0, ge=0.0, le=120.0)
    reinicio_diario: ReinicioDiario | None = None
    fuente: Procedencia | None = None


class Precios(_ModeloConfig):
    entrada_usd_por_millon: Decimal = Field(ge=Decimal("0"))
    salida_usd_por_millon: Decimal = Field(ge=Decimal("0"))
    entrada_cacheada_usd_por_millon: Decimal | None = Field(default=None, ge=Decimal("0"))
    busqueda_usd_por_mil: Decimal | None = Field(default=None, ge=Decimal("0"))
    fuente: Procedencia


class ModeloConfig(_ModeloConfig):
    id: str = Field(min_length=1, max_length=200)
    precios: dict[Nivel, Precios | None] = Field(default_factory=dict)
    limites: dict[Nivel, Limites] = Field(default_factory=dict)
    capacidades: Capacidades | None = None


class ProveedorConfig(_ModeloConfig):
    activo: bool = False
    nivel: Nivel = Nivel.GRATUITO
    modelo_principal: str | None = Field(default=None, min_length=1, max_length=200)
    modelo_economico: str | None = Field(default=None, min_length=1, max_length=200)
    url_base: str | None = Field(default=None, max_length=500)
    usar_gpu: bool | None = None
    contexto_tokens: int | None = Field(default=None, ge=2048, le=131072)
    esquema_enum: bool = True
    modelos: dict[str, ModeloConfig] = Field(default_factory=dict)


class PoliticaReintentos(_ModeloConfig):
    max_intentos: int = Field(default=4, ge=1, le=10)
    base_s: float = Field(default=2.0, gt=0.0, le=60.0)
    tope_s: float = Field(default=60.0, gt=0.0, le=300.0)
    respetar_retry_after: bool = True
    max_espera_aceptada_s: float = Field(default=90.0, ge=1.0, le=600.0)


class Cortacircuito(_ModeloConfig):
    fallos_para_abrir: int = Field(default=3, ge=1, le=20)
    enfriamiento_s: float = Field(default=120.0, ge=5.0, le=1800.0)


class Destino(_ModeloConfig):
    proveedor: ProveedorId
    modelo: Literal["principal", "economico"] | str = "principal"


class Ruta(_ModeloConfig):
    destinos: list[Destino] = Field(min_length=1)
    requiere: list[str] = Field(default_factory=list)


class ConfigIA(_ModeloConfig):
    version_config: int = Field(default=1, ge=1)
    proveedores: dict[ProveedorId, ProveedorConfig]
    rutas: dict[TipoTarea, Ruta]
    respaldo_general: list[ProveedorId] = Field(default_factory=list)
    respaldo_puede_gastar: bool = False
    reintentos: PoliticaReintentos = Field(default_factory=PoliticaReintentos)
    cortacircuito: Cortacircuito = Field(default_factory=Cortacircuito)
    cache_ventana_s: int = Field(default=600, ge=0, le=86400)
    tope_mensual_usd: Decimal = Field(default=Decimal("10.00"), ge=Decimal("0"))
    max_espera_turno_s: float = Field(default=90.0, ge=0.0, le=600.0)

    @model_validator(mode="after")
    def validar_reglas_pasarela(self) -> ConfigIA:
        esperados = {"gemini", "claude", "openai", "openrouter", "local"}
        if set(self.proveedores.keys()) != esperados:
            raise ValueError("proveedores debe incluir exactamente gemini, claude, openai, openrouter y local.")

        # Validar url_base por proveedor (`15` §4 y S-10/S-17)
        local_cfg = self.proveedores["local"]
        if local_cfg.url_base:
            u = urlparse(local_cfg.url_base)
            host = (u.hostname or "").lower()
            if u.scheme not in ("http", "https") or host not in _HOSTS_LOCALES:
                raise ValueError("url_base del proveedor local solo acepta 127.0.0.1, ::1 o localhost.")

        or_cfg = self.proveedores["openrouter"]
        if or_cfg.url_base:
            u = urlparse(or_cfg.url_base)
            if u.scheme != "https" or not u.netloc:
                raise ValueError("url_base de OpenRouter debe empezar con https://.")

        for prov_id in ("gemini", "claude", "openai"):
            if self.proveedores[prov_id].url_base is not None:
                raise ValueError(f"El proveedor {prov_id} no admite url_base personalizada.")

        # Validar rutas y modelos económicos declarados
        for tarea, ruta in self.rutas.items():
            for dest in ruta.destinos:
                prov = self.proveedores[dest.proveedor]
                if dest.modelo == "economico" and not prov.modelo_economico:
                    raise ValueError(
                        f"La ruta {tarea.value} apunta a 'economico' en {dest.proveedor}, "
                        "pero falta definir modelo_economico."
                    )
        return self


def buscar_modelo_config(modelos: dict[str, ModeloConfig], modelo_id: str | None) -> ModeloConfig | None:
    """Busca un modelo por ID exacto o por prefijo catalogado (p. ej. snapshot `-001`), sin inventar."""
    if not modelo_id:
        return None
    exacto = modelos.get(modelo_id)
    if exacto is not None:
        return exacto
    prefijos = [k for k in modelos if modelo_id.startswith(f"{k}-")]
    if not prefijos:
        return None
    mejor = max(prefijos, key=len)
    return modelos[mejor]


def valores_arranque_nivel(nivel: Nivel, rpm: int | None = None) -> tuple[int, float]:
    """Valores prudentes de arranque `(concurrencia, espaciado_min_s)` cuando faltan límites verificados."""
    if nivel == Nivel.GRATUITO:
        espaciado = round(60.0 / rpm * 1.1, 2) if rpm and rpm > 0 else 6.0
        return 1, espaciado
    if nivel == Nivel.PAGO:
        return 4, 0.0
    return 1, 0.0
