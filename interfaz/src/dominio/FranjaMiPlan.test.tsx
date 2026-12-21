import {
  createMemoryHistory,
  createRootRoute,
  createRouter,
  RouterProvider,
} from "@tanstack/react-router";
import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import type { TarjetaMiPlanApi } from "../funciones/miPlan";
import { FranjaMiPlan } from "./FranjaMiPlan";

afterEach(cleanup);

function plan(id: number, estado: TarjetaMiPlanApi["estado"]): TarjetaMiPlanApi {
  return {
    plan_id: id,
    perfil: "moderado",
    horizonte: 6,
    desde: "2026-12-02",
    hasta: "2027-06-02",
    monto: 1_000_000,
    estado,
    meses: [],
    meses_total: 6,
    meses_ganados: 4,
    acumulado_real: 0.012,
    avance: 0.5,
    esperado: 0.02,
    esperado_a_la_fecha: 0.01,
    p10: -0.05,
    p90: 0.08,
    revisar: [],
  } as unknown as TarjetaMiPlanApi;
}

async function montar(tarjetas: TarjetaMiPlanApi[]) {
  const raiz = createRootRoute({ component: () => <FranjaMiPlan tarjetas={tarjetas} /> });
  const router = createRouter({
    routeTree: raiz,
    history: createMemoryHistory({ initialEntries: ["/"] }),
  });
  render(<RouterProvider router={router} />);
  return screen.findByTestId("franja-mi-plan");
}

describe("«Mi plan» como franja (G27 §1.5)", () => {
  it("una fila por plan con su estado y un enlace con nombre accesible al seguimiento", async () => {
    const franja = await montar([plan(1, "en_curso")]);
    expect(within(franja).getAllByRole("link")).toHaveLength(1);
    expect(within(franja).getByRole("link", { name: "Ver seguimiento de Mi plan" })).toBeTruthy();
    expect(franja.getAttribute("data-superficie")).toBe("linea");
  });

  it("muestra a lo sumo dos planes y cuenta los que quedan afuera", async () => {
    const franja = await montar([
      plan(1, "en_curso"),
      plan(2, "para_revisar"),
      plan(3, "en_curso"),
    ]);
    expect(within(franja).getAllByRole("link")).toHaveLength(2);
    expect(franja.textContent).toMatch(/1 (plan|más)/i);
  });

  it("el plan «Para revisar» va primero y el chip «En curso» lleva ícono", async () => {
    const franja = await montar([
      plan(1, "en_curso"),
      plan(2, "en_curso"),
      plan(3, "para_revisar"),
    ]);
    const chips = Array.from(franja.querySelectorAll("[data-chip]"));
    expect(chips[0]?.textContent).toBe("Para revisar");
    expect(chips[1]?.querySelector("svg")).toBeTruthy();
  });
});
