import { describe, expect, it } from "vitest";
import {
  fechaDiaMes,
  nombreCortoBroker,
  pesosCompacto,
  pesosConSigno,
  pesosEnPalabras,
} from "./index";

describe("pesosCompacto (G24 §1.3)", () => {
  const casos: Array<[number, boolean | undefined, string]> = [
    [1_124_444, undefined, "$ 1,12 M"],
    [-1_124_444, undefined, "−$ 1,12 M"],
    [1_250_000, true, "+$ 1,25 M"],
    [845_300, undefined, "$ 845 mil"],
    [25_500, undefined, "$ 25,5 mil"],
    [25_000, undefined, "$ 25 mil"],
    [999_600, undefined, "$ 1,00 M"],
    [1_250_000_000, undefined, "$ 1.250 M"],
    [999_999_999, undefined, "$ 1.000 M"],
    [25_000_000, undefined, "$ 25,00 M"],
    [999, undefined, "$ 999"],
    [-500, undefined, "−$ 500"],
    [500, true, "+$ 500"],
    [99_960, undefined, "$ 100 mil"],
    [1_000, undefined, "$ 1 mil"],
    [0, true, "$ 0"],
    [0.2, true, "$ 0"],
  ];
  it.each(casos)("%s (signo %s) da %s", (valor, signo, esperado) => {
    expect(pesosCompacto(valor, { signo })).toBe(esperado);
  });

  it("devuelve s/d si no hay número", () => {
    expect(pesosCompacto(null)).toBe("s/d");
    expect(pesosCompacto(Number.NaN)).toBe("s/d");
  });
});

describe("pesosConSigno y pesosEnPalabras", () => {
  it("lleva el signo siempre y el cero va sin signo", () => {
    expect(pesosConSigno(25_000)).toBe("+$ 25.000");
    expect(pesosConSigno(-12_000)).toBe("−$ 12.000");
    expect(pesosConSigno(0)).toBe("$ 0");
    expect(pesosConSigno(-0.4)).toBe("$ 0");
    expect(pesosConSigno(undefined)).toBe("s/d");
  });

  it("dice «pesos» y «menos» en lugar de «$» y «−»", () => {
    expect(pesosEnPalabras(-1_124_444)).toBe("menos 1.124.444 pesos");
    expect(pesosEnPalabras(1_124_444)).toBe("1.124.444 pesos");
    expect(pesosEnPalabras(25_000, { signo: true })).toBe("más 25.000 pesos");
    expect(pesosEnPalabras(0)).toBe("0 pesos");
  });
});

describe("fechaDiaMes", () => {
  it("omite el año del año de referencia y lo agrega si es otro", () => {
    expect(fechaDiaMes("2026-12-18", 2026)).toBe("18 dic");
    expect(fechaDiaMes("2025-12-18", 2026)).toBe("18 dic 2025");
    expect(fechaDiaMes("2026-01-05T10:00:00-03:00", 2026)).toBe("5 ene");
  });
  it("devuelve s/d si no hay fecha válida", () => {
    expect(fechaDiaMes(null)).toBe("s/d");
    expect(fechaDiaMes("ayer", 2026)).toBe("s/d");
  });
});

describe("nombreCortoBroker", () => {
  it("usa el mapa por id y, si falta, la primera palabra del nombre", () => {
    expect(nombreCortoBroker("iol", "InvertirOnline")).toBe("IOL");
    expect(nombreCortoBroker("ppi")).toBe("PPI");
    expect(nombreCortoBroker("otro", "Mi Broker Chico")).toBe("Mi");
    expect(nombreCortoBroker("xyz")).toBe("xyz");
  });
});
