"""Pruebas de cliente HTTP común (T10, 20 MB, 404, 429, 304, incremental <=10%), migración 4 y feriados."""

from __future__ import annotations

import sqlite3
from datetime import date, datetime, timezone
from pathlib import Path

import httpx2
import pytest
from inversor.adaptadores.base import conexion
from inversor.adaptadores.base.adaptador import RepositorioSQLite
from inversor.adaptadores.fuentes import argentinadatos, ingesta
from inversor.adaptadores.fuentes.http import ClienteHttp, ErrorFuente
from inversor.config.carga import config


def test_migracion_4_desde_v3_conserva_datos_y_migra_cache_sin_borrarla(tmp_path: Path):
    db_path = tmp_path / "vieja.db"
    cache_dir = tmp_path / "cache"
    cache_dir.mkdir()
    (cache_dir / "abc123.json").write_text('{"ok": true, "valor": 42}', encoding="utf-8")

    # Armar una base en versión 3 directamente antes de reabrir con migración 4
    conn = sqlite3.connect(db_path)
    conn.execute("CREATE TABLE version_esquema (version INTEGER PRIMARY KEY, aplicada TEXT)")
    from inversor.adaptadores.base.migraciones import MIGRACIONES

    for num, sentencias in MIGRACIONES:
        if num <= 3:
            for s in sentencias:
                conn.execute(s)
            conn.execute("INSERT INTO version_esquema VALUES (?, '2026-12-01T00:00:00Z')", (num,))
    conn.execute("INSERT INTO corridas VALUES (1, '2026-12-01', '2026-12-01T12:00:00', 'ok', '{}', NULL)")
    conn.commit()
    conn.close()

    base = conexion.abrir(db_path)
    try:
        version = base.execute("SELECT MAX(version) FROM version_esquema").fetchone()[0]
        assert version >= 4
        assert base.execute("SELECT COUNT(*) FROM corridas").fetchone()[0] == 1
        filas_cache = base.execute("SELECT clave, cuerpo, bytes FROM respuestas_fuente").fetchall()
        assert len(filas_cache) == 1
        assert filas_cache[0][0] == "abc123"
        assert (cache_dir / "abc123.json").is_file()
    finally:
        base.close()


def test_http_cabeceras_t10_limite_20mb_y_404_sin_reintentos(tmp_path: Path):
    vistas: list[httpx2.Request] = []

    def handler(req: httpx2.Request) -> httpx2.Response:
        vistas.append(req)
        url = str(req.url)
        if "grande" in url:
            return httpx2.Response(200, content=b"x" * (20 * 1024 * 1024 + 10))
        if "notfound" in url:
            return httpx2.Response(404, text="no existe")
        return httpx2.Response(200, json=[{"fecha": "2026-12-08", "valor": 700}])

    cliente = ClienteHttp(transport=httpx2.MockTransport(handler), espera_base=0.0)
    try:
        res = cliente.solicitar_json("https://ejemplo.local/dato", fuente="Prueba")
        assert res.datos[0]["valor"] == 700
        assert vistas[0].headers.get("User-Agent") == "Inversor/3 (uso personal)"

        vistas.clear()
        with pytest.raises(ErrorFuente):
            cliente.solicitar_json("https://ejemplo.local/notfound", fuente="Prueba", usar_copia=False)
        assert len(vistas) == 1  # 4xx (salvo 429) no reintenta

        with pytest.raises(ErrorFuente):
            cliente.solicitar_json("https://ejemplo.local/grande", fuente="Prueba", usar_copia=False)
    finally:
        cliente.cerrar()


def test_http_429_reintenta_y_copia_local_informa_fecha(tmp_path: Path):
    repo = RepositorioSQLite.abrir(tmp_path / "copia.db")
    intentos = {"n": 0}
    caida = {"on": False}

    def handler(req: httpx2.Request) -> httpx2.Response:
        intentos["n"] += 1
        if caida["on"]:
            return httpx2.Response(503, text="caida")
        if intentos["n"] == 1:
            return httpx2.Response(429, headers={"Retry-After": "0"}, text="esperar")
        return httpx2.Response(
            200,
            headers={"ETag": '"v1"'},
            json=[{"fecha": "2026-12-05", "valor": 750}],
        )

    class _RelojFijo:
        def ahora(self) -> datetime:
            return datetime(2026, 12, 5, 15, 0, tzinfo=timezone.utc)

    cliente = ClienteHttp(repo=repo, transport=httpx2.MockTransport(handler), espera_base=0.0, reloj=_RelojFijo())
    try:
        r1 = argentinadatos.riesgo_pais(cliente=cliente)
        assert r1 == [(date(2026, 12, 5), 750.0)]
        assert intentos["n"] == 2  # reintentó el 429

        caida["on"] = True
        copias_antes = list(cliente.copias_usadas)
        r2 = argentinadatos.riesgo_pais(cliente=cliente)
        assert r2 == [(date(2026, 12, 5), 750.0)]
        assert len(cliente.copias_usadas) == len(copias_antes) + 1
        aviso = cliente.copias_usadas[-1]["mensaje"]
        assert "05/12/2026" in aviso
        assert "la fuente no respondió" in aviso
    finally:
        cliente.cerrar()
        repo.cerrar()


