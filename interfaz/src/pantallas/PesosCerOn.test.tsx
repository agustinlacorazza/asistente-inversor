import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { api } from "../api/cliente";
import Pesos from "./Pesos";

function conQC(ui: React.ReactNode) {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(<QueryClientProvider client={qc}>{ui}</QueryClientProvider>);
}

describe("Pesos, CER y ON", () => {
  it("filtra instrumentos por tipo, muestra sin cronograma y abre flujo lateral al clickear", async () => {
    const getSpy = vi.spyOn(api, "GET").mockImplementation(async (url: string) => {
      if (url === "/api/v1/informes/ultimo") {
        return {
          data: { pesos: { letras: [] } },
          response: new Response(null, { status: 200 }),
        } as never;
      }
      if (url === "/api/v1/mercado/instrumentos") {
        return {
          data: {
            fecha_liquidacion: "2026-12-18",
            pendientes_cronograma: ["TX26"],
            items: [
              {
                ticker: "S30E7",
                tipo: "letra",
                emisor: "Tesoro Nacional",
                ley: "ar",
                moneda_emision: "ARS",
                moneda_pago: "ARS",
                indexacion: "ninguna",
                vencimiento: "2027-01-30",
                lamina_minima: "1",
                estado: "analizado",
                fuente_prospecto: "BYMA",
                precio: 115.2,
                volumen: 5000000,
                tir: 0.442,
                duracion: 0.12,
                paridad: null,
                valor_tecnico: null,
                tem: 0.031,
                tna: 0.375,
                aviso: null,
                procedencia: null,
              },
              {
                ticker: "TX26",
                tipo: "bono_cer",
                emisor: "Tesoro Nacional",
                ley: "ar",
                moneda_emision: "ARS",
                moneda_pago: "ARS",
                indexacion: "cer",
                vencimiento: null,
                lamina_minima: null,
                estado: "sin_cronograma",
                fuente_prospecto: null,
                precio: null,
                volumen: null,
                tir: null,
                duracion: null,
                paridad: null,
                valor_tecnico: null,
                tem: null,
                tna: null,
                aviso: "Sin análisis: falta el cronograma",
                procedencia: null,
              },
            ],
          },
          response: new Response(null, { status: 200 }),
        } as never;
      }
      return {
        data: {
          ticker: "TX26",
          tipo: "bono_cer",
          emisor: "Tesoro Nacional",
          moneda_pago: "ARS",
          indexacion: "cer",
          estado: "sin_cronograma",
          fuente_prospecto: null,
          aviso: "Sin análisis: falta el cronograma",
          flujos: [],
        },
        response: new Response(null, { status: 200 }),
      } as never;
    });

    conQC(<Pesos />);

    expect(await screen.findByText("TX26")).toBeTruthy();
    expect(screen.getByText("Sin análisis: falta el cronograma")).toBeTruthy();

    fireEvent.click(screen.getByRole("radio", { name: "CER" }));
    expect(screen.queryByText("S30E7")).toBeNull();
    expect(screen.getByText("TX26")).toBeTruthy();

    fireEvent.click(screen.getByText("TX26"));
    expect(await screen.findByText("Flujo de fondos · TX26")).toBeTruthy();

    getSpy.mockRestore();
  });
});
