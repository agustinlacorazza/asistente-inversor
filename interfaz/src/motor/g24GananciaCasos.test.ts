import { describe, expect, it } from "vitest";

import gananciaVecs from "./__vectores__/ganancia.json";
import {
  evaluarContraInflacion,
  gananciaEsperada,
  pesosDeCompra,
  type EscenariosMatriz,
  type FilaAsignacion,
  type GananciaOk,
  type RealPlan,
  type ResultadoReal,
} from "./index";
import { fraccionACadena8 } from "./redondeo";

/** Casos del Economista (`g24_casos_economista.md` §1). Todos los datos son EJEMPLOS INVENTADOS. */

function contra(parcial: Partial<ResultadoReal>): ResultadoReal {
  return {
    esperado: 0,
    probPerder: 0,
    inflacion: 0.061208,
    supuesto: "ejemplo inventado",
    enPesosReales: true,
    p10: 0,
    p90: 0,
    rangoEstimado: false,
    fuente: "REM del BCRA (ejemplo inventado)",
    liquidez: 0.003,
    ...parcial,
  };
}

function ok(aporte: string, c: ResultadoReal, extra: { justificado?: boolean } = {}): GananciaOk {
  const g = gananciaEsperada(aporte, c, { plazoMeses: 3, ...extra });
  if (g.estado !== "ok") throw new Error(`se esperaba ok y vino ${g.motivo}`);
  return g;
}

describe("G1-a a G1-d: la ganancia es real, sobre el aporte, en pesos enteros", () => {
  it("G1-a: moderado_3, esperado positivo (aporte 1.000.000)", () => {
    const g = ok("1000000", contra({ esperado: 0.0057, p10: -0.013, p90: 0.01505 }));
    expect(g.gananciaArs).toBe(5700);
    expect(g.titulo).toBe("ganancia");
    expect(g.comparacion).toBe("por_encima");
    expect(g.tono).toBe("neutral");
    expect(g.rango).toEqual({ p10Ars: -13000, p90Ars: 15050, estimado: false });
    expect(g.nominal).toEqual({ gananciaArs: 67257, p10Ars: 47412, p90Ars: 77179 });
    expect(g.soloInflacionArs).toBe(61208);
    expect(g.liquidez).toEqual({ solaArs: 3000, repartoSumaArs: 2700 });
    expect(g.aporteArs).toBe("1000000.00");
    expect(g.plazoMeses).toBe(3);
    expect(g.baseDePesos).toBe("compra");
    // Prueba que tiene que fallar: nominal por real, o restar la liquidez del titular.
    expect(g.gananciaArs).not.toBe(67257);
    expect(g.gananciaArs).not.toBe(2700);
    // Identidad: nominal = aporte × inflación + ganancia × (1 + inflación).
    expect(Math.abs(61208 + 5700 * 1.061208 - 67257)).toBeLessThanOrEqual(1);
  });

  it("G1-b: largo, aporte distinto (500.000)", () => {
    const g = ok(
      "500000",
      contra({ esperado: 0.0381, p10: -0.0477, p90: 0.081, inflacion: 0.268242, liquidez: 0.012 }),
    );
    expect(g.gananciaArs).toBe(19050);
    expect(g.rango).toMatchObject({ p10Ars: -23850, p90Ars: 40500 });
    expect(g.nominal).toEqual({ gananciaArs: 158281, p10Ars: 103873, p90Ars: 185485 });
    expect(g.soloInflacionArs).toBe(134121);
    expect(g.liquidez).toEqual({ solaArs: 6000, repartoSumaArs: 13050 });
  });

  it("G1-c: esperado negativo (refugio): resultado, signo menos y tono neutro", () => {
    const g = ok(
      "1000000",
      contra({ esperado: -0.0026, p10: -0.005, p90: -0.0014, liquidez: -0.003 }),
      { justificado: false },
    );
    expect(g.gananciaArs).toBe(-2600);
    expect(g.titulo).toBe("resultado");
    expect(g.comparacion).toBe("por_debajo");
    expect(g.tono).toBe("neutral");
    expect(g.rango).toMatchObject({ p10Ars: -5000, p90Ars: -1400 });
    expect(g.nominal).toEqual({ gananciaArs: 58449, p10Ars: 55902, p90Ars: 59722 });
    expect(g.liquidez).toEqual({ solaArs: -3000, repartoSumaArs: 400 });
  });

  it("G1-c2: esperado 0 da `igual`, cero sin signo y título «resultado»", () => {
    const g = ok("1000000", contra({ esperado: 0, p10: 0, p90: 0, liquidez: 0 }));
    expect(g.gananciaArs).toBe(0);
    expect(Object.is(g.gananciaArs, 0)).toBe(true);
    expect(g.comparacion).toBe("igual");
    expect(g.titulo).toBe("resultado");
  });

  it("I-G7: con `justificado = false` el título nunca dice «ganancia»", () => {
    const g = ok("1000000", contra({ esperado: 0.0057, p10: -0.013, p90: 0.01505 }), {
      justificado: false,
    });
    expect(g.gananciaArs).toBe(5700);
    expect(g.titulo).toBe("resultado");
  });

  it("G1-d: mundo en dólares: rango desplazado y rotulado «estimado» (aporte 800.000, 6 meses)", () => {
    const escenarios: EscenariosMatriz = {
      R: [[-0.04], [0.03], [0.08]].map((f) => [...f, 0, 0, 0, 0, 0, 0, 0, 0, 0]),
      p: [0.1, 0.75, 0.15],
      nombres: ["a", "b", "c"],
    };
    const real: RealPlan = {
      por_clase: [0.01, 0, 0, 0, 0, 0, 0, 0, 0, 0.003],
      inflacion: 0.126162,
      dolar: 0.1,
      supuesto: "x",
      en_pesos_reales: false,
    };
    const c = evaluarContraInflacion(
      escenarios,
      [100, 0, 0, 0, 0, 0, 0, 0, 0, 0],
      real,
      0.03,
      "REM",
    );
    expect(c.esperado).toBeCloseTo(0.01, 12);
    expect(c.p10).toBeCloseTo(-0.06, 12);
    expect(c.p90).toBeCloseTo(0.06, 12);
    expect(c.rangoEstimado).toBe(true);
    expect(c.fuente).toBe("REM");
    expect(c.liquidez).toBe(0.003);
    const g = gananciaEsperada("800000", c, { plazoMeses: 6 });
    if (g.estado !== "ok") throw new Error("ok");
    expect(g.gananciaArs).toBe(8000);
    expect(g.rango).toEqual({ p10Ars: -48000, p90Ars: 48000, estimado: true });
    expect(g.nominal).toEqual({ gananciaArs: 109939, p10Ars: 46874, p90Ars: 154985 });
    expect(g.rango?.p10Ars).not.toBe(-32000); // los percentiles en dólares sin desplazar
  });
});

