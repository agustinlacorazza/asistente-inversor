import {
  createMemoryHistory,
  createRootRoute,
  createRouter,
  RouterProvider,
} from "@tanstack/react-router";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { MuestrarioG27 } from "./MuestrarioG27";

// La franja de «Mi plan» lleva un enlace: necesita un enrutador, como en la aplicación.
async function montar(): Promise<HTMLElement> {
  const raiz = createRootRoute({ component: () => <MuestrarioG27 /> });
  const router = createRouter({
    routeTree: raiz,
    history: createMemoryHistory({ initialEntries: ["/"] }),
  });
  render(<RouterProvider router={router} />);
  return (await screen.findByText(/G27: Decidir hoy/)).closest("section") as HTMLElement;
}

describe("Muestrario UI: G27 (5.5)", () => {
  it("tiene cada sección con su data-forzar-estado: barra, panel de IA, mi plan, procedencia, sin dato y gráficos", async () => {
    const container = await montar();
    const estados = Array.from(container.querySelectorAll("[data-forzar-estado]")).map((e) =>
      e.getAttribute("data-forzar-estado"),
    );
    for (const esperado of [
      "barra-linea",
      "barra-aporte-invalido",
      "barra-cajon",
      "panel-ia-estados",
      "mi-plan-1",
      "mi-plan-2",
      "mi-plan-3",
      "procedencia",
      "sin-dato-tamanos",
      "graficos-cursor",
    ]) {
      expect(estados).toContain(esperado);
    }
  });

  it("muestra los ocho estados de la línea de IA", async () => {
    const container = await montar();
    const ia = container.querySelectorAll("[data-forzar-estado^='ia-']");
    expect(ia).toHaveLength(8);
  });

  it("los cinco gráficos tienen el cursor puesto y una lectura en texto", async () => {
    const container = await montar();
    const seccion = container.querySelector(
      "[data-forzar-estado='graficos-cursor']",
    ) as HTMLElement;
    const lecturas = seccion.querySelectorAll("[data-lectura-cursor]");
    const conTexto = Array.from(lecturas).filter((l) => (l.textContent ?? "").trim() !== "");
    // Lineas, abanico, barras y dispersión nacen con el cursor; el desvío divergente no.
    expect(conTexto.length).toBeGreaterThanOrEqual(4);
  });

  it("la línea de procedencia larga queda en una sola línea que corta con puntos", async () => {
    const container = await montar();
    const lineas = container.querySelectorAll(
      "[data-forzar-estado='procedencia'] [data-procedencia-linea]",
    );
    expect(lineas).toHaveLength(6);
    for (const l of lineas) expect(l.className).toMatch(/text-ellipsis/);
  });
});
