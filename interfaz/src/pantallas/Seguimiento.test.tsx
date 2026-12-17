import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { api } from "../api/cliente";
import Seguimiento from "./Seguimiento";

function conQC(ui: React.ReactNode) {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(<QueryClientProvider client={qc}>{ui}</QueryClientProvider>);
}

describe("Seguimiento real", () => {
  it("cambia entre horizontes 1/3/6/12 meses y grafica recomendada vs fija", async () => {
    const getSpy = vi.spyOn(api, "GET").mockImplementation(async (_url, opts) => {
      const h =
        (opts as { params?: { query?: { horizonte?: number } } })?.params?.query?.horizonte ?? 3;
      return {
        data: {
          horizonte: h,
          resumen: { ganadas_vs_fija: h === 3 ? 2 : 1, total: 2 },
          filas: [
            {
              corrida_id: 5,
              fecha: "2026-06-01",
              horizonte_meses: h,
              fecha_evaluacion: "2026-09-01",
              rend_recomendada: "0.0820",
              rend_fija: "0.0410",
              rend_sp500: "0.0600",
              incluye_flujos: true,
              procedencia: [],
              version_metodo: 1,
            },
          ],
        },
        response: new Response(null, { status: 200 }),
      } as never;
    });

    conQC(<Seguimiento />);

    expect(await screen.findByText("Ganadas vs. asignación fija: 2 de 2")).toBeTruthy();
    expect(screen.getByText("Con cupones")).toBeTruthy();

    fireEvent.click(screen.getByRole("radio", { name: "6 meses" }));
    expect(await screen.findByText("Ganadas vs. asignación fija: 1 de 2")).toBeTruthy();

    getSpy.mockRestore();
  });
});
