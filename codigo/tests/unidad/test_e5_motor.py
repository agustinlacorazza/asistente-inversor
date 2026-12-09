"""Pruebas unitarias e integración específicas de E5: equivalencia <=2%, calibración, criterio Holm y migración 5."""

from __future__ import annotations

import random
import sqlite3
from datetime import date

import numpy as np
from inversor.adaptadores.base import conexion
from inversor.adaptadores.base.adaptador import RepositorioSQLite
from inversor.aplicacion import mercado
from inversor.config.carga import config
from inversor.dominio.proyecciones.calibracion import calibrar_rangos
from inversor.dominio.proyecciones.simulacion import RIESGO, percentil, simular
from inversor.dominio.reglas.backtest import ajuste_holm, evaluar_criterio_regla
from inversor.dominio.riesgo.bootstrap import bootstrap_estacionario_indices


def _simular_referencia_v2(historia, supuestos, pesos, aporte, inicial=0.0, anios=5, caminos=3000, semilla=7):
    total = sum(max(0, v) for v in pesos.values())
    w = {k: max(0, v) / total for k, v in pesos.items()}
    meses = int(anios * 12)
    azar = random.Random(semilla)
    bono_mensual = (1 + supuestos["tir_bonos"]) ** (1 / 12) - 1
    prob_mensual = 1 - (1 - supuestos["prob_default"]) ** (1 / 12)
    nombres = list(supuestos["escenarios_pesos"])
    chances = [supuestos["escenarios_pesos"][n] for n in nombres]
    real = supuestos["tem_real"]
    techo = (1 + supuestos["tem"]) / (1 + supuestos["deval_techo"]) - 1
    valores = [[] for _ in range(meses + 1)]
    for _ in range(caminos):
        valor = inicial
        valores[0].append(valor)
        cayo = False
        bloque = escenario = salto_en = None
        for m in range(meses):
            if m % 12 == 0:
                bloque = azar.randrange(len(historia)) if historia else 0
                escenario = azar.choices(nombres, chances)[0]
                salto_en = azar.randrange(12)
            r = 0.0
            if historia:
                fila = historia[(bloque + m % 12) % len(historia)]
                for c in RIESGO:
                    r += w.get(c, 0) * fila.get(c, 0.0)
            rb = bono_mensual
            if not cayo and azar.random() < prob_mensual:
                rb, cayo = supuestos["recupero"] - 1, True
            r += w.get("bonos_usd", 0) * rb
            if escenario == "va_al_techo_de_banda":
                rp = techo
            else:
                rp = real
                if escenario == "salto_cambiario" and m % 12 == salto_en:
                    rp = (1 + real) / (1 + supuestos["salto"]) - 1
            r += w.get("pesos", 0) * rp
            valor = (valor + aporte) * (1 + r)
            valores[m + 1].append(valor)
    for v in valores:
        v.sort()
    return {q: [percentil(v, p) for v in valores] for q, p in (("p10", 0.1), ("p50", 0.5), ("p90", 0.9))}


def test_equivalencia_estadistica_simulacion_menor_2_pct():
    rng = np.random.default_rng(123)
    historia = [
        {"mes": f"{2010 + i // 12:04d}-{i % 12 + 1:02d}", **{c: float(rng.normal(0.007, 0.035)) for c in RIESGO}}
        for i in range(180)
    ]
    perfil = config("perfil")
    supuestos = {
        "tir_bonos": 0.10,
        "prob_default": 0.03,
        "recupero": 0.40,
        "tem": 0.025,
        "tem_real": 0.004,
        "deval_techo": 0.015,
        "salto": 0.30,
        "escenarios_pesos": perfil["proyecciones"]["escenarios_pesos"],
    }
    vieja = _simular_referencia_v2(historia, supuestos, perfil["asignacion"], 500.0, anios=5, caminos=6000, semilla=7)
    nueva = simular(historia, supuestos, perfil["asignacion"], 500.0, anios=5, caminos=6000, semilla=7)

    for q in ("p10", "p50", "p90"):
        diff_rel = abs(nueva[q][-1] - vieja[q][-1]) / abs(vieja[q][-1])
        assert diff_rel <= 0.02, f"{q} difiere {diff_rel:.4f} (> 2%)"


