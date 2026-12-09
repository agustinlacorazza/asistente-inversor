"""Esquemas Pydantic de IA en la API (`16` §2.7)."""

from __future__ import annotations

from pydantic import Field, SecretStr

from inversor.aplicacion.modelos_ia import EstadoProveedor, ResultadoPrueba

from .comunes import DecimalTexto, Modelo, ProveedorId


class EstadoIAAPI(Modelo):
    proveedores: list[EstadoProveedor]
    tope_mensual_usd: DecimalTexto
    gasto_mes_usd: DecimalTexto
    proveedor_preferido: ProveedorId | None = None


class PedidoClaveIA(Modelo):
    clave: SecretStr = Field(min_length=8, max_length=1000)
    probar: bool = True


class RespuestaGuardadoClaveIA(Modelo):
    ok: bool
    prueba: ResultadoPrueba | None = None