describe("G1-e: casos «s/d» (nunca un cero inventado)", () => {
  const buena = contra({ esperado: 0.0057, p10: -0.013, p90: 0.01505 });

  it("e1/e4: sin cálculo (no hay escenarios o no hay plan)", () => {
    const sinEsc = gananciaEsperada("1000000", null, { plazoMeses: 3 });
    expect(sinEsc).toMatchObject({
      estado: "sd",
      motivo: "sin_escenarios",
      aporteArs: "1000000.00",
    });
    const sinPlan = gananciaEsperada("1000000", null, { plazoMeses: null });
    expect(sinPlan).toMatchObject({ estado: "sd", motivo: "sin_plan" });
    const ventas = gananciaEsperada("1000000", null, {
      plazoMeses: 3,
      motivoSd: "rebalanceo_con_ventas",
    });
    expect(ventas).toMatchObject({ estado: "sd", motivo: "rebalanceo_con_ventas" });
  });

  it("e2: sin inflación esperada: en dólares es s/d; en pesos reales sigue, sin nominal", () => {
    const dolares = gananciaEsperada(
      "1000000",
      contra({ ...buena, inflacion: null, enPesosReales: false }),
      {
        plazoMeses: 3,
      },
    );
    expect(dolares).toMatchObject({ estado: "sd", motivo: "sin_inflacion_esperada" });
    const reales = ok("1000000", contra({ ...buena, inflacion: null }));
    expect(reales.gananciaArs).toBe(5700);
    expect(reales.nominal).toBeNull();
    expect(reales.soloInflacionArs).toBeNull();
    expect(reales.inflacion).toBeNull();
  });

  it("e3: aporte vacío, cero, negativo o ilegible es s/d y nunca `$ 0`", () => {
    for (const aporte of ["", "0", "-5", "abc", null, undefined, 0]) {
      const g = gananciaEsperada(aporte, buena, { plazoMeses: 3 });
      expect(g, String(aporte)).toMatchObject({
        estado: "sd",
        motivo: "sin_aporte",
        aporteArs: null,
      });
    }
  });

  it("e5: NaN o infinito en esperado, p10, p90, inflación o liquidez es s/d y no se rompe", () => {
    for (const mala of [
      { esperado: Number.NaN },
      { p10: Number.NaN },
      { p90: Number.POSITIVE_INFINITY },
      { inflacion: Number.NaN },
      { liquidez: Number.NEGATIVE_INFINITY },
    ]) {
      const g = gananciaEsperada("1000000", contra({ ...buena, ...mala }), { plazoMeses: 3 });
      expect(g, JSON.stringify(mala)).toMatchObject({ estado: "sd", motivo: "dato_no_finito" });
    }
  });

  it("e6: p10 y p90 ausentes: titular válido y rango s/d", () => {
    const g = ok(
      "1000000",
      contra({ esperado: 0.0057, p10: null as unknown as number, p90: null as unknown as number }),
    );
    expect(g.gananciaArs).toBe(5700);
    expect(g.rango).toBeNull();
    expect(g.promedioFueraDeRango).toBe(false);
    expect(g.nominal).toEqual({ gananciaArs: 67257, p10Ars: null, p90Ars: null });
  });

  it("sin liquidez en el plan no hay comparación con la liquidez", () => {
    const g = ok("1000000", contra({ ...buena, liquidez: null }));
    expect(g.liquidez).toBeNull();
  });
});

