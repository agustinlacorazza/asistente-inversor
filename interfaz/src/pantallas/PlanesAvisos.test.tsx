import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { api } from "../api/cliente";
import Planes from "./Planes";

const AVISO =
  "La chance de quedar debajo de la inflación (48%) supera el máximo de tu perfil (30%): se propone el que menos puede perder.";

describe("Planes: los avisos del plan se ven (G29)", () => {
  it("muestra en cada alternativa los avisos que devuelve el cálculo", async () => {
    const respuesta = (data: unknown) =>
      ({ data, response: new Response(null, { status: 200 }) }) as never;
    const get = vi.spyOn(api, "GET").mockImplementation(async (url: string) => {
      if (url === "/api/v1/planes") return respuesta({ planes: [] });
      return respuesta({ recomendacion: { aporte: "1000000" } });
    });
    const post = vi.spyOn(api, "POST").mockImplementation(async () =>
      respuesta({
        estado: "ok",
        clases: { liquidez: 100 },
        real: { esperado: 0.01, prob_perder: 0.48, inflacion: 0.111 },
        avisos: [AVISO],
      }),
    );

    render(
      <QueryClientProvider client={new QueryClient()}>
        <Planes />
      </QueryClientProvider>,
    );

    expect(await screen.findAllByText(AVISO)).toHaveLength(4);
    get.mockRestore();
    post.mockRestore();
  });
});
