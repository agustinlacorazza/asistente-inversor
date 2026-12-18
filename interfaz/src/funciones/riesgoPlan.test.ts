import { describe, expect, it } from "vitest";
import { textoRiesgoPlan, type RealPlan } from "./riesgoPlan";

const REAL: RealPlan = {
  esperado: 0.0055,
  prob_perder: 0.49,
  inflacion: 0.0542,
  p10: -0.06,
  p90: 0.07,
  cvar: 0.12,
};
const DOLARES = { esperado: 0.0004, p10: -0.05, p90: 0.05, cvar: 0.1 };

describe("textoRiesgoPlan", () => {
  it("con pesos reales usa el rango y la pérdida en pesos reales, no los de dólares", () => {
    const t = textoRiesgoPlan(REAL, DOLARES, 1_000_000);
    expect(t).toContain("sobre la inflación");
    expect(t).toContain("6,0%");
    expect(t).toContain("7,0%");
    expect(t).toContain("120.000");
    expect(t).not.toContain("En dólares");
    expect(t).not.toContain("100.000");
  });

  it("sin pesos reales cae a dólares y lo dice", () => {
    const t = textoRiesgoPlan(null, DOLARES, 1_000_000);
    expect(t).toContain("En dólares");
    expect(t).toContain("100.000");
  });

  it("si lo real no trae rango (estimación sin escenarios) cae a dólares y lo dice", () => {
    const t = textoRiesgoPlan(
      { esperado: 0.01, prob_perder: 0.4, inflacion: 0.05 },
      DOLARES,
      1_000_000,
    );
    expect(t).toContain("En dólares");
  });

  it("sin nada no hay texto", () => {
    expect(textoRiesgoPlan(null, null, 1_000_000)).toBeNull();
  });
});
