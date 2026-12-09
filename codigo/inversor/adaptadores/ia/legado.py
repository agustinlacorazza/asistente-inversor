"""Adaptador legado que implementa `PasarelaIA` envolviendo `proveedores.py` (`16` D-21)."""

from __future__ import annotations

import time
from decimal import Decimal
from typing import Any, Iterator

from inversor.adaptadores.ia import proveedores
from inversor.aplicacion.modelos_ia import (
    ErrorIA,
    EstadoProveedor,
    Estimacion,
    Fragmento,
    Nivel,
    PedidoLLM,
    RespuestaLLM,
    ResultadoPrueba,
    Uso,
)

_ESFUERZOS = {"bajo": "low", "medio": "medium", "alto": "high"}
_PROVEEDORES_V1 = ("claude", "openai", "gemini")


def _ajustes_proveedor(perfil_ia: dict, nombre: str) -> dict[str, Any]:
    if nombre not in _PROVEEDORES_V1:
        return {
            "proveedor": nombre,
            "modelo": "local",
            "precios": {"entrada_usd_por_millon": 0, "salida_usd_por_millon": 0, "busqueda_usd_por_mil": 0},
            "busquedas_por_analista": int(perfil_ia.get("busquedas_por_analista", 0)),
            "dominios": list(perfil_ia.get("dominios") or ()),
        }
    propios = perfil_ia if nombre == "claude" else perfil_ia[nombre]
    return {
        "proveedor": nombre,
        "modelo": propios["modelo"],
        "precios": propios["precios"],
        "busquedas_por_analista": int(perfil_ia.get("busquedas_por_analista", 0)),
        "dominios": list(perfil_ia.get("dominios") or ()),
    }


def _costo_decimal(uso: Uso, precios: dict[str, Any]) -> Decimal:
    entrada = Decimal(str(uso.entrada)) * Decimal(str(precios.get("entrada_usd_por_millon", 0))) / Decimal("1000000")
    salida = Decimal(str(uso.salida)) * Decimal(str(precios.get("salida_usd_por_millon", 0))) / Decimal("1000000")
    busq = Decimal(str(uso.busquedas)) * Decimal(str(precios.get("busqueda_usd_por_mil", 0))) / Decimal("1000")
    return entrada + salida + busq


