import { describe, expect, it } from "vitest";

import caso1 from "./__vectores__/decision_plazo_caso1.json";
import {
  agregarPesosPorClase,
  CLASES_RIESGO,
  CLAVES_PLAZO,
  controlesDeRiesgo,
  entradaSinPlan,
  filasDesdePlan,
  impactoPorPropuesta,
  recalcular,
  type ContextoDecision,
  type EntradaDecision,
  type HorizontePlan,
  type PlanParaFilas,
  type ResultadoDecision,
} from "./index";

type Caso = (typeof caso1.casos)[keyof typeof caso1.casos];

const CLAVES: readonly HorizontePlan[] = ["largo", ...CLAVES_PLAZO];

function contexto(planes: unknown): ContextoDecision {
  return {
    huella: "h-g23",
    corrida_id: 1,
    fecha: "2026-12-18",
    perfil: caso1.perfil,
    tendencias: null,
    bonos_disponibles: caso1.bonos,
    letras_disponibles: caso1.letras,
    precios: caso1.precios,
    lotes: {},
    planes,
    comisiones: { catalogo: { mercado: {}, brokers: {} }, propias: [] },
    tenencias_valuadas: { items: [] },
  } as unknown as ContextoDecision;
}

function correr(
  ctx: ContextoDecision,
  clave: HorizontePlan,
  extra: Partial<EntradaDecision> = {},
): ResultadoDecision {
  return recalcular(ctx, {
    aporteArs: String(caso1.aporte),
    horizonte: clave,
    modo: "aislado",
    ajustes: [],
    broker: null,
    planBroker: "estandar",
    tenencias: [],
    ...extra,
  });
}

function pesoDe(r: ResultadoDecision, ticker: string): number {
  return r.filas.find((f) => f.ticker === ticker)?.peso ?? 0;
}

function distanciaL1(a: readonly number[], b: readonly number[]): number {
  return a.reduce((acc, x, i) => acc + Math.abs(x - (b[i] ?? 0)), 0);
}

const C1 = caso1.casos.caso1_cinco_claves;
const ctx1 = contexto(C1.planes);

