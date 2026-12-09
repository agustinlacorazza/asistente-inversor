"""Pruebas de presupuestos de rendimiento (`05` §7.2 y §8)."""

from __future__ import annotations

import time
from datetime import date

import pytest
from inversor.adaptadores.base.adaptador import RepositorioSQLite
from inversor.config.carga import config
from inversor.dominio.planes.armado import generar
from inversor.dominio.planes.calculo import calcular
from inversor.dominio.planes.mercado import Dia
from inversor.dominio.proyecciones.simulacion import retornos_mensuales_desde_series, simular


@pytest.mark.lento
def test_presupuesto_simulacion_vectorizada_3000_por_120(copia_base_sintetica):
    repo = RepositorioSQLite.abrir(copia_base_sintetica)
    try:
        perfil = config("perfil")
        tickers = {t for vehiculos in perfil["vehiculos"].values() for t in vehiculos}
        series_px = {t: repo.leer_serie(f"px:{t}") for t in tickers}
        historia = retornos_mensuales_desde_series(series_px, perfil)
        supuestos = {
            "tir_bonos": 0.11,
            "prob_default": 0.03,
            "recupero": 0.40,
            "tem": 0.025,
            "tem_real": 0.005,
            "deval_techo": 0.015,
            "salto": 0.30,
            "escenarios_pesos": perfil["proyecciones"]["escenarios_pesos"],
        }
        # Calentamiento
        _ = simular(historia, supuestos, perfil["asignacion"], 500.0, anios=10, caminos=3000, semilla=7)

        t0 = time.perf_counter()
        res = simular(historia, supuestos, perfil["asignacion"], 500.0, anios=10, caminos=3000, semilla=7)
        duracion_ms = (time.perf_counter() - t0) * 1000.0
        assert len(res["p50"]) == 121
        assert duracion_ms <= 300.0, f"Simulación tardó {duracion_ms:.1f} ms (> 300 ms)"
    finally:
        repo.cerrar()


@pytest.mark.lento
def test_presupuesto_calcular_plan_menor_a_50_ms_p95(copia_base_sintetica):
    repo = RepositorioSQLite.abrir(copia_base_sintetica)
    try:
        from inversor.aplicacion import mercado

        perfil = config("perfil")
        cfg = config("planes")
        universo = config("universo")
        bonos_datos = config("bonos")
        hoy = date(2026, 12, 8)
        bonos_a = mercado.bonos(repo, hoy=hoy)[0]
        pesos_d = mercado.pesos(repo, hoy=hoy)
        paneles = {n: repo.leer_foto(n)[0] or {} for n in ("arg_cedears", "arg_stocks", "arg_bonds", "arg_notes")}
        dia = Dia(
            perfil=perfil,
            cfg=cfg,
            hoy=hoy,
            universo=universo,
            datos_bonos=bonos_datos,
            bonos=bonos_a,
            pesos=pesos_d,
            paneles=paneles,
            leer_serie=lambda nombre: repo.leer_serie(nombre, hasta=hoy),
            ultimas_fotos=repo.ultimas_fotos,
            banda_serie=repo.leer_serie("bcra:banda_superior"),
        )
        paquete = generar(dia, perfil, cfg)["paquete"]
        tiempos = []
        for _ in range(30):
            t0 = time.perf_counter()
            calcular(paquete, "moderado", 6, 1_000_000)
            tiempos.append((time.perf_counter() - t0) * 1000.0)
        tiempos.sort()
        p95 = tiempos[int(0.95 * (len(tiempos) - 1))]
        assert p95 <= 50.0, f"calcular() p95 tardó {p95:.2f} ms (> 50 ms)"
    finally:
        repo.cerrar()
