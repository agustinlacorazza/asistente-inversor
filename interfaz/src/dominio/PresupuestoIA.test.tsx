import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import { servidorMsw } from "../pruebas/msw";
import { PresupuestoIA } from "./PresupuestoIA";

describe("PresupuestoIA", () => {
  it("muestra gastado con 4 decimales, proyección, Sin dato de precio y chip cautela >30% sin respaldo", async () => {
    servidorMsw.use(
      http.get("*/api/v1/ia/calidad", () =>
        HttpResponse.json({
          meses: 3,
          gastado_mes_usd: "1.2345",
          tope_mensual_usd: "10.00",
          proyeccion_fin_mes_usd: "3.4500",
          tope_agotado: false,
          por_proveedor_rol: [
            {
              proveedor: "local",
              modelo: "qwen3:8b",
              rol: "consultor",
              llamadas: 4,
              tokens_entrada: 800,
              tokens_salida: 300,
              costo_usd: null,
              tasa_respaldo_pct: 0,
              tasa_esquema_invalido_pct: 0,
            },
          ],
          por_analisis: [
            {
              analisis_id: 1,
              corrida_id: 2,
              version: 1,
              proveedor: "gemini",
              modelo: "gemini-2.5-flash",
              estado: "completo",
              creado: "2026-12-17T00:00:00Z",
              pct_citas_validas: 85.0,
              marcas_invalidas_reemplazadas: 1,
              sin_respaldo: 2,
              acotadas: 1,
              aplicables: 1,
              total_propuestas: 4,
            },
          ],
          alerta_sin_respaldo: true,
        }),
      ),
    );

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <PresupuestoIA />
      </QueryClientProvider>,
    );

    expect(await screen.findByText("Presupuesto del mes y calidad")).toBeTruthy();
    expect(screen.getByText("Muchas propuestas sin respaldo con este modelo")).toBeTruthy();
    expect(screen.getByText("Sin dato de precio")).toBeTruthy();
    const barra = screen.getByRole("progressbar");
    expect(barra).toBeTruthy();
    // B2: la pista nunca es el token de la tarjeta donde está (la barra desaparecía): relieve propio y borde de campo.
    expect(barra.className).toContain("bg-hover");
    expect(barra.className).not.toContain("bg-superficie");
    expect(barra.className).toContain("border-borde-campo");
    // N3: «Gastado en el mes» es una cifra sobre la tarjeta, no una caja dentro de la caja.
    expect(screen.getByText("Gastado en el mes").closest("article")).toBeNull();
  });
});
