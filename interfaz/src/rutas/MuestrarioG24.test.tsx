import { MuestrarioDecidir } from "./MuestrarioDecidir";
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
      "Brokers: IOL, PPI",
      "Brokers: IOL, PPI, Balanz",
      "Brokers: IOL, PPI, 2 más",
      "Brokers: IOL, PPI, 3 más",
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

describe("Muestrario UI: Decidir hoy (G24)", () => {
  it("muestra la fila de resultados en cada estado y la tabla de brokers con sus casos", async () => {
    render(<MuestrarioDecidir />);
    const filas = screen.getAllByRole("region", { name: "Resultados esperados" });
    expect(filas).toHaveLength(5);
    expect(filas.every((f) => within(f).getAllByRole("term").length === 6)).toBe(true);
    expect(filas.some((f) => f.getAttribute("aria-busy") === "true")).toBe(true);
    expect(screen.getAllByText(/Cargá un aporte/).length).toBeGreaterThan(0);
    expect(screen.getAllByText("No hay plan generado para este plazo.").length).toBeGreaterThan(0);
    expect(await screen.findByRole("dialog")).toBeTruthy();

    const tablas = screen.getAllByRole("table", { name: "Comparar brokers" });
    expect(tablas).toHaveLength(4);
    const ordenes = tablas.map((t) =>
      within(t)
        .getAllByRole("row")
        .slice(1)
        .map((r) => r.getAttribute("data-broker")),
    );
    expect(ordenes[0]).toEqual(["BRK_A", "BRK_C", "BRK_B", "BRK_S"]);
    expect(ordenes[1]).toEqual(["BRK_A", "BRK_S"]);
    expect(ordenes[2]?.every(Boolean)).toBe(true);
  });
});
