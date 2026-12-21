import { describe, expect, it } from "vitest";
import {
  EXPRESION_LINEA_PROCEDENCIA,
  fuenteConCapitalizacion,
  lineaDeProcedencia,
  lineaProcedencia,
  nombreDeFuente,
} from "./procedencia";

describe("lineaProcedencia (G27 §2.1)", () => {
  it("las siglas y los nombres propios se respetan", () => {
    expect(lineaProcedencia({ fuente: "BCRA", fecha: "2026-12-18" }, 2026)).toBe("BCRA · 18 dic");
    expect(lineaProcedencia({ fuente: "ArgentinaDatos", fecha: "2026-12-18" }, 2026)).toBe(
      "ArgentinaDatos · 18 dic",
    );
    expect(lineaProcedencia({ fuente: "Yahoo Finance", fecha: "2026-12-18" }, 2026)).toBe(
      "Yahoo Finance · 18 dic",
    );
    expect(lineaProcedencia({ fuente: "INDEC", fecha: "2026-11-30" }, 2026)).toBe("INDEC · 30 nov");
  });

  it("las palabras comunes van en minúscula inicial", () => {
    expect(fuenteConCapitalizacion("Tarifario de IOL")).toBe("tarifario de IOL");
    expect(fuenteConCapitalizacion("Cálculo propio")).toBe("cálculo propio");
    expect(fuenteConCapitalizacion("Cargado por vos")).toBe("cargado por vos");
    expect(fuenteConCapitalizacion("BCRA")).toBe("BCRA");
  });

  it("la fecha del dato lleva el año solo si es de otro año", () => {
    expect(lineaProcedencia({ fuente: "BCRA", fecha: "2025-12-18" }, 2026)).toBe(
      "BCRA · 18 dic 2025",
    );
    expect(lineaProcedencia({ fuente: "BCRA", fecha: "2026-12-18" }, 2026)).toBe("BCRA · 18 dic");
  });

  it("un calificativo va al final y es uno solo", () => {
    expect(
      lineaProcedencia(
        { fuente: "tarifario de Bull", fecha: "2026-12-19", calificativo: "orientativo" },
        2026,
      ),
    ).toBe("tarifario de Bull · 19 dic · orientativo");
    expect(
      lineaProcedencia(
        { fuente: "tarifario de IOL", fecha: "2026-11-12", calificativo: "hace 38 días" },
        2026,
      ),
    ).toBe("tarifario de IOL · 12 nov · hace 38 días");
  });

  it("«cálculo propio» y «cargado por vos» no llevan fecha", () => {
    expect(lineaProcedencia({ fuente: "cálculo propio", fecha: "2026-12-18" }, 2026)).toBe(
      "cálculo propio",
    );
    expect(lineaProcedencia({ fuente: "Cargado por vos", fecha: "2026-12-18" }, 2026)).toBe(
      "cargado por vos",
    );
  });

  it("sin fecha, la línea es solo la fuente; sin dato es «sin dato» y nada más", () => {
    expect(lineaProcedencia({ fuente: "BCRA" })).toBe("BCRA");
    expect(lineaProcedencia({ fuente: "BCRA", fecha: "no es una fecha" })).toBe("BCRA");
    expect(
      lineaProcedencia({ fuente: "sin dato", fecha: "2026-12-18", calificativo: "supuesto" }),
    ).toBe("sin dato");
    expect(lineaProcedencia({ fuente: "  " })).toBe("sin dato");
  });

  it("toda línea cumple la expresión de §2.4", () => {
    const casos = [
      lineaProcedencia({ fuente: "BCRA", fecha: "2026-12-18" }, 2026),
      lineaProcedencia({ fuente: "BCRA / ArgentinaDatos", fecha: "2025-01-02" }, 2026),
      lineaProcedencia({ fuente: "Yahoo Finance / FRED", fecha: "2026-12-18" }, 2026),
      lineaProcedencia({ fuente: "cálculo propio" }),
      lineaProcedencia({ fuente: "cargado por vos" }),
      lineaProcedencia({ fuente: "sin dato" }),
      lineaProcedencia(
        { fuente: "Tarifario de PPI", fecha: "2026-12-01", calificativo: "supuesto" },
        2026,
      ),
      lineaProcedencia(
        { fuente: "Tarifario de Bull", fecha: "2026-12-19", calificativo: "orientativo" },
        2026,
      ),
      lineaProcedencia(
        { fuente: "Tarifario de IOL", fecha: "2026-10-01", calificativo: "hace 80 días" },
        2026,
      ),
    ];
    for (const caso of casos) {
      expect(caso, caso).toMatch(EXPRESION_LINEA_PROCEDENCIA);
    }
  });

  it("la expresión rechaza lo que no es una línea de procedencia", () => {
    for (const mala of [
      "Procedencia: sin dato",
      "Tarifario de IOL · fecha sin dato",
      "bcra · 18 dic",
      "BCRA · 18 diciembre",
      "BCRA · 18 dic · hace 37 días: puede haber cambiado",
    ]) {
      expect(mala, mala).not.toMatch(EXPRESION_LINEA_PROCEDENCIA);
    }
  });
});

describe("nombreDeFuente y lineaDeProcedencia", () => {
  it("el motor local es un cálculo propio y no lleva fecha", () => {
    const proc = {
      fuente: "motor_local",
      referencia: "escenarios.cvar95",
      metodo: "calculado",
      fecha_dato: "2026-12-18",
    };
    expect(nombreDeFuente(proc)).toBe("cálculo propio");
    expect(lineaDeProcedencia(proc, 2026)).toBe("cálculo propio");
  });

  it("la base local usa la fuente que declara la referencia", () => {
    const proc = {
      fuente: "base_local",
      referencia: "ArgentinaDatos · riesgo país",
      metodo: "directo",
      fecha_dato: "2026-12-18",
    };
    expect(lineaDeProcedencia(proc, 2026)).toBe("ArgentinaDatos · 18 dic");
  });

  it("un id interno nunca se muestra en snake_case", () => {
    const humano = nombreDeFuente({ fuente: "fuente_rara", referencia: "x", metodo: "directo" });
    expect(humano).toBe("Fuente rara");
    expect(humano).not.toMatch(/_/);
  });

  it("un id de serie («dolar:ccl») no inventa la fuente ni muestra la referencia como si lo fuera", () => {
    const linea = lineaDeProcedencia(
      {
        fuente: "dolar:ccl",
        referencia: "Último dólar CCL guardado",
        metodo: "directo",
        fecha_dato: "2026-12-20",
      },
      2026,
    );
    expect(linea).toBe("fuente sin dato · 20 dic");
    expect(linea).toMatch(EXPRESION_LINEA_PROCEDENCIA);
  });

  it("sin procedencia, «sin dato»", () => {
    expect(lineaDeProcedencia(null)).toBe("sin dato");
    expect(lineaDeProcedencia(undefined)).toBe("sin dato");
  });
});
