import { describe, expect, it } from "vitest";
import { etiquetaVerosimilitud, ordenarEscenarios } from "./etiquetas";

describe("etiquetas del Observatorio", () => {
  it("traduce las tres verosimilitudes del contrato", () => {
    expect(etiquetaVerosimilitud("mas_probable")).toBe("Más probable");
    expect(etiquetaVerosimilitud("posible")).toBe("Posible");
    expect(etiquetaVerosimilitud("poco_probable")).toBe("Poco probable");
  });

  it("deja un valor desconocido tal cual, sin inventar", () => {
    expect(etiquetaVerosimilitud("raro")).toBe("raro");
  });

  it("ordena base, favorable y adverso sin importar cómo vinieron", () => {
    const orden = ordenarEscenarios([
      { nombre: "adverso" },
      { nombre: "base" },
      { nombre: "favorable" },
    ]).map((e) => e.nombre);
    expect(orden).toEqual(["base", "favorable", "adverso"]);
  });
});