describe("G23 caso 1: cinco claves distintas (tablas 1.3 y 1.5 del economista)", () => {
  it("el reparto por clase de Decidir hoy es el del plan de cada clave (I8, I13)", () => {
    for (const clave of CLAVES) {
      const r = correr(ctx1, clave);
      const esperado = C1.planes[clave].pesos_clase;
      for (const [k, exp] of esperado.entries()) {
        expect(
          Math.abs((r.pesosPorClase[k] ?? NaN) - exp),
          `${clave}.${CLASES_RIESGO[k]}`,
        ).toBeLessThanOrEqual(0.01);
      }
      // `largo` recorta la letra a 5 por el tope de deuda del Tesoro (comportamiento de siempre).
      if (clave !== "largo") {
        expect(r.recortesDetalle, `${clave}: nada se pierde en silencio`).toEqual([]);
        expect(r.infracciones, `${clave}: sin infracciones`).toEqual([]);
      }
    }
  });

  it("filasDesdePlan sin ajustes da las filas de la tabla 1.5 en las cuatro claves de plazo", () => {
    for (const clave of CLAVES_PLAZO) {
      const plan = C1.planes[clave] as unknown as PlanParaFilas;
      const res = filasDesdePlan(plan, caso1.perfil, []);
      const exp = C1.filas[clave as keyof typeof C1.filas];
      expect(res.filas.map((f) => f.ticker)).toEqual(exp.map((f) => f.ticker));
      for (const [j, e] of exp.entries()) {
        const a = res.filas[j];
        expect(a?.clase).toEqual(e.clase);
        expect(a?.motivo).toEqual(e.motivo);
        expect(Math.abs((a?.peso ?? NaN) - e.peso)).toBeLessThanOrEqual(1e-9);
        expect(Math.abs((a?.estrategico ?? NaN) - e.estrategico)).toBeLessThanOrEqual(1e-9);
      }
      const total = res.filas.reduce((acc, f) => acc + f.peso, 0);
      expect(Math.abs(total - 100)).toBeLessThanOrEqual(1e-9);
    }
  });

  it("tabla 1.5: pesos por instrumento de cada columna", () => {
    const pct: Record<HorizontePlan, Record<string, number>> = {
      largo: {
        SPY: 20,
        VEA: 15,
        QQQ: 10,
        XLE: 5,
        GLD: 5,
        XB01: 15,
        XB04: 15,
        LT07: 5,
        LIQUIDEZ: 10,
      },
      moderado_3: {
        SPY: 60 / 7,
        VEA: 45 / 7,
        QQQ: 5,
        GLD: 5,
        XB01: 5,
        XB02: 5,
        LT03: 20,
        LIQUIDEZ: 45,
      },
      moderado_6: {
        SPY: 100 / 7,
        VEA: 75 / 7,
        QQQ: 10,
        GLD: 5,
        XB01: 10,
        XB03: 10,
        LT06: 15,
        LIQUIDEZ: 25,
      },
      alto_3: {
        SPY: 80 / 7,
        VEA: 60 / 7,
        QQQ: 10,
        XLE: 5,
        GLD: 5,
        ACC_AR_1: 1.25,
        ACC_AR_2: 1.25,
        ACC_AR_3: 1.25,
        ACC_AR_4: 1.25,
        XB01: 5,
        XB02: 5,
        LT03: 15,
        LIQUIDEZ: 30,
      },
      alto_6: {
        SPY: 120 / 7,
        VEA: 90 / 7,
        QQQ: 15,
        XLE: 10,
        GLD: 5,
        IBIT: 5,
        ACC_AR_1: 2.5,
        ACC_AR_2: 2.5,
        ACC_AR_3: 2.5,
        ACC_AR_4: 2.5,
        XB01: 5,
        XB03: 5,
        LT06: 5,
        LIQUIDEZ: 10,
      },
    };
    for (const clave of CLAVES) {
      const r = correr(ctx1, clave);
      const exp = pct[clave];
      expect(r.filas.map((f) => f.ticker).sort(), clave).toEqual(Object.keys(exp).sort());
      for (const [t, p] of Object.entries(exp)) {
        expect(Math.abs(pesoDe(r, t) - p), `${clave}.${t}`).toBeLessThanOrEqual(1e-9);
      }
    }
  });

  it("trampa de la liquidez: moderado_3 deja 45 % líquido y la letra en 20 (no 50 y 15)", () => {
    const r = correr(ctx1, "moderado_3");
    expect(r.pesosPorClase[CLASES_RIESGO.indexOf("liquidez")]).toBe(45);
    expect(pesoDe(r, "LT03")).toBeCloseTo(20, 9);
  });

  it("alto_6 compra IBIT y las cuatro acciones argentinas; liquidez 10 y no 25", () => {
    const r = correr(ctx1, "alto_6");
    for (const t of ["IBIT", "ACC_AR_1", "ACC_AR_2", "ACC_AR_3", "ACC_AR_4"]) {
      expect(pesoDe(r, t), t).toBeGreaterThan(0);
    }
    expect(r.pesosPorClase[CLASES_RIESGO.indexOf("liquidez")]).toBe(10);
  });

  it("3 y 6 meses compran cosas distintas, y las cinco claves son distintas entre sí", () => {
    const res = Object.fromEntries(CLAVES.map((c) => [c, correr(ctx1, c)])) as Record<
      HorizontePlan,
      ResultadoDecision
    >;
    expect(
      distanciaL1(res.moderado_3.pesosPorClase, res.moderado_6.pesosPorClase),
    ).toBeGreaterThanOrEqual(10);
    expect(distanciaL1(res.alto_3.pesosPorClase, res.alto_6.pesosPorClase)).toBeGreaterThanOrEqual(
      10,
    );
    const lista = (r: ResultadoDecision) =>
      JSON.stringify(r.compras.compras.map((c) => [c.ticker, c.cantidad]));
    const listas = CLAVES.map((c) => lista(res[c]));
    expect(new Set(listas).size).toBe(5);
    // Bonos y letra del plazo, no los del perfil (O1).
    expect(res.moderado_3.filas.map((f) => f.ticker)).not.toContain("XB04");
    expect(res.moderado_3.filas.map((f) => f.ticker)).not.toContain("LT07");
    expect(res.moderado_6.filas.map((f) => f.ticker)).toContain("LT06");
  });

  it("cada clave usa la matriz de su plazo: moderado_3 espera 0,0057 y no 0,01535", () => {
    const m3 = correr(ctx1, "moderado_3");
    const m6 = correr(ctx1, "moderado_6");
    expect(m3.contraInflacion?.esperado).toBeCloseTo(0.0057, 9);
    expect(m6.contraInflacion?.esperado).toBeCloseTo(0.01535, 9);
  });

  it("métricas de la tabla 1.3 por clave (esperado, CVaR y probabilidad de perderle a la inflación)", () => {
    const tabla: [HorizontePlan, number, number][] = [
      ["largo", 0.0381, 0.2193],
      ["moderado_3", 0.0057, 0.0504],
      ["moderado_6", 0.01535, 0.1246],
      ["alto_3", 0.0069, 0.0957],
      ["alto_6", 0.0187, 0.25535],
    ];
    for (const [clave, esperado, cvar] of tabla) {
      const r = correr(ctx1, clave);
      expect(r.riesgo?.esperado, clave).toBeCloseTo(esperado, 9);
      expect(r.riesgo?.cvar, clave).toBeCloseTo(cvar, 9);
      expect(r.contraInflacion?.probPerder, clave).toBeCloseTo(0.2, 9);
    }
  });

  it("largo sigue la asignación estratégica (construirDetallado) y coincide con el paquete", () => {
    const r = correr(ctx1, "largo");
    expect(r.pesosPorClase).toEqual([35, 10, 5, 5, 0, 0, 30, 5, 0, 10]);
    expect(r.filas.map((f) => f.motivo)).toContain("Peso del perfil");
  });

  it("un ajuste de IA que sube renta variable pasa el CVaR aceptado y se marca (O6)", () => {
    const base = correr(ctx1, "moderado_3");
    expect(base.infracciones).toEqual([]);
    const con = correr(ctx1, "moderado_3", {
      ajustes: [{ objetivo: "energia", delta_pp: 5, motivo: "Prueba" }],
    });
    expect(pesoDe(con, "XLE")).toBeCloseTo(5, 9);
    const cvar = con.infracciones.find((i) => i.clave === "cvar");
    expect(cvar).toBeDefined();
    expect(cvar?.limite).toBeCloseTo(0.052, 9);
    expect(cvar?.valor).toBeGreaterThan(0.052);
    const imp = impactoPorPropuesta(ctx1, entradaBase("moderado_3"), {
      objetivo: "energia",
      delta_pp: 5,
    });
    expect(imp.infracciones.map((i) => i.clave)).toContain("cvar");
  });
});

