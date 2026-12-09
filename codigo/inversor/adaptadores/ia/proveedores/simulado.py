"""Adaptador simulado determinista para pruebas de pasarela y seguridad (`15` §2 y §13)."""

from __future__ import annotations

from typing import Any, Callable, Iterator

from inversor.aplicacion.modelos_ia import (
    Capacidades,
    ErrorLLM,
    Fragmento,
    LimitesInformados,
    ModeloDisponible,
    Nivel,
    PedidoLLM,
    RespuestaLLM,
    ResultadoPrueba,
    TipoError,
    Uso,
)


class ErrorProveedorSimulado(RuntimeError):
    """Error controlado lanzado por `ProveedorSimulado`."""

    def __init__(self, error_llm: ErrorLLM, limites: LimitesInformados | None = None) -> None:
        super().__init__(error_llm.mensaje_publico)
        self.error_llm = error_llm
        self.limites = limites


class ProveedorSimulado:
    """Simula respuestas, latencias, fragmentos, errores y límites sin llamadas externas."""

    def __init__(
        self,
        proveedor_id: str,
        *,
        texto_ok: str = "Respuesta simulada.",
        datos_ok: dict[str, Any] | None = None,
        fuentes_ok: dict[str, str] | None = None,
        respuestas: list[ErrorLLM | RespuestaLLM | Exception] | None = None,
        fragmentos_antes_de_fallar: list[Fragmento] | None = None,
        generador_texto: Callable[[str, PedidoLLM], str] | None = None,
        capacidades_modelo: Capacidades | None = None,
        modelos_lista: list[ModeloDisponible] | None = None,
        limites_resp: LimitesInformados | None = None,
        nivel: Nivel = Nivel.GRATUITO,
        uso_ok: Uso | None = None,
    ) -> None:
        self.id = proveedor_id
        self._texto_ok = texto_ok
        self._datos_ok = datos_ok
        self._fuentes_ok = dict(fuentes_ok or {})
        self._cola: list[ErrorLLM | RespuestaLLM | Exception] = list(respuestas or [])
        self._fragmentos_antes = list(fragmentos_antes_de_fallar or [])
        self._generador_texto = generador_texto
        self._capacidades = capacidades_modelo or Capacidades(
            busqueda_web=True,
            salida_estructurada=True,
            transmision=False,
            cache_prompt=False,
            razonamiento=False,
            contexto_max_tokens=128000,
        )
        self._modelos = modelos_lista or [
            ModeloDisponible(id=f"{proveedor_id}-test", nombre=f"{proveedor_id} test", contexto_max_tokens=128000)
        ]
        self._limites_resp = limites_resp
        self._nivel = nivel
        self._uso_ok = uso_ok or Uso(entrada=100, salida=50)
        self.llamadas: list[tuple[str, PedidoLLM, float]] = []
        self.pruebas_conexion: int = 0

    def _construir_respuesta(self, modelo: str, pedido: PedidoLLM) -> RespuestaLLM:
        if self._cola:
            elemento = self._cola.pop(0)
            if isinstance(elemento, ErrorLLM):
                raise ErrorProveedorSimulado(elemento, limites=self._limites_resp)
            if isinstance(elemento, Exception):
                raise elemento
            return elemento
        texto = self._generador_texto(modelo, pedido) if self._generador_texto else self._texto_ok
        datos = self._datos_ok
        if pedido.esquema is not None and datos is None:
            datos = {"resultado": texto}
        return RespuestaLLM(
            datos=datos,
            texto=None if pedido.esquema is not None else texto,
            uso=self._uso_ok,
            fuentes=dict(self._fuentes_ok),
            proveedor=self.id,
            modelo=modelo,
            nivel=self._nivel,
            latencia_ms=10,
            primer_token_ms=5 if self._capacidades.transmision else None,
            intentos=1,
            desde_cache=False,
        )

    def generar(self, modelo: str, pedido: PedidoLLM, limite_s: float) -> RespuestaLLM:
        self.llamadas.append((modelo, pedido, limite_s))
        return self._construir_respuesta(modelo, pedido)

    def transmitir(self, modelo: str, pedido: PedidoLLM, limite_s: float) -> Iterator[Fragmento | RespuestaLLM]:
        self.llamadas.append((modelo, pedido, limite_s))
        if self._fragmentos_antes and self._cola and isinstance(self._cola[0], (ErrorLLM, Exception)):
            for frag in self._fragmentos_antes:
                yield frag
            err = self._cola.pop(0)
            if isinstance(err, ErrorLLM):
                raise ErrorProveedorSimulado(err, limites=self._limites_resp)
            raise err
        resp = self._construir_respuesta(modelo, pedido)
        if resp.texto:
            yield Fragmento(tipo="texto", texto=resp.texto[:10], tokens_salida=2, transcurrido_ms=2)
        yield resp

    def probar_conexion(self) -> ResultadoPrueba:
        self.pruebas_conexion += 1
        return ResultadoPrueba(
            proveedor=self.id,  # type: ignore[arg-type]
            ok=True,
            estado="listo",
            modelos_texto=[m.id for m in self._modelos],
            faltan=[],
            aviso=None,
            latencia_ms=5,
            genero=False,
        )

    def listar_modelos(self) -> list[ModeloDisponible]:
        return list(self._modelos)

    def capacidades(self, modelo: str) -> Capacidades:
        return self._capacidades

    def clasificar_error(self, error: Exception) -> ErrorLLM:
        if isinstance(error, ErrorProveedorSimulado):
            return error.error_llm
        return ErrorLLM(tipo=TipoError.TRANSITORIO, http_estado=500, mensaje_publico="Error simulado.")

    def limites_informados(self, respuesta_cruda: Any) -> LimitesInformados | None:
        if isinstance(respuesta_cruda, ErrorProveedorSimulado):
            return respuesta_cruda.limites
        return self._limites_resp
