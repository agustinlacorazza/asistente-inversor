import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { api } from "../../api/cliente";
import Ordenes from "./Ordenes";

vi.mock("@tanstack/react-router", () => ({
  Link: ({ children, className }: { children: React.ReactNode; className?: string }) => (
    <a href="#perfil" className={className}>
      {children}
    </a>
  ),
}));

function conQuery(ui: React.ReactNode) {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return render(<QueryClientProvider client={qc}>{ui}</QueryClientProvider>);
}

const loteEjemplo = {
  id: 4,
  corrida_id: 9,
  aprobacion_id: 17,
  broker: "otro",
  entorno: "manual" as const,
  creado: "2026-12-17T15:00:00-03:00",
  ordenes: [
    {
      id: 11,
      lote_id: 4,
      ticker: "SPY",
      lado: "compra" as const,
      cantidad: 5,
      precio_limite: "20320.00",
      precio_referencia: "20320.00",
      tolerancia_pct: "2",
      monto_estimado: "101600.00",
      costo_estimado: null,
      creado: "2026-12-17T15:00:00-03:00",
      estado: "borrador" as const,
      eventos: [],
    },
  ],
};

describe("Ordenes manuales", () => {
  it("muestra alerta cuando faltan topes y deshabilita confirmar carga manual", async () => {
    const getSpy = vi.spyOn(api, "GET").mockResolvedValueOnce({
      data: {
        resumen_topes: {
          topes_configurados: false,
          max_por_orden_ars: null,
          max_mensual_ars: null,
          tolerancia_max_pct: null,
          usado_mes_ars: "0.00",
          restante_mes_ars: null,
        },
        lotes: [loteEjemplo],
      },
      response: new Response(null, { status: 200 }),
    } as never);

    conQuery(<Ordenes />);

    expect(await screen.findByText(/Faltan definir topes de órdenes/)).toBeTruthy();
    expect(screen.getByText("Sin dato")).toBeTruthy();
    expect(screen.getByText("Borrador")).toBeTruthy();
    const btnCargar = screen.getByRole("button", { name: "La cargué en mi broker" });
    expect((btnCargar as HTMLButtonElement).disabled).toBe(true);

    getSpy.mockRestore();
  });

  it("muestra barra mensual, copia TICKER;CANTIDAD;PRECIO y permite editar, ejecutar y deshacer", async () => {
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.assign(navigator, { clipboard: { writeText } });

    const getSpy = vi.spyOn(api, "GET").mockResolvedValue({
      data: {
        resumen_topes: {
          topes_configurados: true,
          max_por_orden_ars: "500000.00",
          max_mensual_ars: "1000000.00",
          tolerancia_max_pct: "2",
          usado_mes_ars: "250000.00",
          restante_mes_ars: "750000.00",
        },
        lotes: [loteEjemplo],
      },
      response: new Response(null, { status: 200 }),
    } as never);

    const patchSpy = vi.spyOn(api, "PATCH").mockResolvedValue({
      data: { ...loteEjemplo.ordenes[0], precio_limite: "20400.00" },
      response: new Response(null, { status: 200 }),
    } as never);

    const postSpy = vi.spyOn(api, "POST").mockResolvedValue({
      data: { ...loteEjemplo.ordenes[0], estado: "ejecutada_manual" },
      response: new Response(null, { status: 200 }),
    } as never);

    conQuery(<Ordenes />);

    expect(await screen.findByText(/Usado este mes/)).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "Copiar" }));
    expect(writeText).toHaveBeenCalledWith("SPY;5;20320.00");

    fireEvent.click(screen.getByRole("button", { name: "Editar" }));
    const inputPrecio = screen.getByDisplayValue("20320.00");
    fireEvent.change(inputPrecio, { target: { value: "20400.00" } });
    fireEvent.click(screen.getByRole("button", { name: "Guardar" }));

    await waitFor(() => {
      expect(patchSpy).toHaveBeenCalledWith(
        "/api/v1/ordenes/{orden_id}",
        expect.objectContaining({
          params: { path: { orden_id: 11 } },
          body: { precio_limite: "20400.00" },
        }),
      );
    });

    fireEvent.click(screen.getByRole("button", { name: "La cargué en mi broker" }));
    fireEvent.click(screen.getByRole("button", { name: "Confirmar carga manual" }));

    await waitFor(() => {
      expect(postSpy).toHaveBeenCalledWith(
        "/api/v1/ordenes/{orden_id}/ejecucion-manual",
        expect.objectContaining({
          params: { path: { orden_id: 11 } },
          body: { cantidad: 5, precio: "20320.00" },
        }),
      );
    });

    getSpy.mockRestore();
    patchSpy.mockRestore();
    postSpy.mockRestore();
  });
});