def test_segunda_descarga_incremental_baja_menos_del_10_pct_y_guarda_feriados_y_eventos(tmp_path: Path):
    repo = RepositorioSQLite.abrir(tmp_path / "incremental.db")
    universo = config("universo")
    bonos_datos = config("bonos")
    etags: dict[str, str] = {}

    def handler(req: httpx2.Request) -> httpx2.Response:
        url = str(req.url)
        inm = req.headers.get("If-None-Match")
        if inm and etags.get(url) == inm:
            return httpx2.Response(304, headers={"ETag": inm})

        if "finance.yahoo.com" in url:
            if "period1=0" in url:
                # Historia larga en primera corrida
                base_ts = int(datetime(2020, 1, 2, 18, 0, tzinfo=timezone.utc).timestamp())
                ts = [base_ts + i * 86400 for i in range(400)]
                px = [400.0 + i * 0.5 for i in range(400)]
            else:
                # Incremental: solo últimos días
                ts = [int(datetime(2026, 12, 5, 18, 0, tzinfo=timezone.utc).timestamp())]
                px = [590.0]
            cuerpo = {
                "chart": {
                    "result": [
                        {
                            "meta": {"gmtoffset": -18000},
                            "timestamp": ts,
                            "indicators": {"adjclose": [{"adjclose": px}], "quote": [{"close": px}]},
                        }
                    ]
                }
            }
            etag = f'"{hash(url) & 0xFFFF}"'
            etags[url] = etag
            return httpx2.Response(200, headers={"ETag": etag}, json=cuerpo)

        if "api.bcra.gob.ar" in url:
            es_largo = "desde=2013" in url or "desde=2014" in url
            detalle = [{"fecha": "2026-12-05", "valor": 30000.0 + i * 0.1} for i in range(200 if es_largo else 1)]
            cuerpo = {
                "metadata": {"resultset": {"count": len(detalle)}},
                "results": [{"detalle": detalle}],
            }
        elif "api.argentinadatos.com/v1/feriados" in url:
            cuerpo = [{"fecha": "2026-12-08", "tipo": "inamovible", "nombre": "Inmaculada Concepción"}]
        elif "finanzas/indices/riesgo-pais" in url:
            cuerpo = [{"fecha": f"2026-11-{(i % 28) + 1:02d}", "valor": 700 + i} for i in range(150)]
        elif "cotizaciones/dolares" in url:
            cuerpo = [{"fecha": f"2026-11-{(i % 28) + 1:02d}", "venta": 1200 + i} for i in range(150)]
        elif "finanzas/letras" in url:
            cuerpo = [{"simbolo": "S30J6", "precio": 105.0}]
        elif "finanzas/tasas/plazoFijo" in url:
            cuerpo = [{"entidad": "Nación", "tnaClientes": 0.35}]
        elif "finanzas/fci/" in url:
            cuerpo = [{"fondo": "Fondo A", "vcp": 1000.0, "patrimonio": 1e6, "fecha": "2026-12-05"}]
        elif "dolarapi.com" in url:
            cuerpo = [{"casa": "contadoconliqui", "compra": 1190, "venta": 1210}]
        elif "data912.com/historical/bonds" in url:
            cuerpo = [{"date": f"2026-11-{(i % 28) + 1:02d}", "c": 65.0 + i * 0.1} for i in range(150)]
        elif "data912.com/live/ccl" in url:
            cuerpo = [{"ticker_ar": "GGAL", "CCL_mark": 1200.0}]
        elif "data912.com/live/" in url:
            cuerpo = [{"symbol": "AL30", "c": 75000.0, "v": 1000}]
        elif "bymadata.com.ar" in url:
            cuerpo = {"data": [{"symbol": "PESOS1D", "daysToMaturity": 1, "trade": 36.0}]}
        else:
            return httpx2.Response(404)

        etag = f'"{hash(url) & 0xFFFF}"'
        etags[url] = etag
        return httpx2.Response(200, headers={"ETag": etag}, json=cuerpo)

    eventos: list[dict[str, object]] = []
    cliente = ClienteHttp(repo=repo, transport=httpx2.MockTransport(handler), espera_base=0.0)
    try:
        ingesta.actualizar(
            repo,
            universo,
            bonos_datos,
            date(2026, 12, 8),
            log=lambda _m: None,
            cliente=cliente,
            avisar=lambda **kw: eventos.append(kw),
        )
        bytes_primera = cliente.bytes_descargados
        assert bytes_primera > 0
        assert date(2026, 12, 8) in repo.leer_feriados(2026)
        assert any(e.get("paso") == "descarga" and " de " in str(e.get("detalle", "")) for e in eventos)

        # Segunda descarga seguida: incremental + 304
        cliente.bytes_descargados = 0
        ingesta.actualizar(
            repo,
            universo,
            bonos_datos,
            date(2026, 12, 8),
            log=lambda _m: None,
            cliente=cliente,
        )
        bytes_segunda = cliente.bytes_descargados
        assert bytes_segunda <= bytes_primera * 0.10
        assert repo.salud_fuentes_reciente()
    finally:
        cliente.cerrar()
        repo.cerrar()