class PasarelaLegada:
    """Envuelve `proveedores.py` tras el puerto `PasarelaIA` (`16` D-21, reemplazado por completo en E8a)."""

    def __init__(self, perfil_ia: dict, proveedor: str | None = None, cliente: Any = None) -> None:
        self._perfil_ia = dict(perfil_ia)
        self._proveedor = proveedor or getattr(cliente, "id", None) or perfil_ia.get("proveedor") or "claude"
        self._ajustes = _ajustes_proveedor(self._perfil_ia, self._proveedor)
        self._cliente = cliente
        self._adaptador: Any = None

    def _asegurar_adaptador(self) -> Any:
        if self._adaptador is not None:
            return self._adaptador
        if self._cliente is not None and hasattr(self._cliente, "conversar"):
            self._adaptador = self._cliente
            return self._adaptador
        self._adaptador = proveedores.crear(self._proveedor, self._cliente)
        return self._adaptador

    @property
    def proveedor_id(self) -> str:
        return self._proveedor

    @property
    def nombre(self) -> str:
        if self._cliente is not None and hasattr(self._cliente, "nombre"):
            return str(self._cliente.nombre)
        clase = proveedores.CLASES.get(self._proveedor)
        return str(getattr(clase, "nombre", self._proveedor.capitalize()))

    @property
    def modelo(self) -> str:
        return str(self._ajustes["modelo"])

    def generar(self, pedido: PedidoLLM) -> RespuestaLLM:
        adaptador = self._asegurar_adaptador()
        sistemas = [m.texto for m in pedido.mensajes if m.rol == "sistema"]
        usuarios = [m.texto for m in pedido.mensajes if m.rol != "sistema"]
        sistema = "\n\n".join(sistemas)
        mensaje = "\n\n".join(usuarios)
        uso_raw = {"entrada": 0, "salida": 0, "busquedas": 0}
        urls_raw: dict[str, str] = {}

        t0 = time.monotonic()
        try:
            entrega = adaptador.conversar(
                sistema,
                mensaje,
                pedido.herramienta or pedido.tarea.value,
                pedido.esquema or {},
                _ESFUERZOS.get(pedido.esfuerzo, "medium"),
                pedido.buscar,
                self._ajustes,
                uso_raw,
                urls_raw,
            )
        except Exception as e:
            raise ErrorIA(str(e), codigo="sin_destino") from e
        latencia_ms = max(0, int((time.monotonic() - t0) * 1000))

        uso = Uso(
            entrada=int(uso_raw.get("entrada", 0)),
            salida=int(uso_raw.get("salida", 0)),
            entrada_cacheada=0,
            busquedas=int(uso_raw.get("busquedas", 0)),
        )
        fuentes = {proveedores.sin_seguimiento(u): t for u, t in urls_raw.items()}
        costo = _costo_decimal(uso, self._ajustes["precios"])

        if pedido.esquema is not None:
            if not isinstance(entrega, dict):
                raise ErrorIA("La respuesta del modelo no devolvió un objeto válido.", codigo="sin_destino")
            datos, texto = entrega, None
        else:
            texto_str = entrega if isinstance(entrega, str) else str(entrega)
            datos, texto = None, texto_str

        return RespuestaLLM(
            datos=datos,
            texto=texto,
            uso=uso,
            fuentes=fuentes,
            proveedor=self._proveedor,
            modelo=self.modelo,
            nivel=Nivel.PAGO,
            latencia_ms=latencia_ms,
            primer_token_ms=latencia_ms,
            intentos=1,
            respaldo_de=None,
            desde_cache=False,
            costo_usd=costo,
        )

    def transmitir(self, pedido: PedidoLLM) -> Iterator[Fragmento | RespuestaLLM]:
        yield Fragmento(tipo="avance", texto=None, tokens_salida=0, transcurrido_ms=0)
        yield self.generar(pedido)

    def estado(self) -> list[EstadoProveedor]:
        crudo = proveedores.estado(self._perfil_ia)
        salida: list[EstadoProveedor] = []
        for op in crudo.get("opciones", ()):
            pid = op["id"]
            if pid not in ("gemini", "claude", "openai", "openrouter", "local"):
                continue
            origen = op.get("origen")
            origen_norm = (
                "almacen"
                if origen == "guardada"
                else ("entorno" if origen == "entorno" else ("sesion_ant" if origen == "sesion" else None))
            )
            salida.append(
                EstadoProveedor(
                    proveedor=pid,
                    activo=pid == self._proveedor or bool(op.get("listo")),
                    nivel=Nivel.PAGO,
                    estado="listo" if op.get("listo") else "sin_clave",
                    texto=op.get("aviso") or ("Listo" if op.get("listo") else "Sin configurar"),
                    hasta=None,
                    origen_clave=origen_norm,
                    modelo_principal=op.get("modelo"),
                    modelo_economico=None,
                    limites_verificados=False,
                    cuota_hoy_usados=0,
                    cuota_hoy_limite=None,
                    ultimo_error=None,
                )
            )
        return salida

    def estimar(self, pedidos: list[PedidoLLM]) -> Estimacion:
        n = len(pedidos)
        return Estimacion(
            pedidos=n,
            costo_usd_min=Decimal("0"),
            costo_usd_max=None,
            segundos_min=n * 2,
            segundos_max=n * 15 if n else 0,
            entra_en_tope=None,
            avisos=[],
        )

    def probar(self, proveedor: str, generar: bool = False) -> ResultadoPrueba:
        t0 = time.monotonic()
        clave = proveedores.clave_activa(proveedor)
        if not clave:
            return ResultadoPrueba(
                proveedor=proveedor,  # type: ignore[arg-type]
                ok=False,
                estado="sin_clave",
                aviso="No hay clave cargada para este proveedor.",
                latencia_ms=0,
                genero=False,
                uso=None,
            )
        try:
            res = proveedores.probar(proveedor, clave, self._perfil_ia)
            return ResultadoPrueba(
                proveedor=proveedor,  # type: ignore[arg-type]
                ok=True,
                estado="listo",
                aviso=res.get("aviso"),
                latencia_ms=max(0, int((time.monotonic() - t0) * 1000)),
                genero=bool(generar),
                uso=None,
            )
        except Exception as e:
            return ResultadoPrueba(
                proveedor=proveedor,  # type: ignore[arg-type]
                ok=False,
                estado="clave_rechazada",
                aviso=str(e),
                latencia_ms=max(0, int((time.monotonic() - t0) * 1000)),
                genero=False,
                uso=None,
            )
