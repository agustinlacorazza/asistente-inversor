"""Adaptador de compatibilidad para clientes simulados v1 con `.conversar(...)` (usado en golden)."""

from __future__ import annotations

import time
from decimal import Decimal
from typing import Any, Iterator

from inversor.adaptadores.ia.proveedores.comun import sin_seguimiento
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
    """Envuelve clientes simulados de prueba con `.conversar(...)` tras el puerto `PasarelaIA`."""

    def __init__(self, perfil_ia: dict, proveedor: str | None = None, cliente: Any = None) -> None:
        self._perfil_ia = dict(perfil_ia)
        self._proveedor = proveedor or getattr(cliente, "id", None) or perfil_ia.get("proveedor") or "claude"
        self._ajustes = _ajustes_proveedor(self._perfil_ia, self._proveedor)
        self._cliente = cliente

    @property
    def proveedor_id(self) -> str:
        return self._proveedor

    @property
    def nombre(self) -> str:
        if self._cliente is not None and hasattr(self._cliente, "nombre"):
            return str(self._cliente.nombre)
        return self._proveedor.capitalize()

    @property
    def modelo(self) -> str:
        return str(self._ajustes["modelo"])

    def _ejecutar_claude_mock(
        self,
        sistema: str,
        mensaje: str,
        herramienta: str,
        esquema: dict[str, Any],
        buscar: bool,
        uso_raw: dict[str, int],
        urls_raw: dict[str, str],
    ) -> Any:
        mensajes: list[dict[str, Any]] = [{"role": "user", "content": mensaje}]
        tools: list[dict[str, Any]] = []
        if buscar:
            tools.append(
                {
                    "type": "web_search_20250305",
                    "name": "web_search",
                    "max_uses": self._ajustes["busquedas_por_analista"] or 5,
                }
            )
        tools.append({"name": herramienta, "input_schema": esquema})
        api_msgs = getattr(getattr(self._cliente, "beta", None), "messages", None) or self._cliente.messages
        for _ in range(6):
            with api_msgs.stream(
                model=self.modelo, max_tokens=4096, system=sistema, messages=mensajes, tools=tools
            ) as flujo:
                resp = flujo.get_final_message()
            uso = getattr(resp, "usage", None)
            if uso is not None:
                uso_raw["entrada"] += int(getattr(uso, "input_tokens", 0) or 0)
                uso_raw["salida"] += int(getattr(uso, "output_tokens", 0) or 0)
                srv = getattr(uso, "server_tool_use", None)
                if srv is not None:
                    uso_raw["busquedas"] += int(getattr(srv, "web_search_requests", 0) or 0)
            bloques = getattr(resp, "content", None) or ()
            for b in bloques:
                if getattr(b, "type", None) == "web_search_tool_result":
                    for it in getattr(b, "content", None) or ():
                        u = getattr(it, "url", None)
                        if u:
                            urls_raw[str(u)] = str(getattr(it, "title", "") or str(u))
                if getattr(b, "type", None) == "tool_use" and getattr(b, "name", None) == herramienta:
                    return getattr(b, "input", {})
            if getattr(resp, "stop_reason", None) != "pause_turn":
                raise ErrorIA("El modelo simulado no entregó el resultado esperado.", codigo="sin_destino")
            mensajes.append({"role": "assistant", "content": bloques})
        raise ErrorIA("Demasiadas pausas en cliente simulado.", codigo="sin_destino")

    def generar(self, pedido: PedidoLLM) -> RespuestaLLM:
        if self._cliente is None:
            raise ErrorIA("PasarelaLegada requiere un cliente simulado.", codigo="sin_destino")
        sistemas = [m.texto for m in pedido.mensajes if m.rol == "sistema"]
        usuarios = [m.texto for m in pedido.mensajes if m.rol != "sistema"]
        sistema = "\n\n".join(sistemas)
        mensaje = "\n\n".join(usuarios)
        uso_raw = {"entrada": 0, "salida": 0, "busquedas": 0}
        urls_raw: dict[str, str] = {}

        t0 = time.monotonic()
        herr_original = pedido.herramienta or pedido.tarea.value
        mapa_redactar = {
            "redactar_resumen",
            "redactar_region",
            "redactar_vigilar",
            "redactar_costos",
        }
        herr_legada = "redactar" if herr_original in mapa_redactar else herr_original
        try:
            if hasattr(self._cliente, "conversar"):
                entrega = self._cliente.conversar(
                    sistema,
                    mensaje,
                    herr_legada,
                    pedido.esquema or {},
                    _ESFUERZOS.get(pedido.esfuerzo, "medium"),
                    pedido.buscar,
                    self._ajustes,
                    uso_raw,
                    urls_raw,
                )
            elif hasattr(self._cliente, "beta") or hasattr(self._cliente, "messages"):
                entrega = self._ejecutar_claude_mock(
                    sistema,
                    mensaje,
                    herr_legada,
                    pedido.esquema or {},
                    pedido.buscar,
                    uso_raw,
                    urls_raw,
                )
            else:
                raise ErrorIA("Cliente simulado sin método compatible.", codigo="sin_destino")
        except Exception as e:
            raise ErrorIA(str(e), codigo="sin_destino") from e
        if herr_original in mapa_redactar and isinstance(entrega, dict):
            if herr_original == "redactar_resumen":
                entrega = {"resumen": entrega.get("resumen", []), "por_que": entrega.get("por_que", [])}
            elif herr_original == "redactar_region":
                et = getattr(pedido.etiqueta, "value", pedido.etiqueta)
                if et == "mundo":
                    entrega = {"mes": entrega.get("mundo_mes", ""), "anio": entrega.get("mundo_anio", "")}
                else:
                    entrega = {"mes": entrega.get("argentina_mes", ""), "anio": entrega.get("argentina_anio", "")}
            elif herr_original == "redactar_vigilar":
                entrega = {"que_vigilar": entrega.get("que_vigilar", [])}
            elif herr_original == "redactar_costos":
                entrega = {
                    "parrafos": list(
                        entrega.get("por_que")
                        or ["Los costos estimados de operación figuran en el informe por reglas."]
                    )
                }
        latencia_ms = max(0, int((time.monotonic() - t0) * 1000))

        uso = Uso(
            entrada=int(uso_raw.get("entrada", 0)),
            salida=int(uso_raw.get("salida", 0)),
            entrada_cacheada=0,
            busquedas=int(uso_raw.get("busquedas", 0)),
        )
        fuentes = {sin_seguimiento(u): t for u, t in urls_raw.items() if sin_seguimiento(u)}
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
        return []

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
        return ResultadoPrueba(
            proveedor=proveedor,  # type: ignore[arg-type]
            ok=False,
            estado="sin_clave",
            aviso="PasarelaLegada solo ejecuta clientes simulados de prueba.",
            latencia_ms=0,
            genero=False,
            uso=None,
        )
