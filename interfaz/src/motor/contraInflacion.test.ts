import { describe, expect, it } from "vitest";
import { evaluarContraInflacion } from "./contraInflacion";

const escenarios = {
  R: [
    [0.1, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    [-0.1, 0, 0, 0, 0, 0, 0, 0, 0, 0],
  ],
  p: [0.5, 0.5],
  nombres: ["sube", "baja"],
};
const real = {
  por_clase: [0.02, 0, 0, 0, 0, 0, 0, 0, 0, -0.01],
  inflacion: 0.05,
  dolar: 0.05,
  supuesto: "x",
};

describe("evaluarContraInflacion", () => {
  it("pondera el rendimiento real de cada clase por su peso", () => {
    const w = [60, 0, 0, 0, 0, 0, 0, 0, 0, 40];
    const r = evaluarContraInflacion(escenarios, w, real, 0);
    expect(r.esperado).toBeCloseTo(0.6 * 0.02 + 0.4 * -0.01, 10);
    expect(r.inflacion).toBe(0.05);
  });

  it("la probabilidad de perderle a la inflación sale de los escenarios", () => {
    const w = [100, 0, 0, 0, 0, 0, 0, 0, 0, 0];
    // esperado real = 2 %; escenarios en dólares +10 % y −10 % con media 0: queda +12 % y −8 %.
    const r = evaluarContraInflacion(escenarios, w, real, 0);
    expect(r.probPerder).toBeCloseTo(0.5, 10);
  });

  it("sin pesos no hay rendimiento y la chance de perder es 0 si ningún escenario se mueve", () => {
    const quieto = { R: [[0, 0, 0, 0, 0, 0, 0, 0, 0, 0]], p: [1], nombres: ["a"] };
    const r = evaluarContraInflacion(quieto, new Array(10).fill(0), real, 0);
    expect(r.esperado).toBe(0);
    expect(r.probPerder).toBe(0);
  });
});

describe("evaluarContraInflacion con escenarios ya en pesos reales", () => {
  const reales = {
    R: [
      [0.1, 0, 0, 0, 0, 0, 0, 0, 0, 0],
      [-0.05, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    ],
    p: [0.75, 0.25],
    nombres: ["sube", "baja"],
  };
  const realReal = { ...real, en_pesos_reales: true };

  it("el esperado es la media de los escenarios y no se vuelve a estimar", () => {
    const r = evaluarContraInflacion(reales, [100, 0, 0, 0, 0, 0, 0, 0, 0, 0], realReal, 0);
    expect(r.esperado).toBeCloseTo(0.75 * 0.1 + 0.25 * -0.05, 10);
    expect(r.enPesosReales).toBe(true);
  });

  it("la chance de perderle a la inflación es la probabilidad de los escenarios negativos", () => {
    const r = evaluarContraInflacion(reales, [100, 0, 0, 0, 0, 0, 0, 0, 0, 0], realReal, 0);
    expect(r.probPerder).toBeCloseTo(0.25, 10);
  });
});
