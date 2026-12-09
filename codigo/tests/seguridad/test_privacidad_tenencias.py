"""Pruebas de privacidad de tenencias: nunca llegan a la IA ni al registro (`12` E12 y `05` §9)."""

from __future__ import annotations

import logging
import threading
from pathlib import Path
from unittest import mock

from inversor.adaptadores.base import RepositorioSQLite, auditoria, cartera_repo
from inversor.api import dependencias as deps
from inversor.aplicacion import ia as app_ia
from inversor.aplicacion.modelos_ia import Nivel, PedidoLLM, RespuestaLLM, Uso
from inversor.nucleo import rutas

from tests import base_de_prueba


def _datos_herramienta(h: str) -> dict:
    if h == "entregar_informe":
        return {
            "ultimo_mes": "Mercado calmo.",
            "ultimo_anio": "Año estable.",
            "claves": ["Sin novedades."],
            "riesgos": ["Riesgo general."],
            "fuentes": [],
        }
    if h == "proponer":
        return {"ajustes": [], "razonamiento": ["Sin cambios."], "riesgos": ["Volatilidad."]}
    if h == "revisar":
        return {"veredicto": "aprobar", "objeciones": []}
    if h == "verificar":
        return {"correcto": True, "problemas": []}
    if h == "explicar":
        return {"parrafos": ["Planes alineados."]}
    if h == "redactar_resumen":
        return {"resumen": ["Panorama estable."], "por_que": ["Reglas cumplidas."]}
    if h == "redactar_region":
        return {"mes": "Estable.", "anio": "Moderado."}
    if h == "redactar_vigilar":
        return {"que_vigilar": ["Próxima licitación."]}
    if h == "redactar_costos":
        return {"parrafos": ["Costos acotados."]}
    return {}


class _PasarelaEspia:
    id = "gemini"
    proveedor_id = "gemini"

    def __init__(self) -> None:
        self.pedidos_crudos: list[str] = []
        self._lock = threading.Lock()

    def generar(self, pedido: PedidoLLM) -> RespuestaLLM:
        texto = "\n".join(m.texto for m in pedido.mensajes)
        with self._lock:
            self.pedidos_crudos.append(texto)
        return RespuestaLLM(
            datos=_datos_herramienta(pedido.herramienta or ""),
            texto=None,
            uso=Uso(entrada=50, salida=25),
            fuentes={},
            proveedor="gemini",
            modelo="gemini-simulado",
            nivel=Nivel.GRATUITO,
            latencia_ms=1,
        )


def test_tenencias_reales_nunca_llegan_a_ia_ni_al_registro(tmp_path: Path, caplog):
    datos = tmp_path / "datos"
    informes = tmp_path / "informes"
    db_path = datos / "inversor.db"
    conn = base_de_prueba.crear(db_path)
    repo = RepositorioSQLite(conn)
    espia = _PasarelaEspia()

    try:
        cartera_repo.agregar_tenencia(
            repo.conexion,
            fecha="2026-12-08",
            broker="balanz",
            ticker="TICKER_SECRETO_E12",
            tipo="manual",
            cantidad=987654.0,
            moneda="ARS",
            origen="manual",
            precio_promedio="43210",
        )

        with (
            mock.patch.object(rutas, "DATOS", datos),
            mock.patch.object(rutas, "INFORMES", informes),
            caplog.at_level(logging.DEBUG),
        ):
            informe = deps.correr_mensual(repo, ia=False, actualizar_datos=False, log=lambda _: None, guardar=True)
            deps.agregar_tenencia_real(
                repo,
                fecha="2026-12-08",
                broker="cocos",
                ticker="TENENCIA_PRIVADA_ABC",
                cantidad=765432.0,
                moneda="USD",
                precio_promedio="12345",
            )
            with mock.patch.object(deps, "crear_pasarela_ia", return_value=espia):
                deps.correr_analisis_ia(
                    repo,
                    int(informe["corrida"]),
                    informe,
                    proveedor="gemini",
                    log=lambda _: None,
                )

            datos_aud = repo.conexion.execute("SELECT detalle_json, objeto FROM auditoria").fetchall()
            auditoria_txt = " ".join(f"{r[0]} {r[1]}" for r in datos_aud)
            bloque = app_ia.construir_foto_compacta(informe, app_ia.marcas(informe))
            todo_ia = "\n".join(espia.pedidos_crudos) + "\n" + bloque
            todo_logs = caplog.text + "\n" + auditoria_txt

            assert espia.pedidos_crudos, "La pasarela espía debe haber recibido pedidos"
            for secreto in (
                "TICKER_SECRETO_E12",
                "TENENCIA_PRIVADA_ABC",
                "987654",
                "765432",
                "43210",
                "12345",
            ):
                assert secreto not in todo_ia, f"Se filtró {secreto} a la IA"
                assert secreto not in todo_logs, f"Se filtró {secreto} al registro o auditoría"
    finally:
        repo.cerrar()
        assert auditoria.verificar_cadena