function entradaBase(clave: HorizontePlan): EntradaDecision {
  return {
    aporteArs: String(caso1.aporte),
    horizonte: clave,
    modo: "aislado",
    ajustes: [],
    broker: null,
    planBroker: "estandar",
    tenencias: [],
  };
}

describe("G23 caso 2: el piso no se cumple (refugio) y sin caución", () => {
  const C2: Caso = caso1.casos.caso2_piso_sin_cumplir;
  const ctx2 = contexto(C2.planes);

  it("moderado_3 compra el refugio: letra 20 % y liquidez 80 %, sin renta variable", () => {
    const r = correr(ctx2, "moderado_3");
    expect(r.pesosPorClase).toEqual([0, 0, 0, 0, 0, 0, 0, 20, 0, 80]);
    expect(r.filas.map((f) => f.ticker)).toEqual(["LT03", "LIQUIDEZ"]);
    expect(r.riesgo?.esperado).toBeCloseTo(-0.0026, 9);
    expect(r.riesgo?.cvar).toBeCloseTo(0.0098, 9);
    expect(r.contraInflacion?.probPerder).toBeCloseTo(1, 9);
    // El refugio no tiene un tope contra el cual medir: no hay controles de riesgo.
    expect(r.infracciones).toEqual([]);
  });

  it("las claves que sí pasan el piso siguen comprando su plan", () => {
    const r = correr(ctx2, "moderado_6");
    expect(r.pesosPorClase[CLASES_RIESGO.indexOf("mercado_amplio")]).toBe(25);
  });

  it("I12: la IA no rescata renta variable en un refugio, pero sí puede mover la letra", () => {
    const r = correr(ctx2, "moderado_3", {
      ajustes: [
        { objetivo: "mercado_amplio", delta_pp: 5, motivo: "IA" },
        { objetivo: "LT03", delta_pp: -3, motivo: "IA" },
      ],
    });
    expect(r.recortesDetalle.map((d) => d.tipo)).toEqual(["plan_no_justificado"]);
    expect(r.recortesDetalle[0]?.objetivo).toBe("mercado_amplio");
    expect(r.recortesDetalle[0]?.aplicado_pp).toBe(0);
    expect(r.recortesDetalle[0]?.limite).toBeNull();
    expect(pesoDe(r, "SPY")).toBe(0);
    expect(pesoDe(r, "LT03")).toBeCloseTo(17, 9);
    expect(r.infracciones).toEqual([]);
  });

  it("2e: sin caución no se propone nada y no se inventa un reparto", () => {
    const ctx = contexto(caso1.casos.caso2e_sin_caucion.planes);
    for (const clave of CLAVES_PLAZO) {
      const r = correr(ctx, clave);
      expect(
        r.filas.map((f) => f.ticker),
        clave,
      ).toEqual(["LIQUIDEZ"]);
      expect(r.pesosPorClase[CLASES_RIESGO.indexOf("liquidez")]).toBe(100);
    }
  });

  it("2f: sin planes en el paquete no se cae a la asignación estratégica (falla H7)", () => {
    const ctx = contexto({});
    for (const clave of CLAVES_PLAZO) {
      const r = correr(ctx, clave);
      expect(
        r.filas.map((f) => f.ticker),
        clave,
      ).toEqual(["LIQUIDEZ"]);
      expect(r.riesgo).toBeNull();
    }
    expect(entradaSinPlan("alto_6").motivo).toContain("generalos desde Planes");
    // `largo` sí sigue su estrategia aunque no haya paquete.
    expect(correr(ctx, "largo").pesosPorClase).toEqual([35, 10, 5, 5, 0, 0, 30, 5, 0, 10]);
  });
});

describe("controlesDeRiesgo y límites propios del plazo", () => {
  it("el piso se compara con tolerancia de 1e-6 y solo en planes justificados de plazo", () => {
    const plan = { clave: "moderado_3", justificado: true, piso: 0.003, tope: 0.052 };
    expect(controlesDeRiesgo(plan, 0.003 - 5e-7, 0.01)).toEqual([]);
    const fuera = controlesDeRiesgo(plan, 0.002, 0.06);
    expect(fuera.map((i) => i.clave)).toEqual(["piso", "cvar"]);
    expect(controlesDeRiesgo({ ...plan, justificado: false }, 0.002, 0.06)).toEqual([]);
    expect(controlesDeRiesgo({ ...plan, clave: "largo" }, 0.002, 0.06)).toEqual([]);
    expect(controlesDeRiesgo({ ...plan, tope: null, piso: null }, -1, 9)).toEqual([]);
  });

  it("agregarPesosPorClase suma la liquidez en su clase", () => {
    const res = filasDesdePlan(entradaSinPlan("moderado_3"), { limites: caso1.perfil.limites }, []);
    expect(agregarPesosPorClase(res.filas)[9]).toBe(100);
  });
});
