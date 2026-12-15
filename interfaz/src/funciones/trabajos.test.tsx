import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { EventoTrabajo, OpcionesSuscripcionSSE } from "../api/eventos";
import { TrabajoEnCursoProvider, useTrabajoEnCurso } from "./trabajos";

let opcionesCapturadas: OpcionesSuscripcionSSE | null = null;

vi.mock("../api/eventos", () => ({
  suscribirEventosTrabajo: (_id: string, opciones: OpcionesSuscripcionSSE) => {
    opcionesCapturadas = opciones;
    return () => {
      opcionesCapturadas = null;
    };
  },
}));

function emitir(evento: EventoTrabajo) {
  opcionesCapturadas?.alEvento(evento);
}

function Sonda() {
  const { estado, seguirTrabajo } = useTrabajoEnCurso();
  return (
    <div>
      <button onClick={() => seguirTrabajo("t1", { titulo: "Actualizando noticias" })}>
        seguir
      </button>
      <p data-testid="titulo">{estado?.titulo ?? ""}</p>
      <p data-testid="hechos">{estado?.hechos ?? -1}</p>
      <p data-testid="linea">{estado?.ultimaLinea ?? ""}</p>
    </div>
  );
}

function renderSonda() {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return {
    qc,
    ...render(
      <QueryClientProvider client={qc}>
        <TrabajoEnCursoProvider>
          <Sonda />
        </TrabajoEnCursoProvider>
      </QueryClientProvider>,
    ),
  };
}

describe("useTrabajoEnCurso · seguirTrabajo", () => {
  it("engancha un trabajo ya lanzado por otra pantalla (p. ej. la ingesta del Observatorio)", async () => {
    const { user } = { user: (await import("@testing-library/user-event")).default.setup() };
    renderSonda();
    await user.click(screen.getByRole("button", { name: "seguir" }));
    expect(screen.getByTestId("titulo").textContent).toBe("Actualizando noticias");
    expect(screen.getByTestId("hechos").textContent).toBe("0");
  });

  it("un evento 'detalle' con avance actualiza el progreso en vivo, con el texto de la fuente actual", async () => {
    const user = (await import("@testing-library/user-event")).default.setup();
    renderSonda();
    await user.click(screen.getByRole("button", { name: "seguir" }));

    act(() => {
      emitir({
        trabajo_id: "t1",
        orden: null,
        momento: "2026-12-10T00:00:00Z",
        tipo: "detalle",
        paso: "noticias",
        datos: { texto: "Noticias: 3 de 7 (bcra_comunicaciones_a)", avance: 3 / 7, metricas: {} },
      } as EventoTrabajo);
    });

    expect(screen.getByTestId("linea").textContent).toBe(
      "Noticias: 3 de 7 (bcra_comunicaciones_a)",
    );
    expect(screen.getByTestId("hechos").textContent).toBe(String(Math.round((3 / 7) * 100)));
  });

  it("el evento 'fin' invalida las consultas del Observatorio e informes", async () => {
    const user = (await import("@testing-library/user-event")).default.setup();
    const { qc } = renderSonda();
    const spy = vi.spyOn(qc, "invalidateQueries");
    await user.click(screen.getByRole("button", { name: "seguir" }));

    act(() => {
      emitir({
        trabajo_id: "t1",
        orden: 1,
        momento: "2026-12-10T00:00:05Z",
        tipo: "fin",
        paso: "fin",
        datos: { estado: "terminado", resumen: "Completado." },
      } as EventoTrabajo);
    });

    expect(spy).toHaveBeenCalledWith({ queryKey: ["observatorio"] });
    expect(spy).toHaveBeenCalledWith({ queryKey: ["informe"] });
  });
});
