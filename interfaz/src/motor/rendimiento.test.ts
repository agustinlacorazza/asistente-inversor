import { describe, expect, it } from "vitest";

import {
  impactoPorPropuesta,
  recalcular,
  type ContextoDecision,
  type EntradaDecision,
} from "./index";

function crearContextoSintetico(): ContextoDecision {
  const nEsc = 2000;
  const R: number[][] = new Array(nEsc);
  const p: number[] = new Array(nEsc);
  const nombres: string[] = new Array(nEsc);
  for (let i = 0; i < nEsc; i++) {
    R[i] = [
      ((i % 21) - 8) * 0.012,
      ((i % 19) - 7) * 0.015,
      ((i % 17) - 6) * 0.011,
      ((i % 13) - 5) * 0.006,
      0,
      0,
      ((i % 23) - 9) * 0.01,
      ((i % 11) - 3) * 0.004,
      0,
      0.002,
    ];
    p[i] = 1 / nEsc;
    nombres[i] = `Esc_${i}`;
  }

  const limitesPlan = {
    max_clase: {
      mercado_amplio: 40,
      tecnologia_ia: 20,
      energia: 20,
      refugio: 20,
      cripto: 0,
      acciones_ar: 0,
      bonos_usd: 40,
      pesos: 30,
      dolares: 100,
      liquidez: 100,
    },
    renta_variable: 60,
    argentina: 55,
    tesoro: 40,
    liquidez_minima: 5,
  };

  const esc = { R, p, nombres };
  return {
    huella: "bench-2000",
    corrida_id: 1,
    fecha: "2026-12-16",
    perfil: {
      asignacion: { bonos_usd: 30, pesos: 15 },
      vehiculos: {
        mercado_amplio: { SPY: 20, VEA: 15 },
        tecnologia_ia: { QQQ: 10 },
        energia: { XLE: 5 },
        refugio: { GLD: 5 },
      },
      limites: {
        max_deuda_tesoro_ar: 40,
        max_por_instrumento: 25,
        max_por_tema: 20,
        min_liquidez: 5,
        banda_clase_pp: 10,
        banda_instrumento_pp: 5,
        umbral_rebalanceo_pp: 5,
      },
      bonos: { cantidad: 2, duracion_maxima: 6, al_menos_uno_ley_ny: true },
      pesos: { dias_minimos: 20, dias_maximos: 200, volumen_minimo_ars: 1_000_000_000 },
    },
    tendencias: { SPY: true, VEA: true, QQQ: true, XLE: true, GLD: true },
    bonos_disponibles: [
      { ticker: "GD29", tir: 0.12, duracion: 1.5, ley: "ny", volumen: 5000, spread: 0.06 },
      { ticker: "AL30", tir: 0.15, duracion: 2.0, ley: "local", volumen: 4000, spread: 0.08 },
    ],
    letras_disponibles: [
      {
        ticker: "S30E7",
        tem: 0.028,
        dias: 60,
        volumen: 2_000_000_000,
        real: 0.005,
        vence: "2027-01-30",
      },
    ],
    precios: {
      SPY: "20340.00",
      VEA: "11420.00",
      QQQ: "55525.00",
      XLE: "50300.00",
      GLD: "11950.00",
      GD29: "876.00",
      AL30: "847.00",
      S30E7: "1420.00",
    },
    lotes: { SPY: 1, VEA: 1, QQQ: 1, XLE: 1, GLD: 1, GD29: 100, AL30: 100, S30E7: 100 },
    planes: {
      largo: {
        horizonte: "largo",
        tope: 0.08,
        robustez: 0.005,
        curvas: [],
        limites: limitesPlan,
        escenarios: esc,
      },
      moderado_3: {
        horizonte: "moderado_3",
        tope: 0.06,
        robustez: 0.005,
        curvas: [],
        limites: limitesPlan,
        escenarios: esc,
      },
      moderado_6: {
        horizonte: "moderado_6",
        tope: 0.06,
        robustez: 0.005,
        curvas: [],
        limites: limitesPlan,
        escenarios: esc,
      },
      alto_3: {
        horizonte: "alto_3",
        tope: 0.11,
        robustez: 0.005,
        curvas: [],
        limites: limitesPlan,
        escenarios: esc,
      },
      alto_6: {
        horizonte: "alto_6",
        tope: 0.11,
        robustez: 0.005,
        curvas: [],
        limites: limitesPlan,
        escenarios: esc,
      },
    },
    comisiones: {
      catalogo: {
        mercado: {
          derechos: {
            acciones_ar: { pct: "0.08" },
            cedear: { pct: "0.08" },
            bonos: { pct: "0.01" },
            letras: { pct: "0.001" },
          },
          iva_pct: { valor: "21" },
          iva_sobre_derechos: { valor: true },
        },
        brokers: {
          balanz: {
            nombre: "Balanz",
            planes: {
              estandar: {
                cedear: {
                  comision_pct: "0.60",
                  minimo_ars: "250.00",
                  incluye_derechos: false,
                  incluye_iva: false,
                },
                bonos: {
                  comision_pct: "0.50",
                  minimo_ars: "150.00",
                  incluye_derechos: true,
                  incluye_iva: false,
                },
                letras: {
                  comision_pct: "0.25",
                  minimo_ars: "100.00",
                  incluye_derechos: true,
                  incluye_iva: true,
                },
              },
            },
          },
        },
      },
      propias: [],
    },
    tenencias_valuadas: {
      items: [{ ticker: "SPY", cantidad: 10, valor_ars: "203400.00" }],
    },
  };
}

describe("Rendimiento del recálculo completo en el navegador", () => {
  it("recalcula 8 propuestas × 2000 escenarios × 5 horizontes en p95 < 50 ms", () => {
    const ctx = crearContextoSintetico();
    const horizontes = ["largo", "moderado_3", "moderado_6", "alto_3", "alto_6"] as const;
    const propuestas = [
      { objetivo: "SPY", delta_pp: 2, motivo: "P1" },
      { objetivo: "QQQ", delta_pp: -2, motivo: "P2" },
      { objetivo: "bonos_usd", delta_pp: 3, motivo: "P3" },
      { objetivo: "GLD", delta_pp: 1.5, motivo: "P4" },
      { objetivo: "VEA", delta_pp: -1.5, motivo: "P5" },
      { objetivo: "XLE", delta_pp: 2, motivo: "P6" },
      { objetivo: "pesos", delta_pp: -2, motivo: "P7" },
      { objetivo: "SPY", delta_pp: -1, motivo: "P8" },
    ];

    const tiempos: number[] = [];
    // Warm-up
    const entWarm: EntradaDecision = {
      aporteArs: "2500000.00",
      horizonte: "largo",
      modo: "rebalanceo_compra_venta",
      ajustes: [],
      brokers: ["balanz"],
      planBroker: "estandar",
      tenencias: ctx.tenencias_valuadas.items,
    };
    recalcular(ctx, entWarm);

    for (let rep = 0; rep < 5; rep++) {
      const t0 = performance.now();
      for (const h of horizontes) {
        const entrada: EntradaDecision = { ...entWarm, horizonte: h };
        recalcular(ctx, entrada);
        for (const p of propuestas) {
          impactoPorPropuesta(ctx, entrada, p);
        }
      }
      tiempos.push(performance.now() - t0);
    }

    tiempos.sort((a, b) => a - b);
    const p95 = tiempos[Math.floor(tiempos.length * 0.95)];
    expect(p95).toBeLessThan(50);
  });
});
