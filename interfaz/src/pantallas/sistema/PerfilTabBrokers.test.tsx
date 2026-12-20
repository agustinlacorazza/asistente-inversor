import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it, vi } from "vitest";
import { servidorMsw } from "../../pruebas/msw";
import { PerfilTab } from "./PerfilTab";

const BROKERS = [
  ["iol", "InvertirOnline"],
  ["ppi", "Portfolio Personal Inversiones"],
  ["balanz", "Balanz"],
].map(([id, nombre]) => ({
  id,
  nombre,
  planes: ["estandar"],
  es_principal: id === "iol",
  seleccionado: false,
  tiene_ordenes: false,
}));

const PERFIL = {
  aporte_mensual_ars: 500_000,
  asignacion: { pesos: 60, liquidez: 40 },
  ia: { tope_mensual_usd: 5 },
  brokers: { seleccionados: [], principal: "iol", planes: {} },
  limites_ordenes: null,
};

function montar(opciones: { seleccionados?: string[]; errorBrokers?: boolean } = {}) {
  const guardados = vi.fn();
  servidorMsw.use(
    http.get("*/api/v1/perfil", () => HttpResponse.json(PERFIL)),
    http.get("*/api/v1/brokers", () =>
      opciones.errorBrokers
        ? HttpResponse.json({ codigo: "interno", titulo: "Falló", detalle: "x" }, { status: 500 })
        : HttpResponse.json({
            brokers: BROKERS,
            principal: "iol",
            seleccionados: opciones.seleccionados ?? [],
          }),
    ),
    http.get("*/api/v1/costos/tarifarios", () =>
      HttpResponse.json({ hoy: "2026-12-19", brokers: [] }),
    ),
    http.put("*/api/v1/perfil", async ({ request }) => {
      const cuerpo = await request.json();
      guardados(cuerpo);
      return HttpResponse.json(cuerpo);
    }),
  );
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={qc}>
      <PerfilTab />
    </QueryClientProvider>,
  );
  return { guardados };
}

const selectorBrokers = () => screen.findByRole("button", { name: /^Brokers:/ });

describe("Configuración → Perfil y brokers: brokers que usás", () => {
  it("con la lista guardada vacía muestra «Todos los brokers» y las filas de abajo son de los tres, sin casilla (N7)", async () => {
    montar();
    expect((await selectorBrokers()).textContent).toContain("Todos los brokers");
    expect(screen.getByText("Brokers que usás")).toBeTruthy();
    // Un solo control de selección: las tarjetas de abajo no tienen casillas.
    await waitFor(() => expect(screen.getAllByText("Plan de comisiones")).toHaveLength(3));
    expect(document.querySelectorAll("input[type='checkbox']")).toHaveLength(0);
    expect(screen.getByRole("heading", { name: "Tus brokers" })).toBeTruthy();
    expect(
      screen.getByText(
        "Elegí los brokers arriba. Acá definís el plan de comisiones y cuál es el principal.",
      ),
    ).toBeTruthy();
  });

  it("solo los elegidos tienen fila de plan; el plan se llama «Estándar» y el avatar de cada uno no repite «I(»", async () => {
    montar({ seleccionados: ["iol", "ppi"] });
    await screen.findByRole("button", { name: "Brokers: IOL, PPI" });
    await waitFor(() => expect(screen.getAllByText("Plan de comisiones")).toHaveLength(2));
    expect(screen.queryByText("Balanz", { selector: "span.font-semibold" })).toBeNull();
    expect(document.body.textContent).not.toContain("estandar");
    expect(screen.getAllByText("Estándar").length).toBeGreaterThan(0);
    expect(screen.getByText("IOL", { selector: "span[aria-hidden='true']" })).toBeTruthy();
    expect(screen.getByText("PPI", { selector: "span[aria-hidden='true']" })).toBeTruthy();
  });

  it("con una lista guardada la muestra como chips y marca el principal en el popover", async () => {
    const user = userEvent.setup();
    montar({ seleccionados: ["iol", "ppi"] });
    const boton = await screen.findByRole("button", { name: "Brokers: IOL, PPI" });
    await user.click(boton);
    const dialogo = await screen.findByRole("dialog", { name: "Elegir brokers" });
    expect(
      within(dialogo).getByRole("checkbox", { name: "InvertirOnline, principal" }),
    ).toBeTruthy();
    expect(
      within(dialogo).getByRole("checkbox", { name: "Balanz" }).getAttribute("aria-checked"),
    ).toBe("false");
  });

  it("al elegir otros brokers y guardar, manda la lista a perfil.brokers.seleccionados", async () => {
    const user = userEvent.setup();
    const { guardados } = montar({ seleccionados: ["iol", "ppi"] });
    await user.click(await screen.findByRole("button", { name: "Brokers: IOL, PPI" }));
    const dialogo = await screen.findByRole("dialog", { name: "Elegir brokers" });
    await user.click(
      within(dialogo).getByRole("checkbox", { name: "Portfolio Personal Inversiones" }),
    );
    await user.click(within(dialogo).getByRole("checkbox", { name: "Balanz" }));
    await user.click(within(dialogo).getByRole("button", { name: "Listo" }));
    expect(await screen.findByRole("button", { name: "Brokers: IOL, Balanz" })).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Guardar perfil" }));
    await waitFor(() => expect(guardados).toHaveBeenCalledTimes(1));
    expect(guardados.mock.calls[0]?.[0]).toMatchObject({
      brokers: { seleccionados: ["iol", "balanz"], principal: "iol" },
    });
  });

  it("elegir «Todos» guarda la lista vacía (vacío = todos en el contrato)", async () => {
    const user = userEvent.setup();
    const { guardados } = montar({ seleccionados: ["ppi"] });
    await user.click(await screen.findByRole("button", { name: "Brokers: PPI" }));
    const dialogo = await screen.findByRole("dialog", { name: "Elegir brokers" });
    await user.click(within(dialogo).getByRole("checkbox", { name: "Todos los brokers" }));
    await user.click(within(dialogo).getByRole("button", { name: "Listo" }));
    await user.click(screen.getByRole("button", { name: "Guardar perfil" }));
    await waitFor(() => expect(guardados).toHaveBeenCalledTimes(1));
    expect(guardados.mock.calls[0]?.[0]).toMatchObject({ brokers: { seleccionados: [] } });
  });

  it("si el catálogo no carga muestra el error con «Reintentar»", async () => {
    montar({ errorBrokers: true });
    expect(await screen.findByText("No pudimos cargar los brokers.")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Reintentar" })).toBeTruthy();
  });
});