describe("1.7 redondeo: mitad al par y cero sin signo", () => {
  const casos: [string, number, number][] = [
    ["1000", 0.0057, 6],
    ["500", 0.005, 2],
    ["700", 0.005, 4],
    ["500", -0.005, -2],
    ["1000", 0.0004, 0],
    ["1000", -0.0004, 0],
    ["25000000", 0.0057, 142500],
    ["1000000000", 0.0381, 38100000],
  ];
  it.each(casos)("aporte %s × %s = %s", (aporte, esperado, exp) => {
    const g = ok(aporte, contra({ esperado, p10: esperado, p90: esperado }));
    expect(g.gananciaArs).toBe(exp);
    expect(Object.is(g.gananciaArs, -0)).toBe(false);
    expect(Object.is(g.rango?.p10Ars, -0)).toBe(false);
  });

  it("la fracción entra con 8 decimales y los empates exactos van al par (1/512)", () => {
    expect(fraccionACadena8(0.0057)).toBe("0.00570000");
    expect(fraccionACadena8(1 / 512)).toBe("0.00195312"); // 2 es par
    expect(fraccionACadena8(3 / 512)).toBe("0.00585938"); // 7 es impar: sube
    expect(fraccionACadena8(-1 / 512)).toBe("-0.00195312");
    expect(fraccionACadena8(-1e-12)).toBe("0.00000000");
  });
});

describe("G1-f: el promedio fuera del rango no rompe la tarjeta", () => {
  it("p = [0,92; 0,08], R = [−0,01; +0,15]", () => {
    const escenarios: EscenariosMatriz = {
      R: [[-0.01], [0.15]].map((f) => [...f, 0, 0, 0, 0, 0, 0, 0, 0, 0]),
      p: [0.92, 0.08],
      nombres: ["a", "b"],
    };
    const real: RealPlan = {
      por_clase: new Array<number>(10).fill(0),
      inflacion: 0.061208,
      dolar: 0,
      supuesto: null,
      en_pesos_reales: true,
    };
    const c = evaluarContraInflacion(
      escenarios,
      [100, 0, 0, 0, 0, 0, 0, 0, 0, 0],
      real,
      null,
      "REM",
    );
    const g = ok("1000000", c);
    expect(g.gananciaArs).toBe(2800);
    expect(g.rango).toEqual({ p10Ars: -10000, p90Ars: -10000, estimado: false });
    expect(g.promedioFueraDeRango).toBe(true);
  });
});

