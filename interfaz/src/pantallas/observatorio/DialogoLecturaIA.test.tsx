import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { describe, expect, it, vi } from "vitest";
import { servidorMsw } from "../../pruebas/msw";
import { DialogoLecturaIA } from "./DialogoLecturaIA";

async function botonListo() {
  const boton = (await screen.findByRole("button", {
    name: "Rehacer lectura",
  })) as HTMLButtonElement;
  await waitFor(() => expect(boton.disabled).toBe(false));
  return boton;
}

function montar(preferencias: Record<string, unknown>, estado = 202) {
  const posts = vi.fn();
  servidorMsw.use(
    http.get("*/api/v1/preferencias", () => HttpResponse.json({ preferencias })),
    http.get("*/api/v1/ia", () =>
      HttpResponse.json({
        proveedores: [],
        respaldo_general: [],
        respaldo_puede_gastar: false,
        rutas: {},
        tope_mensual_usd: "10.00",
      }),
    ),
    http.get("*/api/v1/ia/local/estado", () => HttpResponse.json({ modelo_listo: true })),
    http.post("*/api/v1/observatorio/lectura", async ({ request }) => {
      posts(await request.json());
      return estado === 202
        ? HttpResponse.json({ trabajo_id: "t9" }, { status: 202 })
        : HttpResponse.json(
            {
              type: "urn:inversor:problema:carril_ocupado",
              title: "Ya hay una tarea de IA en curso",
              status: 409,
              detail: "Ya hay un análisis con IA en curso.",
              codigo: "carril_ocupado",
            },
            { status: 409 },
          );
    }),
  );
  const alLanzado = vi.fn();
  const alCerrar = vi.fn();
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={qc}>
      <DialogoLecturaIA
        abierto
        alCerrar={alCerrar}
        superficie="vision"
        corridaId={4}
        alLanzado={alLanzado}
      />
    </QueryClientProvider>,
  );
  return { posts, alLanzado, alCerrar };
}

describe("DialogoLecturaIA", () => {
  it("rehace la lectura con el motor recordado y sigue el trabajo", async () => {
    const { posts, alLanzado, alCerrar } = montar({ ia_motor_por_superficie: { vision: "local" } });
    fireEvent.click(await botonListo());
    await waitFor(() => expect(alLanzado).toHaveBeenCalledWith("t9"));
    expect(posts.mock.calls[0]?.[0]).toMatchObject({
      corrida_id: 4,
      proveedor: "local",
      permitir_respaldo_externo: false,
    });
    expect(alCerrar).toHaveBeenCalled();
  });

  it("sin motor elegido no manda proveedor", async () => {
    const { posts } = montar({});
    fireEvent.click(await botonListo());
    await waitFor(() => expect(posts).toHaveBeenCalled());
    expect(posts.mock.calls[0]?.[0]?.proveedor).toBeUndefined();
  });

  it("si ya hay una tarea de IA lo dice y no cierra", async () => {
    const { alCerrar, alLanzado } = montar({}, 409);
    fireEvent.click(await botonListo());
    expect(await screen.findByText(/Ya hay un análisis con IA en curso/)).toBeTruthy();
    expect(alLanzado).not.toHaveBeenCalled();
    expect(alCerrar).not.toHaveBeenCalled();
  });
});
