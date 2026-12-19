import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
  createMemoryHistory,
  createRootRoute,
  createRouter,
  RouterProvider,
} from "@tanstack/react-router";
import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { afterEach, describe, expect, it } from "vitest";
import { TrabajoEnCursoProvider } from "../funciones/trabajos";
import caso1 from "../motor/__vectores__/decision_plazo_caso1.json";
import { servidorMsw } from "../pruebas/msw";
import DecidirHoy from "./DecidirHoy";

const INFORME = {
  corrida: 7,
  fecha: "2026-12-18",
  aprobada: null,
  analisis: null,
  recomendacion: { aporte: String(caso1.aporte), compras: [] },
  tablero: { argentina: [], mundo: [] },
  ccl: { valor: "1450", procedencia: null },
  avisos: [],
};

function contexto(planes: unknown) {
  return {
    huella: "h-g23-pantalla",
    corrida_id: 7,
    fecha: "2026-12-18",
    perfil: caso1.perfil,
    tendencias: null,
    bonos_disponibles: caso1.bonos,
    letras_disponibles: caso1.letras,
    precios: caso1.precios,
    lotes: {},
    planes,
    comisiones: { catalogo: { mercado: {}, brokers: {} }, propias: [] },
    tenencias_valuadas: { items: [] },
  };
}

function servir(planes: unknown) {
  servidorMsw.use(
    http.get("*/api/v1/informes/ultimo", () => HttpResponse.json(INFORME)),
    http.get("*/api/v1/decidir/contexto", () => HttpResponse.json(contexto(planes))),
    http.get("*/api/v1/decidir/propuestas", () =>
      HttpResponse.json({ propuestas: [], veredicto_revisor: null }),
    ),
    http.get("*/api/v1/brokers", () => HttpResponse.json({ brokers: [] })),
    http.get("*/api/v1/observatorio/tesis", () => new HttpResponse(null, { status: 404 })),
  );
}

function pintar() {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  const raiz = createRootRoute({
    component: () => (
      <QueryClientProvider client={qc}>
        <TrabajoEnCursoProvider>
          <DecidirHoy />
        </TrabajoEnCursoProvider>
      </QueryClientProvider>
    ),
  });
  const router = createRouter({
    routeTree: raiz,
    history: createMemoryHistory({ initialEntries: ["/"] }),
  });
  return render(<RouterProvider router={router} />);
}

function tickersDeLaLista(): string[] {
  const tabla = screen.getByRole("table", { name: "Qué comprar ahora" });
  return within(tabla)
    .getAllByRole("row")
    .slice(1)
    .map((fila) => within(fila).getAllByRole("cell")[0]?.textContent ?? "");
}

afterEach(cleanup);

describe("Decidir hoy por plazo (G23)", () => {
  it("cambiar de 3 a 6 meses cambia la lista de compras (planes distintos del paquete del caso 1)", async () => {
    servir(caso1.casos.caso1_cinco_claves.planes);
    const user = userEvent.setup();
    pintar();

    await user.click(await screen.findByRole("radio", { name: "Rendir en 3 meses" }));
    await waitFor(() => expect(tickersDeLaLista().some((t) => t.includes("LT03"))).toBe(true));
    const de3 = tickersDeLaLista();
    expect(de3.some((t) => t.includes("XB02"))).toBe(true);
    expect(de3.some((t) => t.includes("LT06"))).toBe(false);
    expect(screen.getByText("Reparto con el riesgo estándar del plan.")).toBeTruthy();

    await user.click(screen.getByRole("radio", { name: "Rendir en 6 meses" }));
    await waitFor(() => expect(tickersDeLaLista().some((t) => t.includes("LT06"))).toBe(true));
    const de6 = tickersDeLaLista();
    expect(de6.some((t) => t.includes("XB03"))).toBe(true);
    expect(de6.some((t) => t.includes("LT03"))).toBe(false);
    expect(de6).not.toEqual(de3);

    // «Más riesgo» a 6 meses es otro plan (alto_6): compra IBIT.
    await user.click(screen.getByRole("radio", { name: "Más riesgo" }));
    await waitFor(() => expect(tickersDeLaLista().some((t) => t.includes("IBIT"))).toBe(true));
  });

  it("largo sigue la estrategia y no se rotula como plan no justificado", async () => {
    servir(caso1.casos.caso1_cinco_claves.planes);
    pintar();
    expect(await screen.findByText(/Sigue tu asignación estratégica/)).toBeTruthy();
    await waitFor(() => expect(tickersDeLaLista().some((t) => t.includes("XB04"))).toBe(true));
    expect(screen.queryByText("Este plan no está justificado hoy")).toBeNull();
  });

  it("con el piso sin cumplir dice que el plan no está justificado y propone liquidez y pesos", async () => {
    servir(caso1.casos.caso2_piso_sin_cumplir.planes);
    const user = userEvent.setup();
    pintar();

    await user.click(await screen.findByRole("radio", { name: "Rendir en 3 meses" }));
    expect(await screen.findByText("Este plan no está justificado hoy")).toBeTruthy();
    expect(
      screen.getByText(
        "Con el piso sin cumplir no hay renta variable: te proponemos liquidez y pesos.",
      ),
    ).toBeTruthy();
    expect(screen.getByText("Lo menos malo, no recomendado")).toBeTruthy();
    await waitFor(() => expect(tickersDeLaLista().some((t) => t.includes("LT03"))).toBe(true));
    expect(tickersDeLaLista().some((t) => t.includes("SPY"))).toBe(false);
  });

  it("sin planes en el paquete, una clave de plazo no cae a la estrategia: todo a liquidez", async () => {
    servir({});
    const user = userEvent.setup();
    pintar();

    await user.click(await screen.findByRole("radio", { name: "Rendir en 6 meses" }));
    expect(await screen.findByText("No hay un plan para este plazo")).toBeTruthy();
    await waitFor(() => expect(tickersDeLaLista()).toEqual(["Liquidez"]));
  });
});