describe("OG-1 / G1-g: la ganancia usa los pesos de lo que se compra", () => {
  const filas = [
    { ticker: "SPY", clase: "mercado_amplio" },
    { ticker: "LIQUIDEZ", clase: "liquidez" },
  ] as unknown as FilaAsignacion[];

  it("con el aporte entero a liquidez la clase de renta variable pesa 0 y la liquidez 100", () => {
    const r = pesosDeCompra(
      [{ ticker: "LIQUIDEZ", monto: "1000000.00", lado: "compra" }],
      filas,
      "1000000",
    );
    expect(r.pesos).toEqual([0, 0, 0, 0, 0, 0, 0, 0, 0, 100]);
    expect(r.motivo).toBeNull();
  });

  it("el sobrante por unidades queda en liquidez y los pesos suman 100", () => {
    const r = pesosDeCompra(
      [
        { ticker: "SPY", monto: "333333.33", lado: "compra" },
        { ticker: "LIQUIDEZ", monto: "666666.67", lado: "compra" },
      ],
      filas,
      "1000000",
    );
    expect(r.pesos?.[0]).toBe(33.333333);
    expect(r.pesos?.[9]).toBe(66.666667);
    expect((r.pesos ?? []).reduce((a, b) => a + b, 0)).toBeCloseTo(100, 9);
  });

  it("con ventas, sin aporte o con un ticker desconocido no hay pesos y viene el motivo", () => {
    expect(
      pesosDeCompra([{ ticker: "SPY", monto: "5.00", lado: "venta" }], filas, "100").motivo,
    ).toBe("rebalanceo_con_ventas");
    expect(pesosDeCompra([], filas, "0").motivo).toBe("sin_aporte");
    expect(pesosDeCompra([{ ticker: "ZZZ", monto: "5.00" }], filas, "100").motivo).toBe(
      "sin_pesos_de_compra",
    );
  });
});

describe("invariantes I-G1 a I-G4 sobre los 500 vectores de ganancia", () => {
  const oks = gananciaVecs.filter((v) => v.salida.ganancia.estado === "ok");
  const contraDe = (v: (typeof gananciaVecs)[number]): ResultadoReal =>
    evaluarContraInflacion(
      v.entrada.escenarios as unknown as EscenariosMatriz,
      v.entrada.w,
      v.entrada.real as unknown as RealPlan,
      null,
      v.entrada.fuente,
    );

  it("I-G1: el nominal es aporte × inflación + ganancia × (1 + inflación) con a lo sumo 2 pesos de redondeo", () => {
    for (const v of oks) {
      const g = gananciaEsperada(v.entrada.aporte, contraDe(v), { plazoMeses: 3 });
      if (
        g.estado !== "ok" ||
        g.nominal === null ||
        g.soloInflacionArs === null ||
        g.inflacion === null
      )
        continue;
      const exacto = g.soloInflacionArs + g.gananciaArs * (1 + g.inflacion);
      expect(Math.abs(g.nominal.gananciaArs - exacto)).toBeLessThanOrEqual(2);
    }
  });

  it("I-G2: p10 ≤ p90 siempre", () => {
    for (const v of oks) {
      const g = gananciaEsperada(v.entrada.aporte, contraDe(v), { plazoMeses: 3 });
      if (g.estado === "ok" && g.rango) expect(g.rango.p10Ars).toBeLessThanOrEqual(g.rango.p90Ars);
    }
  });

  it("I-G3: duplicar el aporte duplica la ganancia con 1 peso de tolerancia", () => {
    for (const v of oks) {
      const a = gananciaEsperada(v.entrada.aporte, contraDe(v), { plazoMeses: 3 });
      const dobleAporte = (Number(v.entrada.aporte) * 2).toFixed(2);
      const b = gananciaEsperada(dobleAporte, contraDe(v), { plazoMeses: 3 });
      if (a.estado === "ok" && b.estado === "ok") {
        expect(Math.abs(b.gananciaArs - 2 * a.gananciaArs)).toBeLessThanOrEqual(1);
      }
    }
  });

  it("I-G4: el tono es neutro y el signo es coherente con el valor redondeado", () => {
    for (const v of oks) {
      const g = gananciaEsperada(v.entrada.aporte, contraDe(v), { plazoMeses: 3 });
      if (g.estado !== "ok") continue;
      expect(g.tono).toBe("neutral");
      expect(Object.is(g.gananciaArs, -0)).toBe(false);
      expect(g.comparacion).toBe(
        g.gananciaArs > 0 ? "por_encima" : g.gananciaArs < 0 ? "por_debajo" : "igual",
      );
    }
  });
});
