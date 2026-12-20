import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { describe, expect, it, vi } from "vitest";
import { servidorMsw } from "../pruebas/msw";
import { PreguntaleIA } from "./PreguntaleIA";

function renderConQC(ui: React.ReactElement) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={qc}>{ui}</QueryClientProvider>);
}

describe("PreguntaleIA", () => {
  it("renderiza hasta 5 chips, contador n/280, estimación y error en línea 422", async () => {
    const postSpy = vi.fn();
    servidorMsw.use(
      http.get("*/api/v1/decidir/consultas", () =>
        HttpResponse.json({
          corrida_id: 1,
          chips: [
            {
              id: "cobertura_dolar",
              texto: "Priorizar cobertura en dólares",
              tipo: "propone_ajustes",
              plantilla: "P1",
            },
            {
              id: "mas_conservador",
              texto: "Más conservador este mes",
              tipo: "propone_ajustes",
              plantilla: "P2",
            },
            {
              id: "explicar:SPY",
              texto: "¿Por qué SPY pesa 35,0 %?",
              tipo: "solo_explica",
              plantilla: "P3",
            },
          ],
          estimacion: {
            proveedor: "gemini",
            es_local: false,
            costo_estimado_usd: "0.0040",
            etiqueta: "≈ US$ 0,004 · Gemini",
            tope_mensual_usd: "10.00",
            gastado_mes_usd: "0.2500",
            tope_agotado: false,
          },
          consultas: [],
        }),
      ),
      http.post("*/api/v1/decidir/consultas", async ({ request }) => {
        postSpy(await request.json());
        return HttpResponse.json(
          {
            type: "urn:inversor:problema:privacidad_pregunta",
            title: "La pregunta incluye montos o cantidades",
            status: 422,
            detail: "La IA solo trabaja con porcentajes: sacá el monto y volvé a preguntar.",
            codigo: "privacidad_pregunta",
          },
          { status: 422 },
        );
      }),
    );

    renderConQC(<PreguntaleIA corridaId={1} analisisVersion={1} />);

    expect(await screen.findByText("Priorizar cobertura en dólares")).toBeTruthy();
    expect(screen.getByText("≈ US$ 0,004 · Gemini")).toBeTruthy();

    const input = screen.getByRole("textbox");
    fireEvent.change(input, { target: { value: "Si pongo $ 2.500.000?" } });
    expect(screen.getByText("21/280")).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "Preguntar" }));
    expect(await screen.findByText(/solo trabaja con porcentajes/)).toBeTruthy();
    expect(postSpy).toHaveBeenCalledTimes(1);
  });

  it("B3: el campo es multilínea (el ejemplo se lee entero), el contador queda fuera del campo y Enter envía", async () => {
    const postSpy = vi.fn();
    servidorMsw.use(
      http.get("*/api/v1/decidir/consultas", () =>
        HttpResponse.json({ corrida_id: 1, chips: [], estimacion: null, consultas: [] }),
      ),
      http.post("*/api/v1/decidir/consultas", async ({ request }) => {
        postSpy(await request.json());
        return HttpResponse.json({}, { status: 500 });
      }),
    );
    renderConQC(<PreguntaleIA corridaId={1} analisisVersion={1} />);
    const campo = (await screen.findByRole("textbox")) as HTMLTextAreaElement;
    expect(campo.tagName).toBe("TEXTAREA");
    expect(campo.rows).toBeGreaterThanOrEqual(2);
    expect(campo.placeholder).toContain("Ej.:");
    // El contador no va dentro de un contenedor del campo ni flota sobre él.
    const contador = screen.getByText("0/280");
    expect(contador.className).not.toContain("absolute");
    expect(contador.contains(campo)).toBe(false);
    // Los saltos de línea pegados se vuelven espacios: la pregunta sigue siendo de una sola línea.
    fireEvent.change(campo, { target: { value: "¿Más\nconservador?" } });
    expect(campo.value).toBe("¿Más conservador?");
    fireEvent.keyDown(campo, { key: "Enter" });
    await vi.waitFor(() => expect(postSpy).toHaveBeenCalledTimes(1));
  });

  it("deshabilita envío cuando el tope mensual está agotado", async () => {
    servidorMsw.use(
      http.get("*/api/v1/decidir/consultas", () =>
        HttpResponse.json({
          corrida_id: 1,
          chips: [
            {
              id: "riesgo_principal",
              texto: "¿Cuál es el mayor riesgo hoy?",
              tipo: "solo_explica",
              plantilla: "P1",
            },
          ],
          estimacion: {
            proveedor: "gemini",
            es_local: false,
            costo_estimado_usd: "0.0040",
            etiqueta: "≈ US$ 0,004 · Gemini",
            tope_mensual_usd: "10.00",
            gastado_mes_usd: "10.0000",
            tope_agotado: true,
          },
          consultas: [],
        }),
      ),
    );

    renderConQC(<PreguntaleIA corridaId={1} />);
    const btnChip = (await screen.findByText("¿Cuál es el mayor riesgo hoy?")).closest("button");
    expect(btnChip?.disabled).toBe(true);
    const btnEnviar = screen.getByRole("button", { name: "Preguntar" }) as HTMLButtonElement;
    expect(btnEnviar.disabled).toBe(true);
  });
});
