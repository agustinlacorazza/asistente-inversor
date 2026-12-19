import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { describe, expect, it, vi } from "vitest";
import { servidorMsw } from "../pruebas/msw";
import { PreguntaleIA } from "./PreguntaleIA";

const CONSULTAS = {
  corrida_id: 1,
  chips: [],
  estimacion: {
    proveedor: "local",
    es_local: true,
    costo_estimado_usd: "0.0000",
    etiqueta: "Gratis · local",
    tope_mensual_usd: "10.00",
    gastado_mes_usd: "0.0000",
    tope_agotado: false,
  },
  consultas: [],
};

function montar(preferencias: Record<string, unknown>) {
  const posts = vi.fn();
  const consultasGet = vi.fn();
  servidorMsw.use(
    http.get("*/api/v1/preferencias", () => HttpResponse.json({ preferencias })),
    http.get("*/api/v1/decidir/consultas", ({ request }) => {
      consultasGet(new URL(request.url).searchParams.get("proveedor"));
      return HttpResponse.json(CONSULTAS);
    }),
    http.post("*/api/v1/decidir/consultas", async ({ request }) => {
      posts(await request.json());
      return HttpResponse.json(
        { consulta_id: 1, trabajo_id: "t1", pregunta_saneada: "x" },
        { status: 202 },
      );
    }),
    http.get("*/api/v1/trabajos/:id/eventos", () => new HttpResponse(null, { status: 204 })),
  );
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={qc}>
      <PreguntaleIA corridaId={1} analisisVersion={1} />
    </QueryClientProvider>,
  );
  return { posts, consultasGet };
}

describe("PreguntaleIA con motor elegido", () => {
  it("manda el motor recordado y no autoriza el respaldo externo", async () => {
    const { posts, consultasGet } = montar({ ia_motor_por_superficie: { consulta: "local" } });
    expect(await screen.findByText("Gratis · local")).toBeTruthy();
    await waitFor(() => expect(consultasGet).toHaveBeenCalledWith("local"));
    fireEvent.change(screen.getByRole("textbox"), { target: { value: "¿Más conservador?" } });
    fireEvent.click(screen.getByRole("button", { name: "Preguntar" }));
    await waitFor(() => expect(posts).toHaveBeenCalledTimes(1));
    expect(posts.mock.calls[0]?.[0]).toMatchObject({
      proveedor: "local",
      permitir_respaldo_externo: false,
    });
  });

  it("sin elección usa el automático: no manda proveedor", async () => {
    const { posts } = montar({});
    await screen.findByText("Gratis · local");
    fireEvent.change(screen.getByRole("textbox"), { target: { value: "¿Más conservador?" } });
    fireEvent.click(screen.getByRole("button", { name: "Preguntar" }));
    await waitFor(() => expect(posts).toHaveBeenCalledTimes(1));
    expect(posts.mock.calls[0]?.[0]?.proveedor).toBeUndefined();
  });

  it("deja cambiar el motor desde la propia tarjeta", async () => {
    montar({});
    fireEvent.click(await screen.findByRole("button", { name: /Motor: Automático/ }));
    expect(await screen.findByRole("group", { name: "Motor de IA" })).toBeTruthy();
  });
});
