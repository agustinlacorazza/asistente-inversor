import { describe, expect, it } from "vitest";
import { elegir, type PuntoFrontera } from "./planes";

const w = (n: number) => [n, 10, 10, 10, 10, 10, 10, 10, 10, 10 - n + 10];
const CURVA: PuntoFrontera[] = [
  { w: w(10), esperado: 0.01, cvar: 0.02, prob: 0.3 },
  { w: w(20), esperado: 0.02, cvar: 0.04, prob: 0.4 },
  { w: w(30), esperado: 0.03, cvar: 0.06, prob: 0.5 },
];

describe("elegir con piso de rendimiento", () => {
  it("sin piso elige como siempre", () => {
    expect(elegir(CURVA, 0.07, 0)?.esperado).toBe(0.03);
  });

  it("el piso descarta a los que rinden menos", () => {
    expect(elegir(CURVA, 0.05, 0.05, null, 0.015)?.esperado).toBe(0.02);
  });

  it("si ninguno llega al piso no hay plan", () => {
    expect(elegir(CURVA, 0.07, 0, null, 0.05)).toBeNull();
  });

  it("la chance máxima no puede empujar por debajo del piso", () => {
    expect(elegir(CURVA, 0.07, 0, 0.35)?.esperado).toBe(0.01);
    expect(elegir(CURVA, 0.07, 0, 0.35, 0.015)?.esperado).toBe(0.02);
  });

  it("la chance máxima sigue valiendo entre los que pasan el piso", () => {
    expect(elegir(CURVA, 0.07, 0, 0.45, 0.015)?.esperado).toBe(0.02);
  });

  it("si ninguno llega a la chance máxima, elige el que menos puede perder", () => {
    expect(elegir(CURVA, 0.07, 0, 0.1)?.esperado).toBe(0.01);
    expect(elegir(CURVA, 0.07, 0, 0.1, 0.015)?.esperado).toBe(0.02);
  });

  it("un piso de cero deja afuera al que pierde contra la inflación", () => {
    const perdedor: PuntoFrontera[] = [{ w: w(10), esperado: -0.004, cvar: 0.02, prob: 0.3 }];
    expect(elegir(perdedor, 0.03, 0, null, 0)).toBeNull();
  });
});
