import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import caso1 from "../../motor/__vectores__/decision_plazo_caso1.json";
import caso from "../../motor/__vectores__/g24_caso_economista.json";
import {
  recalcular,
  type CatalogoCostos,
  type ContextoDecision,
  type ResultadoDecision,
} from "../../motor";
import { CompararBrokers } from "./CompararBrokers";
import { motivoVisible } from "./brokersTexto";

afterEach(cleanup);

const CTX = {
  huella: "h",
  corrida_id: 1,
  fecha: "2026-12-18",
  perfil: caso1.perfil,
  tendencias: null,
  bonos_disponibles: caso1.bonos,
  letras_disponibles: caso1.letras,
  precios: caso1.precios,
  lotes: {},
  planes: caso1.casos.caso1_cinco_claves.planes,
  comisiones: {
    catalogo: caso.catalogoCostos as unknown as CatalogoCostos,
    propias: [],
    principal: caso.principal,
    planes: {},
  },
  tenencias_valuadas: { items: [] },
} as unknown as ContextoDecision;

function resultado(): ResultadoDecision {
  return recalcular(CTX, {
    aporteArs: caso.aporte,
    horizonte: "moderado_3",
    modo: "aislado",
    ajustes: [],
    brokers: [],
    planBroker: "estandar",
    tenencias: [],
  });
}

describe("«Comparar brokers»: los chips no dependen solo del color (UX C1)", () => {
  it("«Más barato», «Principal» y «Sin tarifa» llevan texto y un ícono", () => {
    const r = resultado();
    render(
      <CompararBrokers
        filas={r.costosPorBroker}
        modo={r.brokersModo}
        empatados={r.brokersEmpatados}
        principal={caso.principal}
        nombres={{ BRK_A: "Alfa", BRK_B: "Beta", BRK_C: "Gama", BRK_S: "Sigma" }}
      />,
    );
    const tabla = screen.getByRole("table", { name: "Comparar brokers" });
    const fila = (id: string) => tabla.querySelector(`[data-broker='${id}']`) as HTMLElement;
    const chips: Array<[string, string]> = [
      ["BRK_A", "Más barato"],
      ["BRK_B", "Principal"],
      ["BRK_S", "Sin tarifa"],
    ];
    for (const [id, texto] of chips) {
      const chip = within(fila(id)).getByText(texto).closest("span.inline-flex") as HTMLElement;
      expect(chip, `${id}: ${texto}`).toBeTruthy();
      expect(chip.textContent?.trim()).toBe(texto);
      expect(chip.querySelector("svg"), `${texto} lleva ícono`).toBeTruthy();
      // N5: el chip va siempre en su propio renglón, debajo del nombre, y no parte su texto.
      const nombre = fila(id).querySelector("[data-nombre-broker]") as HTMLElement;
      const contenedor = chip.closest("[data-chips-broker]") as HTMLElement;
      expect(contenedor, `${id}: los chips van debajo del nombre`).toBeTruthy();
      expect(nombre.contains(chip)).toBe(false);
      expect(
        nombre.compareDocumentPosition(contenedor) & Node.DOCUMENT_POSITION_FOLLOWING,
      ).toBeTruthy();
      expect(chip.className).toContain("whitespace-nowrap");
    }
  });
});

describe("«Comparar brokers»: motivo sin jerga ni nombre repetido (G24 N2) y «Sin dato» parejo (N4)", () => {
  it("motivoVisible quita el prefijo del broker y traduce las dos reglas con la clase en plural", () => {
    expect(motivoVisible("Sigma: falta comisión de cedear en el catálogo.")).toBe(
      "Todavía no tenemos la comisión de CEDEARs. Podés cargarla en Configuración → Perfil y brokers.",
    );
    expect(motivoVisible("Sigma: falta comisión de acciones_ar en el catálogo.")).toContain(
      "comisión de acciones.",
    );
    expect(
      motivoVisible(
        "IOL: los tramos de comisión de bonos no dicen desde qué volumen rige cada uno.",
      ),
    ).toBe(
      "Los tramos de comisión de bonos no dicen desde qué monto rige cada uno. Revisá el tarifario.",
    );
    // Cualquier otro motivo: solo se le quita el prefijo.
    expect(motivoVisible("PPI: falta rescate de FCI.")).toBe("Falta rescate de FCI.");
    expect(motivoVisible("Faltan derechos de mercado para cedear.")).not.toContain("cedear");
    expect(motivoVisible(null)).toBeNull();
    // El id interno de una clase que no conocemos no se muestra crudo.
    expect(motivoVisible("X: falta comisión de clase_nueva en el catálogo.")).not.toContain("_");
  });

  it("la fila sin tarifa no empieza con el nombre del broker ni dice «catálogo» o «cedear»", () => {
    const r = resultado();
    render(
      <CompararBrokers
        filas={r.costosPorBroker}
        modo={r.brokersModo}
        empatados={r.brokersEmpatados}
        principal={caso.principal}
        nombres={{ BRK_A: "Alfa", BRK_B: "Beta", BRK_C: "Gama", BRK_S: "Sigma" }}
      />,
    );
    const fila = screen
      .getByRole("table", { name: "Comparar brokers" })
      .querySelector("[data-broker='BRK_S']") as HTMLElement;
    const textos = Array.from(fila.querySelectorAll("td, th span:last-child")).map(
      (n) => n.textContent ?? "",
    );
    const motivos = textos.filter((t) => /tenemos|tarifa/i.test(t));
    expect(motivos.length).toBeGreaterThan(0);
    for (const t of motivos) {
      expect(t.startsWith("Sigma")).toBe(false);
      expect(t).not.toContain("catálogo");
      expect(t).not.toContain("cedear");
    }
  });

  it("«Sin dato» en «Costo total» y en «% del aporte» tiene el mismo peso (400) y color", () => {
    const r = resultado();
    render(
      <CompararBrokers
        filas={r.costosPorBroker}
        modo={r.brokersModo}
        empatados={r.brokersEmpatados}
        principal={caso.principal}
        nombres={{ BRK_A: "Alfa", BRK_B: "Beta", BRK_C: "Gama", BRK_S: "Sigma" }}
      />,
    );
    const fila = screen
      .getByRole("table", { name: "Comparar brokers" })
      .querySelector("[data-broker='BRK_S']") as HTMLElement;
    const celdas = within(fila).getAllByText("Sin dato");
    expect(celdas.length).toBeGreaterThanOrEqual(2);
    for (const c of celdas) {
      expect(c.className).toContain("font-normal");
      expect(c.className).toContain("text-texto-2");
    }
  });
});
