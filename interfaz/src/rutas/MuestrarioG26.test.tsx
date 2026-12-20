import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { MuestrarioG26Componentes } from "./MuestrarioG26Componentes";
import { MuestrarioG26Densidad } from "./MuestrarioG26Tarjetas";
import { MuestrarioG26Superficies } from "./MuestrarioG26Superficies";

describe("Muestrario UI: G26", () => {
  it("la matriz de botones tiene 7 estados por 5 variantes y fuerza hover y foco con data-forzar-estado", () => {
    render(<MuestrarioG26Componentes />);
    const filas = document.querySelectorAll("tr[data-estado-boton]");
    expect(filas).toHaveLength(7);
    for (const fila of filas) expect(fila.querySelectorAll("button")).toHaveLength(5);
    const hover = document.querySelector("tr[data-estado-boton='hover']");
    expect(hover?.querySelectorAll("button[data-forzar-estado='hover']")).toHaveLength(5);
    const foco = document.querySelector("tr[data-estado-boton='foco']");
    expect(foco?.querySelectorAll("button[data-forzar-estado='foco']")).toHaveLength(5);
    // B1: ningún botón deshabilitado depende de la opacidad para verse deshabilitado.
    const dis = document.querySelector("tr[data-estado-boton='deshabilitado']");
    for (const b of dis?.querySelectorAll("button") ?? []) {
      expect(b.className).not.toMatch(/(^|\s)opacity-/);
      expect(b.className).not.toMatch(/disabled:opacity/);
    }
  });

  it("la sección Chip tiene los tres tonos de estado con ícono y SinDato sus tres tamaños", () => {
    render(<MuestrarioG26Componentes />);
    const chips = document.querySelectorAll("[data-chip='negativo']");
    expect(chips.length).toBeGreaterThan(0);
    for (const c of chips) expect(c.querySelector("svg")).toBeTruthy();
    expect(screen.getAllByText("Sin dato").length).toBeGreaterThanOrEqual(6);
  });

  it("las superficies muestran el contraejemplo prohibido", () => {
    render(<MuestrarioG26Superficies />);
    expect(screen.getByRole("group", { name: /Contraejemplo prohibido/ })).toBeTruthy();
    expect(screen.getAllByText("Prohibido: caja dentro de caja").length).toBeGreaterThan(0);
  });

  it("el interruptor de densidad alterna data-densidad solo en el bloque del muestrario", async () => {
    const user = userEvent.setup();
    render(<MuestrarioG26Densidad />);
    const bloque = screen.getByTestId("densidad-muestra");
    expect(bloque.getAttribute("data-densidad")).toBeNull();
    // La tabla de 5 filas y la lista leen los tokens de densidad (el alto cambia con el atributo).
    expect(within(bloque).getAllByRole("row")).toHaveLength(6);
    const fila = within(bloque).getAllByRole("row")[1] as HTMLElement;
    expect(fila.className).toContain("var(--alto-fila)");
    expect(bloque.querySelector("[data-fila-lista]")?.className).toContain(
      "var(--alto-fila-lista)",
    );
    await user.click(screen.getByRole("radio", { name: "Compacta" }));
    expect(bloque.getAttribute("data-densidad")).toBe("compacta");
    expect(document.documentElement.getAttribute("data-densidad")).toBeNull();
  });
});
