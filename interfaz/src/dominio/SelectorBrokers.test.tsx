import { describe, expect, it } from "vitest";
import { etiquetaClaseCostoPlural, etiquetaPlan } from "../textos/etiquetas";
import { letrasMonograma } from "./SelectorBrokers";

describe("Monograma de un broker (G24 N8)", () => {
  it("usa el nombre corto si tiene 3 letras o menos: IOL, PPI e IEB", () => {
    expect(letrasMonograma("InvertirOnline", "IOL")).toBe("IOL");
    expect(letrasMonograma("Portfolio Personal Inversiones", "PPI")).toBe("PPI");
    expect(letrasMonograma("IEB (Invertir en Bolsa)", "IEB")).toBe("IEB");
  });

  it("nunca deja un paréntesis ni un símbolo: el viejo «I(» de IEB", () => {
    expect(letrasMonograma("IEB (Invertir en Bolsa)")).not.toContain("(");
    expect(letrasMonograma("(Mi) Broker 24")).toMatch(/^\p{L}+$/u);
  });

  it("sin nombre corto usa la sigla entre paréntesis, y si no, las iniciales de las dos primeras palabras", () => {
    expect(letrasMonograma("Invertir en Bolsa (IEB)")).toBe("IEB");
    expect(letrasMonograma("Bull Market Brokers", "Bull")).toBe("BM");
    expect(letrasMonograma("Cocos Capital", "Cocos")).toBe("CC");
    expect(letrasMonograma("Balanz", "Balanz")).toBe("BA");
  });

  it("nunca pasa de 3 letras", () => {
    expect(letrasMonograma("Alfa Beta Gama Delta (ALFA)").length).toBeLessThanOrEqual(3);
  });
});

describe("etiquetaPlan y clases de costo en plural", () => {
  it("«estandar» se muestra «Estándar» y los planes de riesgo siguen igual", () => {
    expect(etiquetaPlan("estandar")).toBe("Estándar");
    expect(etiquetaPlan("largo")).toBe("Largo plazo");
    expect(etiquetaPlan("alto")).toBe("Más riesgo");
  });

  it("un id desconocido no se muestra crudo: _ por espacio y primera en mayúscula", () => {
    expect(etiquetaPlan("plan_trader")).toBe("Plan trader");
    expect(etiquetaPlan("plan_trader")).not.toContain("_");
    expect(etiquetaPlan("")).toBe("Otro plan");
  });

  it("las clases de costo salen en plural y sin el id interno", () => {
    expect(etiquetaClaseCostoPlural("cedear")).toBe("CEDEARs");
    expect(etiquetaClaseCostoPlural("acciones_ar")).toBe("acciones");
    expect(etiquetaClaseCostoPlural("clase_rara")).toBe("clase rara");
  });
});
