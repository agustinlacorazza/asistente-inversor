import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import type { CostoPorBroker } from "../../motor";
import { CompararBrokers } from "./CompararBrokers";

afterEach(cleanup);

const HOY = "2026-12-19";

function fila(broker: string, nombre: string, totalArs: string | null, motivo: string | null) {
  return {
    broker,
    nombre,
    plan: "estandar",
    totalArs,
    pctAporte: totalArs ? "0.002" : null,
    incierto: false,
    motivoSd: motivo,
    procedencia: totalArs ? "tarifario" : null,
    fechaTarifa: totalArs ? "2026-12-19" : null,
    procedenciaTexto: null,
    soloComisionesArs: null,
    lineas: [],
    avisos: [],
  } as CostoPorBroker;
}

function dibujar(filas: CostoPorBroker[]) {
  render(
    <CompararBrokers
      filas={filas}
      modo="entre_los_que_tienen_tarifa"
      empatados={[]}
      principal={null}
      nombres={{ A: "Alfa", B: "Beta", C: "Gama", D: "Delta" }}
      comisiones={null as never}
      hoy={HOY}
    />,
  );
}

describe("Comparar brokers: un motivo repetido va en una sola línea (G27-3)", () => {
  it("tres brokers sin tarifa por la misma razón dicen el motivo una vez, con sus nombres", () => {
    dibujar([
      fila("A", "Alfa", "1500", null),
      fila("B", "Beta", null, null),
      fila("C", "Gama", null, null),
      fila("D", "Delta", null, null),
    ]);
    const linea = screen.getByTestId("comparar-brokers-sin-costo");
    expect(linea.textContent).toContain("Beta");
    expect(linea.textContent).toContain("Gama");
    expect(linea.textContent).toContain("Delta");
    const tabla = within(screen.getByTestId("comparar-brokers")).getByRole("table");
    // La tabla conserva solo al broker con costo: no hay tres filas con la misma frase.
    expect(within(tabla).getAllByRole("row")).toHaveLength(2);
    expect(screen.queryAllByText("Sin dato")).toHaveLength(0);
  });

  it("un solo broker sin costo conserva su fila y su «Sin dato»", () => {
    dibujar([fila("A", "Alfa", "1500", null), fila("B", "Beta", null, null)]);
    expect(screen.queryByTestId("comparar-brokers-sin-costo")).toBeNull();
    expect(within(screen.getByRole("table")).getAllByRole("row")).toHaveLength(3);
  });
});
