import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { MuestrarioCifras } from "./MuestrarioCifras";
import { MuestrarioMultiSelector } from "./MuestrarioMultiSelector";

describe("Muestrario UI: G24", () => {
  it("el muestrario del MultiSelector muestra cada selección y cada estado", () => {
    render(<MuestrarioMultiSelector />);
    const cerrado = screen.getByRole("region", { name: "MultiSelector cerrado" });
    for (const nombre of [
      "Brokers: Todos los brokers",
      "Brokers: IOL",
      "Brokers: IOL y PPI",
      "Brokers: IOL, PPI y Balanz",
      "Brokers: IOL, PPI y 2 más",
      "Brokers: IOL, PPI y 3 más",
    ]) {
      expect(within(cerrado).getByRole("button", { name: nombre })).toBeTruthy();
    }
    const abierto = screen.getByRole("region", { name: "MultiSelector abierto" });
    expect(within(abierto).getByRole("group", { name: "Sin resultados" })).toBeTruthy();
    expect(screen.getByText("Ningún broker coincide con «zzz».")).toBeTruthy();
    const otros = screen.getByRole("region", { name: "Otros estados del MultiSelector" });
    expect(within(otros).getByText("No pudimos cargar los brokers.")).toBeTruthy();
    expect(
      within(otros)
        .getByRole("button", { name: /Brokers: IOL/ })
        .getAttribute("aria-disabled"),
    ).toBe("true");
    expect(otros.querySelector("[aria-busy='true']")).toBeTruthy();
  });

  it("el muestrario de cifras compara completa y compacta, y deja el popover abierto", async () => {
    render(<MuestrarioCifras />);
    expect(screen.getAllByText("$ 1,12 M").length).toBeGreaterThan(0);
    expect(screen.getAllByText("−$ 1,12 M").length).toBeGreaterThan(0);
    expect(await screen.findByRole("dialog", { name: "Ganancia esperada" })).toBeTruthy();
  });
});
