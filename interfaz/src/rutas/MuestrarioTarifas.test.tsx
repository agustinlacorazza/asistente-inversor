import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { MuestrarioTarifas } from "./MuestrarioTarifas";

describe("Muestrario UI: tarifas de brokers (G25)", () => {
  it("muestra los estados de la tarjeta y la procedencia del costo en «Decidir hoy»", () => {
    render(<MuestrarioTarifas />);
    const todos = screen.getByRole("region", { name: /Tarifas: todos los estados/ });
    for (const texto of ["Usada", "Vieja", "Retenida", "No legible"]) {
      expect(within(todos).getAllByText(texto).length).toBeGreaterThan(0);
    }
    expect(within(todos).getAllByText(/^Sin dato:/)).toHaveLength(3);
    const buscando = screen.getByRole("region", { name: /Tarifas: buscando/ });
    expect(within(buscando).getByRole("button", { name: "Buscando…" })).toBeTruthy();
    const sinLegibles = screen.getByRole("region", { name: /ningún broker se puede leer/ });
    expect(
      within(sinLegibles)
        .getByRole("button", { name: "Actualizar tarifas" })
        .getAttribute("aria-disabled"),
    ).toBe("true");
    const decidir = screen.getByRole("region", { name: /Decidir hoy: costos con su procedencia/ });
    expect(within(decidir).getByText(/Costos al/)).toBeTruthy();
    expect(
      within(decidir).getAllByText(/Derechos de IOL: supuesto declarado/).length,
    ).toBeGreaterThan(0);
    expect(
      within(decidir).getAllByText(/Hace 40 días: puede haber cambiado/).length,
    ).toBeGreaterThan(0);
    expect(document.body.textContent).not.toMatch(/s\/d/);
  });
});
