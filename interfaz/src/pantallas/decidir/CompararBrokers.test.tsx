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
    }
  });
});
