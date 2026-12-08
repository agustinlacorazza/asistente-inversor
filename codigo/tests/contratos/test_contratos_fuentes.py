"""Pruebas de contrato para las 6 fuentes externas (7 casos por fuente) usando httpx2.MockTransport."""

from __future__ import annotations

import json
from datetime import date, datetime, timezone
from pathlib import Path

import httpx2
import pytest
from inversor.adaptadores.base.adaptador import RepositorioSQLite
from inversor.adaptadores.fuentes import (
    argentinadatos,
    bcra,
    byma,
    data912,
    dolarapi,
    ingesta,
)
from inversor.adaptadores.fuentes.http import ClienteHttp, ErrorFuente
from inversor.adaptadores.fuentes.yahoo import yahoo
from inversor.config.carga import config

CASOS = ("normal", "vacia", "campo_faltante", "tipo_inesperado", "http_429", "http_500", "redireccion")


def _payload_normal_por_url(url: str) -> tuple[int, object, dict[str, str]]:
    if "api.bcra.gob.ar" in url:
        return (
            200,
            {
                "status": 200,
                "metadata": {"resultset": {"count": 1, "offset": 0, "limit": 3000}},
                "results": [{"idVariable": 1, "detalle": [{"fecha": "2026-12-05", "valor": 29500.0}]}],
            },
            {},
        )
    if "api.argentinadatos.com/v1/feriados" in url:
        return 200, [{"fecha": "2026-12-08", "tipo": "inamovible", "nombre": "Inmaculada Concepción"}], {}
    if "finanzas/indices/riesgo-pais" in url:
        return 200, [{"fecha": "2026-12-05", "valor": 750}], {}
    if "cotizaciones/dolares" in url:
        return 200, [{"fecha": "2026-12-05", "compra": 1180.0, "venta": 1200.0}], {}
    if "finanzas/letras" in url:
        return 200, [{"simbolo": "S30J6", "precio": 105.2}], {}
    if "finanzas/tasas/plazoFijo" in url:
        return 200, [{"entidad": "Banco Nación", "tnaClientes": 0.34}], {}
    if "finanzas/fci/" in url:
        return 200, [{"fondo": "Fondo Alfa", "vcp": 1234.5, "patrimonio": 5000000.0, "fecha": "2026-12-05"}], {}
    if "dolarapi.com" in url:
        return (
            200,
            [
                {"casa": "contadoconliqui", "compra": 1190.0, "venta": 1210.0},
                {"casa": "bolsa", "compra": 1180.0, "venta": 1190.0},
                {"casa": "oficial", "compra": 1000.0, "venta": 1040.0},
            ],
            {},
        )
    if "data912.com/historical/bonds" in url:
        return 200, [{"date": "2026-12-05", "c": 65.5}], {}
    if "data912.com/live/ccl" in url:
        return 200, [{"ticker_ar": "GGAL", "CCL_mark": 1205.0}], {}
    if "data912.com/live/" in url:
        return 200, [{"symbol": "AL30", "c": 75000.0, "v": 1500000, "pct_change": 1.2}], {}
    if "bymadata.com.ar" in url:
        return 200, {"data": [{"symbol": "PESOS1D", "daysToMaturity": 1, "trade": 36.5}]}, {}
    if "finance.yahoo.com" in url:
        ts = int(datetime(2026, 12, 5, 18, 0, tzinfo=timezone.utc).timestamp())
        return (
            200,
            {
                "chart": {
                    "result": [
                        {
                            "meta": {"gmtoffset": -18000},
                            "timestamp": [ts],
                            "indicators": {"adjclose": [{"adjclose": [590.25]}], "quote": [{"close": [590.25]}]},
                        }
                    ]
                }
            },
            {},
        )
    return 404, {"error": "url inesperada"}, {}


