import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import { servidorMsw } from "../pruebas/msw";
import { AvisoLegalGate } from "./AvisoLegalGate";

function renderGate() {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return render(
    <QueryClientProvider client={qc}>
      <AvisoLegalGate />
    </QueryClientProvider>,
  );
}

describe("AvisoLegalGate", () => {
  it("bloquea hasta marcar la casilla y aceptar, y recién ahí se cierra", async () => {
    const user = userEvent.setup();
    let aceptado = false;
    servidorMsw.use(
      http.get("*/api/v1/preferencias", () =>
        HttpResponse.json({ preferencias: aceptado ? { aviso_legal_version: "1" } : {} }),
      ),
      http.put("*/api/v1/preferencias/:clave", async ({ request }) => {
        const cuerpo = (await request.json()) as { valor: unknown };
        aceptado = true;
        return HttpResponse.json({
          clave: "aviso_legal_version",
          valor: cuerpo.valor,
          actualizado: "2026-12-10T12:00:00-03:00",
        });
      }),
    );
    renderGate();

    await screen.findByRole("dialog");
    const boton = screen.getByRole("button", { name: /Leí y acepto/i }) as HTMLButtonElement;
    expect(boton.disabled).toBe(true);

    await user.click(screen.getByRole("checkbox"));
    expect(boton.disabled).toBe(false);

    await user.click(boton);
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  });

  it("no se muestra si ya se aceptó la versión vigente del aviso", async () => {
    servidorMsw.use(
      http.get("*/api/v1/preferencias", () =>
        HttpResponse.json({ preferencias: { aviso_legal_version: "1" } }),
      ),
    );
    renderGate();

    await new Promise((r) => setTimeout(r, 0));
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  it("falla abierto: si la consulta de preferencias falla, no bloquea la app", async () => {
    servidorMsw.use(
      http.get("*/api/v1/preferencias", () => HttpResponse.json({}, { status: 401 })),
    );
    renderGate();

    await new Promise((r) => setTimeout(r, 0));
    expect(screen.queryByRole("dialog")).toBeNull();
  });
});
