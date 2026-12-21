import { describe, expect, it } from "vitest";
import { elegir, type PuntoFrontera } from "./planes";

const w = (n: number) => [n, 10, 10, 10, 10, 10, 10, 10, 10, 10 - n + 10];
const CURVA: PuntoFrontera[] = [
  { w: w(10), esperado: 0.01, cvar: 0.02, prob: 0.3 },
  { w: w(20), esperado: 0.02, cvar: 0.04, prob: 0.4 },
  { w: w(30), esperado: 0.03, cvar: 0.06, prob: 0.5 },
];

describe("elegir con la chance máxima de perderle a la inflación", () => {
  it("sin máximo elige como siempre", () => {
    expect(elegir(CURVA, 0.07, 0)?.esperado).toBe(0.03);
  });

  it.each([
    [0.35, 0.01],
    [0.45, 0.02],
    [0.55, 0.03],
  ])("con máximo %s prefiere el de mayor rendimiento que no lo pasa", (probMax, esperado) => {
    expect(elegir(CURVA, 0.07, 0, probMax)?.esperado).toBe(esperado);
  });

  it("si ninguno llega al máximo, elige el que menos puede perder (G29)", () => {
    expect(elegir(CURVA, 0.07, 0, 0.1)?.esperado).toBe(0.01);
  });

  it("el tope de riesgo manda sobre el máximo", () => {
    expect(elegir(CURVA, 0.01, 0, 0.35)).toBeNull();
  });

  it("un punto sin chance calculada no cuenta como que cumple", () => {
    const sin: PuntoFrontera[] = [{ w: w(10), esperado: 0.01, cvar: 0.02 }, ...CURVA.slice(1)];
    expect(elegir(sin, 0.07, 0, 0.45)?.esperado).toBe(0.02);
  });
});