def _respuesta_para_caso(fuente: str, caso: str, request: httpx2.Request) -> httpx2.Response:
    url = str(request.url)
    if caso == "http_429":
        return httpx2.Response(429, headers={"Retry-After": "0"}, text="rate limit")
    if caso == "http_500":
        return httpx2.Response(500, text="server error")
    if caso == "redireccion":
        if "redirigido=1" not in url:
            sep = "&" if "?" in url else "?"
            return httpx2.Response(302, headers={"Location": f"{url}{sep}redirigido=1"})
        estado, cuerpo, _ = _payload_normal_por_url(url)
        return httpx2.Response(estado, json=cuerpo)
    if caso == "normal":
        estado, cuerpo, hdr = _payload_normal_por_url(url)
        return httpx2.Response(estado, headers=hdr, json=cuerpo)
    if caso == "vacia":
        if fuente == "bcra":
            return httpx2.Response(200, json={"metadata": {"resultset": {"count": 0}}, "results": []})
        if fuente == "yahoo":
            return httpx2.Response(200, json={"chart": {"result": []}})
        if fuente == "byma":
            return httpx2.Response(200, json={"data": []})
        return httpx2.Response(200, json=[])
    if caso == "campo_faltante":
        if fuente == "bcra":
            return httpx2.Response(
                200,
                json={"metadata": {"resultset": {"count": 1}}, "results": [{"detalle": [{"valor": 100}]}]},
            )
        if fuente == "yahoo":
            return httpx2.Response(200, json={"chart": {"result": [{"meta": {}}]}})
        if fuente == "byma":
            return httpx2.Response(200, json={"data": [{"otro": 1}]})
        return httpx2.Response(200, json=[{"solo_esto": 1}])
    # tipo_inesperado
    if fuente in ("bcra", "yahoo", "byma"):
        return httpx2.Response(200, json="texto inesperado en lugar de objeto")
    return httpx2.Response(200, json={"inesperado": "objeto en vez de lista"})


def _llamar_fuente(fuente: str, cliente: ClienteHttp) -> object:
    if fuente == "bcra":
        return bcra.bcra("1", date(2026, 12, 1), cliente=cliente)
    if fuente == "argentinadatos":
        return argentinadatos.riesgo_pais(cliente=cliente)
    if fuente == "dolarapi":
        return dolarapi.dolares_hoy(cliente=cliente)
    if fuente == "data912":
        return data912.en_vivo("arg_bonds", cliente=cliente)
    if fuente == "byma":
        return byma.caucion(cliente=cliente)
    if fuente == "yahoo":
        return yahoo("SPY", cliente=cliente)
    raise AssertionError(fuente)


@pytest.mark.parametrize("fuente", ["bcra", "argentinadatos", "dolarapi", "data912", "byma", "yahoo"])
@pytest.mark.parametrize("caso", CASOS)
def test_contratos_7_casos_por_fuente(fuente: str, caso: str, tmp_path: Path):
    repo = RepositorioSQLite.abrir(tmp_path / "contrato.db")
    try:
        transport = httpx2.MockTransport(lambda req: _respuesta_para_caso(fuente, caso, req))
        cliente = ClienteHttp(repo=repo, transport=transport, espera_base=0.0)
        try:
            if caso in ("normal", "redireccion"):
                resultado = _llamar_fuente(fuente, cliente)
                assert resultado
            elif caso == "vacia":
                if fuente in ("data912", "dolarapi", "byma", "bcra", "argentinadatos"):
                    res = _llamar_fuente(fuente, cliente)
                    assert res == [] or res == {}
                else:
                    with pytest.raises(ErrorFuente):
                        _llamar_fuente(fuente, cliente)
            else:
                # campo_faltante, tipo_inesperado, http_429, http_500 -> nunca tumba fuera de ErrorFuente controlada
                if caso == "campo_faltante" and fuente in ("dolarapi", "byma"):
                    assert _llamar_fuente(fuente, cliente) == ([] if fuente == "byma" else {})
                elif caso == "campo_faltante" and fuente == "data912":
                    with pytest.raises(ErrorFuente):
                        _llamar_fuente(fuente, cliente)
                else:
                    with pytest.raises(ErrorFuente):
                        _llamar_fuente(fuente, cliente)
        finally:
            cliente.cerrar()
    finally:
        repo.cerrar()


def test_ingesta_no_se_detiene_ante_fallas_parciales_de_fuentes(tmp_path: Path):
    repo = RepositorioSQLite.abrir(tmp_path / "ingesta.db")
    universo = config("universo")
    bonos_datos = config("bonos")

    def handler(req: httpx2.Request) -> httpx2.Response:
        url = str(req.url)
        if "dolarapi.com" in url or "bymadata.com.ar" in url:
            return httpx2.Response(500, text="caida")
        estado, cuerpo, hdr = _payload_normal_por_url(url)
        return httpx2.Response(estado, headers=hdr, json=cuerpo)

    cliente = ClienteHttp(repo=repo, transport=httpx2.MockTransport(handler), espera_base=0.0)
    try:
        estado = ingesta.actualizar(
            repo,
            universo,
            bonos_datos,
            date(2026, 12, 8),
            log=lambda _m: None,
            cliente=cliente,
        )
    finally:
        cliente.cerrar()
        repo.cerrar()

    assert any(e["ok"] for e in estado)
    assert any(not e["ok"] for e in estado)
