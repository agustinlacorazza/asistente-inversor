import { describe, expect, it } from "vitest";
import { cn } from "./cn";

describe("cn y la escala tipográfica propia", () => {
  it("un tamaño de la escala no pisa al color del texto", () => {
    expect(cn("text-texto", "text-kpi")).toBe("text-texto text-kpi");
    expect(cn("text-cuerpo-sm text-texto-2")).toBe("text-cuerpo-sm text-texto-2");
    expect(cn("text-etiqueta", "text-negativo")).toBe("text-etiqueta text-negativo");
  });

  it("dos tamaños de la escala sí se pisan entre sí, gana el último", () => {
    expect(cn("text-cuerpo", "text-metrica")).toBe("text-metrica");
    expect(cn("text-sm", "text-etiqueta")).toBe("text-etiqueta");
  });

  it("dos colores se pisan entre sí", () => {
    expect(cn("text-texto", "text-texto-2")).toBe("text-texto-2");
  });
});
