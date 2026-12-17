import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { BarraLimites } from "./BarraLimites";

describe("BarraLimites", () => {
  it("muestra etiquetas humanas, alerta en el límite y permite alternar Ver como tabla", () => {
    render(
      <BarraLimites
        clases={[
          { clase: "mercado_amplio", actualPct: 35, estrategicoPct: 35, maxPct: 40, minPct: 0 },
          { clase: "bonos_usd", actualPct: 35, estrategicoPct: 30, maxPct: 35, minPct: 0 },
          { clase: "liquidez", actualPct: 30, estrategicoPct: 10, maxPct: 100, minPct: 5 },
        ]}
      />,
    );

    expect(screen.getByText("Mercado amplio")).toBeTruthy();
    expect(screen.getByText("Bonos en dólares")).toBeTruthy();
    expect(screen.getByText("en el límite")).toBeTruthy();
    expect(document.body.textContent).not.toContain("mercado_amplio");
    expect(document.body.textContent).not.toContain("bonos_usd");

    fireEvent.click(screen.getByRole("button", { name: "Ver como tabla" }));
    expect(screen.getByRole("table")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Ver como barras" })).toBeTruthy();
  });
});
