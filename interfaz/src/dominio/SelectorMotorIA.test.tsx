import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";
import { servidorMsw } from "../pruebas/msw";
import { SelectorMotorIA, type RespaldoMotor } from "./SelectorMotorIA";

function proveedor(id: string, extra: Record<string, unknown> = {}) {
  return {
    proveedor: id,
    activo: true,
    estado: "listo",
    texto: "",
    nivel: id === "local" ? "local" : id === "gemini" ? "free_tier" : "paid_tier",
    modelo_principal: id === "local" ? "qwen3:14b" : `${id}-modelo`,
    origen_clave: id === "local" ? null : "almacen",
    cuota_hoy_usados: 0,
    limites_verificados: false,
    ...extra,
  };
}

function montar(
  props: Partial<React.ComponentProps<typeof SelectorMotorIA>> = {},
  local: Record<string, unknown> = {},
) {
  servidorMsw.use(
    http.get("*/api/v1/ia", () =>
      HttpResponse.json({
        proveedores: [proveedor("gemini"), proveedor("claude"), proveedor("local")],
        respaldo_general: [],
        respaldo_puede_gastar: false,
        rutas: {},
        tope_mensual_usd: "10.00",
      }),
    ),
    http.get("*/api/v1/ia/local/estado", () =>
      HttpResponse.json({
        modelo_listo: true,
        modelo_configurado: "qwen3:14b",
        modelos_instalados: ["qwen3:14b"],
        ollama_instalado: true,
        ollama_corriendo: true,
        descarga: { en_curso: false },
        ...local,
      }),
    ),
  );
  const alCambiar = vi.fn();
  const alCambiarRespaldo = vi.fn();
  function Envoltorio() {
    const [valor, setValor] = useState<string | null>(props.valor ?? null);
    const [respaldo, setRespaldo] = useState<RespaldoMotor>(false);
    return (
      <SelectorMotorIA
        valor={valor}
        alCambiar={(m) => {
          setValor(m);
          alCambiar(m);
        }}
        respaldoExterno={respaldo}
        alCambiarRespaldo={(r) => {
          setRespaldo(r);
          alCambiarRespaldo(r);
        }}
      />
    );
  }
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={qc}>
      <Envoltorio />
    </QueryClientProvider>,
  );
  return { alCambiar, alCambiarRespaldo };
}

describe("SelectorMotorIA", () => {
  it("lista automático, los proveedores listos y el modelo local sin costo", async () => {
    montar();
    expect(await screen.findByText("Automático")).toBeTruthy();
    expect(await screen.findByText(/Servidor local \(Ollama\) · qwen3:14b/)).toBeTruthy();
    expect(screen.getByText(/sin costo/i)).toBeTruthy();
    expect(screen.getByText(/Gemini/)).toBeTruthy();
    expect(screen.getByText(/Claude/)).toBeTruthy();
  });

  it("elegir local avisa al padre y muestra el respaldo externo apagado", async () => {
    const { alCambiar, alCambiarRespaldo } = montar();
    fireEvent.click(
      await screen.findByRole("button", { name: /Servidor local \(Ollama\) · qwen3:14b/ }),
    );
    expect(alCambiar).toHaveBeenCalledWith("local");
    const interruptor = await screen.findByRole("switch");
    expect(interruptor.getAttribute("aria-checked")).toBe("false");
    fireEvent.click(interruptor);
    expect(alCambiarRespaldo).toHaveBeenCalledWith(true);
  });

  it("sin local elegido no ofrece el respaldo externo", async () => {
    montar({ valor: "gemini" });
    await screen.findByText("Automático");
    expect(screen.queryByRole("switch")).toBeNull();
  });

  it("el local no instalado no se puede elegir y lo dice", async () => {
    const { alCambiar } = montar(
      {},
      { modelo_listo: false, ollama_instalado: false, modelos_instalados: [] },
    );
    const boton = await screen.findByRole("button", { name: /Servidor local/ });
    await waitFor(() => expect(screen.getByText(/No instalado/i)).toBeTruthy());
    fireEvent.click(boton);
    expect(alCambiar).not.toHaveBeenCalled();
  });

  it("no ofrece un proveedor sin clave", async () => {
    servidorMsw.use(
      http.get("*/api/v1/ia", () =>
        HttpResponse.json({
          proveedores: [proveedor("claude", { origen_clave: null, estado: "sin_clave" })],
          respaldo_general: [],
          respaldo_puede_gastar: false,
          rutas: {},
          tope_mensual_usd: "10.00",
        }),
      ),
    );
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <SelectorMotorIA
          valor={null}
          alCambiar={() => {}}
          respaldoExterno={false}
          alCambiarRespaldo={() => {}}
        />
      </QueryClientProvider>,
    );
    await screen.findByText("Automático");
    expect(screen.queryByText(/Claude/)).toBeNull();
  });
});