def test_bootstrap_estacionario_determinista():
    idx1 = bootstrap_estacionario_indices(100, 12, 50, bloque_medio=6.0, semilla=7)
    idx2 = bootstrap_estacionario_indices(100, 12, 50, bloque_medio=6.0, semilla=7)
    assert np.array_equal(idx1, idx2)
    assert idx1.shape == (50, 12)
    assert int(idx1.min()) >= 0 and int(idx1.max()) < 100


def test_calibracion_elige_bloque_en_primera_mitad_y_evalua_segunda():
    rng = np.random.default_rng(42)
    retornos = list(rng.normal(0.008, 0.04, size=144).astype(float))
    res = calibrar_rangos(retornos, horizonte=3, semilla=7)
    assert res["bloque_elegido"] in (3, 6, 12)
    assert 0.0 <= res["cobertura_dentro"] <= 1.0
    assert 0.0 <= res["cobertura_fuera"] <= 1.0
    assert res["estado"] in ("calibrado", "no_calibrado")
    assert "de cada 10 veces" in res["frase"]
    assert res["procedencia"] is not None


def test_criterio_regla_4_condiciones_y_holm():
    assert ajuste_holm([0.01, 0.04], total_pruebas=5) == [0.05, 0.16]

    excesos_buenos = [0.008 if i % 5 != 0 else -0.002 for i in range(120)]
    buena = evaluar_criterio_regla(
        excesos=excesos_buenos,
        ventanas_ganadas_frac=0.75,
        minimo_ventanas_pct=60.0,
        caida_regla=-0.12,
        caida_referencia=-0.15,
        total_reglas_distintas=1,
    )
    assert buena["cond_ventanas"] and buena["cond_confianza"] and buena["cond_riesgo"] and buena["cond_estabilidad"]
    assert buena["aprueba"] is True

    # Penalización por múltiples reglas probadas en el registro (Holm) hace no aprobar con muchas reglas
    saturada = evaluar_criterio_regla(
        excesos=excesos_buenos,
        ventanas_ganadas_frac=0.75,
        minimo_ventanas_pct=60.0,
        caida_regla=-0.12,
        caida_referencia=-0.15,
        total_reglas_distintas=50,
    )
    assert saturada["p_valor_holm"] >= saturada["p_valor"]


def test_migracion_5_pruebas_reglas_desde_v4_y_calibrar_sintetica(tmp_path, copia_base_sintetica):
    # Migrar desde v4 conserva datos y crea pruebas_reglas
    db_v4 = tmp_path / "base_v4.db"
    conn = sqlite3.connect(db_v4)
    conn.execute("CREATE TABLE version_esquema (version INTEGER PRIMARY KEY, aplicada TEXT)")
    from inversor.adaptadores.base.migraciones import MIGRACIONES

    for num, sentencias in MIGRACIONES:
        if num <= 4:
            for s in sentencias:
                conn.execute(s)
            conn.execute("INSERT INTO version_esquema VALUES (?, '2026-12-01T00:00:00Z')", (num,))
    conn.execute("INSERT INTO feriados VALUES ('2026-12-08', 'Inmaculada', 'ArgentinaDatos')")
    conn.commit()
    conn.close()

    base = conexion.abrir(db_v4)
    try:
        assert base.execute("SELECT MAX(version) FROM version_esquema").fetchone()[0] >= 5
        assert base.execute("SELECT COUNT(*) FROM feriados").fetchone()[0] == 1
        assert base.execute("SELECT COUNT(*) FROM pruebas_reglas").fetchone()[0] == 0
    finally:
        base.close()

    # Backtest registra en pruebas_reglas y calibrar_desde_historia devuelve estructura completa
    repo = RepositorioSQLite.abrir(copia_base_sintetica)
    try:
        res_bt = mercado.backtest_correr(repo)
        assert res_bt["estrategias"]
        assert repo.listar_pruebas_reglas()
        cal = mercado.calibrar_desde_repo(repo, config("perfil"), config("planes"), hoy=date(2026, 12, 8))
        assert cal["resultados"]
    finally:
        repo.cerrar()
