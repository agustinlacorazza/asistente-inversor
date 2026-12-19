import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, renderHook, waitFor } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";
import { servidorMsw } from "../pruebas/msw";
import { leerBrokersGuardados, resolverBrokersDecidir, useBrokersDecidir } from "./brokersDecidir";

function envoltorio() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={qc}>{children}</QueryClientProvider>
  );
}

function servidor(opts: { preferencias?: Record<string, unknown>; seleccionados?: string[] }) {
  const puts = vi.fn();
  servidorMsw.use(
    http.get("*/api/v1/preferencias", () =>
      HttpResponse.json({ preferencias: opts.preferencias ?? {} }),
    ),
    http.get("*/api/v1/brokers", () =>
      HttpResponse.json({
        brokers: [],
        principal: null,
        seleccionados: opts.seleccionados ?? [],
      }),
    ),
    http.put("*/api/v1/preferencias/:clave", async ({ params, request }) => {
      const cuerpo = (await request.json()) as { valor: unknown };
      puts(params.clave, cuerpo.valor);
      return HttpResponse.json({
        clave: String(params.clave),
        valor: cuerpo.valor,
        actualizado: "2026-12-19T12:00:00-03:00",
      });
    }),
  );
  return { puts };
}

describe("leerBrokersGuardados y resolverBrokersDecidir", () => {
  it("entiende «todos», listas y descarta lo que no tiene forma", () => {
    expect(leerBrokersGuardados("todos")).toBe("todos");
    expect(leerBrokersGuardados(["iol", "ppi", "iol"])).toEqual(["iol", "ppi"]);
    expect(leerBrokersGuardados([])).toBe("todos");
    expect(leerBrokersGuardados(undefined)).toBeNull();
    expect(leerBrokersGuardados("iol")).toBeNull();
    expect(leerBrokersGuardados([1, 2])).toBe("todos");
  });

  it("la preferencia manda sobre el perfil; vacío da «todos»", () => {
    expect(resolverBrokersDecidir(["ppi"], ["iol"])).toEqual({
      valor: ["ppi"],
      origen: "preferencia",
    });
    expect(resolverBrokersDecidir("todos", ["iol"])).toEqual({
      valor: "todos",
      origen: "preferencia",
    });
    expect(resolverBrokersDecidir(null, ["iol", "ppi"])).toEqual({
      valor: ["iol", "ppi"],
      origen: "perfil",
    });
    expect(resolverBrokersDecidir(null, [])).toEqual({ valor: "todos", origen: "todos" });
    expect(resolverBrokersDecidir(null, undefined)).toEqual({ valor: "todos", origen: "todos" });
  });
});

describe("useBrokersDecidir", () => {
  it("sin preferencia usa los seleccionados del perfil", async () => {
    servidor({ seleccionados: ["iol", "ppi"] });
    const { result } = renderHook(() => useBrokersDecidir(), { wrapper: envoltorio() });
    await waitFor(() => expect(result.current.cargado).toBe(true));
    expect(result.current.valor).toEqual(["iol", "ppi"]);
    expect(result.current.origen).toBe("perfil");
  });

  it("sin preferencia y con el perfil vacío da «todos»", async () => {
    servidor({ seleccionados: [] });
    const { result } = renderHook(() => useBrokersDecidir(), { wrapper: envoltorio() });
    await waitFor(() => expect(result.current.cargado).toBe(true));
    expect(result.current.valor).toBe("todos");
    expect(result.current.origen).toBe("todos");
  });

  it("la preferencia decidir_brokers manda sobre el perfil", async () => {
    servidor({ preferencias: { decidir_brokers: ["bull"] }, seleccionados: ["iol"] });
    const { result } = renderHook(() => useBrokersDecidir(), { wrapper: envoltorio() });
    await waitFor(() => expect(result.current.origen).toBe("preferencia"));
    expect(result.current.valor).toEqual(["bull"]);
  });

  it("elegir cambia el valor al instante y lo guarda en el servidor", async () => {
    const { puts } = servidor({ seleccionados: ["iol"] });
    const { result } = renderHook(() => useBrokersDecidir(), { wrapper: envoltorio() });
    await waitFor(() => expect(result.current.cargado).toBe(true));
    act(() => result.current.elegir(["ppi", "balanz"]));
    await waitFor(() => expect(result.current.valor).toEqual(["ppi", "balanz"]));
    expect(result.current.origen).toBe("preferencia");
    await waitFor(() => expect(puts).toHaveBeenCalledWith("decidir_brokers", ["ppi", "balanz"]));
    act(() => result.current.elegir("todos"));
    await waitFor(() => expect(puts).toHaveBeenLastCalledWith("decidir_brokers", "todos"));
    await waitFor(() => expect(result.current.valor).toBe("todos"));
  });

  it("si el guardado falla vuelve a lo que había en el servidor", async () => {
    servidor({ preferencias: { decidir_brokers: ["iol"] } });
    servidorMsw.use(
      http.put("*/api/v1/preferencias/:clave", () =>
        HttpResponse.json(
          { codigo: "validacion", titulo: "Brokers no válidos", detalle: "valor no válido" },
          { status: 422 },
        ),
      ),
    );
    const { result } = renderHook(() => useBrokersDecidir(), { wrapper: envoltorio() });
    await waitFor(() => expect(result.current.valor).toEqual(["iol"]));
    act(() => result.current.elegir(["ppi"]));
    await waitFor(() => expect(result.current.errorAlGuardar).toBeTruthy());
    await waitFor(() => expect(result.current.valor).toEqual(["iol"]));
  });
});
