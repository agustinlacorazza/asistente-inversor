import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { api } from "../api/cliente";
import { TarjetaMiPlan } from "./TarjetaMiPlan";

function conQC(ui: React.ReactNode) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={qc}>{ui}</QueryClientProvider>);
}

const tarjeta = {
  plan_id: 7,
  perfil: "moderado",
  horizonte: 6,
  desde: "2026-12-02",
  hasta: "2027-06-02",
  monto: 1_000_000,
  estado: "en_curso",
  meses: [
    { mes: "2026-12", r_pesos: 0.031, inflacion: 0.025, fuente_inflacion: "indec", real: 0.0059 },
    {
      mes: "2027-01",
      r_pesos: 0.012,
      inflacion: 0.02,
      fuente_inflacion: "estimada",
      real: -0.0078,
    },
  ],
  meses_total: 2,
  meses_ganados: 1,
  acumulado_real: -0.0019,
  avance: 0.3,
  esperado: 0.02,
  esperado_a_la_fecha: 0.006,
  p10: -0.05,
  p90: 0.08,
  revisar: ["Pasaron 4 meses desde el último informe."],
};

function simular(tarjetas: unknown[]) {
  return vi.spyOn(api, "GET").mockResolvedValue({
    data: { tarjetas },
    response: new Response(null, { status: 200 }),
  } as never);
}

describe("Mi plan", () => {
  it("dice cuánto le ganó a la inflación, cuánto iba a esta altura y qué revisar", async () => {
    const espia = simular([tarjeta]);
    conQC(<TarjetaMiPlan />);
    expect(await screen.findByText(/Mi plan · Moderado 6 meses/)).toBeTruthy();
    expect(screen.getByText("En curso")).toBeTruthy();
    expect(screen.getByText(/Le ganaste a la inflación 1 de 2 meses\./)).toBeTruthy();
    expect(screen.getByText(/lo esperado a esta altura era/)).toBeTruthy();
    expect(screen.getByText("Pasaron 4 meses desde el último informe.")).toBeTruthy();
    espia.mockRestore();
  });

  it("marca como estimada la inflación que el INDEC todavía no publicó", async () => {
    const espia = simular([tarjeta]);
    conQC(<TarjetaMiPlan />);
    await screen.findByText(/Mi plan/);
    expect(screen.getAllByText("Estimada")).toHaveLength(1);
    espia.mockRestore();
  });

  it("al terminar, dice si le ganó y pregunta si renueva", async () => {
    const espia = simular([{ ...tarjeta, estado: "terminado_no_gano", revisar: [] }]);
    conQC(<TarjetaMiPlan />);
    expect(await screen.findByText("Terminado: no le ganó a la inflación")).toBeTruthy();
    expect(screen.getByText(/¿renovás con los datos de hoy\?/)).toBeTruthy();
    espia.mockRestore();
  });

  it("sin plan seguido no muestra nada", async () => {
    const espia = simular([]);
    const { container } = conQC(<TarjetaMiPlan />);
    await vi.waitFor(() => expect(espia).toHaveBeenCalled());
    expect(container.textContent).toBe("");
    espia.mockRestore();
  });
});
