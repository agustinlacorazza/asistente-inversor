import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { GraficoLineas } from "../graficos";
import {
  BarraAsignacion,
  Cifra,
  EstadoProveedorIA,
  RegistroActividad,
  type LineaActividad,
} from "./index";

describe("componentes de dominio y gráficos D3", () => {
  it("RegistroActividad virtualiza 10.000 líneas y filtra por texto", async () => {
    const user = userEvent.setup();
    const lineas: LineaActividad[] = Array.from({ length: 10_000 }, (_, i) => ({
      id: `ev-${i}`,
      hora: "12:00:00",
      nivel: i % 50 === 0 ? "aviso" : "info",
      paso: i % 2 === 0 ? "descarga" : "calculo",
      mensaje: `Evento sintético número ${i}`,
    }));

    const { container } = render(<RegistroActividad lineas={lineas} />);
    expect(screen.getByText("Mostrando 10000 de 10000 eventos")).toBeTruthy();
    const nodosRenderizados = container.querySelectorAll("[role='log'] > div > div");
    expect(nodosRenderizados.length).toBeLessThan(60);

    await user.type(screen.getByLabelText("Filtrar mensajes"), "9999");
    expect(screen.getByText("Mostrando 1 de 10000 eventos")).toBeTruthy();
  });

  it("EstadoProveedorIA nunca conserva la clave en el DOM luego de enviarla", async () => {
    const user = userEvent.setup();
    const alGuardarClave = vi.fn().mockResolvedValue(undefined);

    render(
      <EstadoProveedorIA
        proveedor={{
          proveedor: "gemini",
          activo: true,
          nivel: "free_tier",
          estado: "sin_clave",
          texto: "Sin clave",
          origen_clave: null,
          modelo_principal: "gemini-2.5-flash",
          modelo_economico: "gemini-2.5-flash-lite",
          cuota_hoy_usados: 0,
          limites_verificados: false,
        }}
        alGuardarConfig={vi.fn().mockResolvedValue(undefined)}
        alGuardarClave={alGuardarClave}
        alProbarConexion={vi.fn().mockResolvedValue(undefined)}
        alProbarGeneracion={vi.fn().mockResolvedValue(undefined)}
        alBorrarClave={vi.fn().mockResolvedValue(undefined)}
      />,
    );

    const input = screen.getByLabelText("Pegar clave de API (Google Gemini)") as HTMLInputElement;
    await user.type(input, "AIza-secreto-de-prueba-12345");
    await user.click(screen.getByRole("button", { name: "Probar y guardar" }));

    expect(alGuardarClave).toHaveBeenCalledWith("AIza-secreto-de-prueba-12345");
    expect(input.value).toBe("");
    expect(document.body.textContent ?? "").not.toContain("AIza-secreto-de-prueba-12345");
    expect(input.getAttribute("value")).toBe("");
  });

  it("EstadoProveedorIA expone botón Actualizar modelos cuando tiene callback y clave", async () => {
    const user = userEvent.setup();
    const alActualizarModelos = vi.fn().mockResolvedValue(undefined);

    render(
      <EstadoProveedorIA
        proveedor={{
          proveedor: "gemini",
          activo: true,
          nivel: "paid_tier",
          estado: "listo",
          texto: "Listo",
          origen_clave: "almacen",
          modelo_principal: "gemini-3.8-flash",
          modelo_economico: null,
          cuota_hoy_usados: 0,
          limites_verificados: false,
        }}
        modelosDisponibles={["gemini-3.8-flash", "gemini-3.5-flash"]}
        alGuardarConfig={vi.fn().mockResolvedValue(undefined)}
        alGuardarClave={vi.fn().mockResolvedValue(undefined)}
        alProbarConexion={vi.fn().mockResolvedValue(undefined)}
        alProbarGeneracion={vi.fn().mockResolvedValue(undefined)}
        alBorrarClave={vi.fn().mockResolvedValue(undefined)}
        alActualizarModelos={alActualizarModelos}
      />,
    );

    await user.click(screen.getByRole("button", { name: "Actualizar modelos" }));
    expect(alActualizarModelos).toHaveBeenCalledTimes(1);
  });

  it("EstadoProveedorIA muestra el aviso de contexto de Ollama solo con el proveedor local activo", () => {
    const props = {
      alGuardarConfig: vi.fn().mockResolvedValue(undefined),
      alGuardarClave: vi.fn().mockResolvedValue(undefined),
      alProbarConexion: vi.fn().mockResolvedValue(undefined),
      alProbarGeneracion: vi.fn().mockResolvedValue(undefined),
      alBorrarClave: vi.fn().mockResolvedValue(undefined),
    };

    const { rerender } = render(
      <EstadoProveedorIA
        proveedor={{
          proveedor: "local",
          activo: true,
          nivel: "free_tier",
          estado: "listo",
          texto: "Listo",
          origen_clave: null,
          modelo_principal: "qwen3:14b",
          modelo_economico: null,
          cuota_hoy_usados: 0,
          limites_verificados: false,
        }}
        {...props}
      />,
    );
    expect(screen.getByText(/OLLAMA_CONTEXT_LENGTH/)).toBeTruthy();

    rerender(
      <EstadoProveedorIA
        proveedor={{
          proveedor: "local",
          activo: false,
          nivel: "free_tier",
          estado: "desactivado",
          texto: "Desactivado",
          origen_clave: null,
          modelo_principal: "qwen3:14b",
          modelo_economico: null,
          cuota_hoy_usados: 0,
          limites_verificados: false,
        }}
        {...props}
      />,
    );
    expect(screen.queryByText(/OLLAMA_CONTEXT_LENGTH/)).toBeNull();

    rerender(
      <EstadoProveedorIA
        proveedor={{
          proveedor: "gemini",
          activo: true,
          nivel: "free_tier",
          estado: "sin_clave",
          texto: "Sin clave",
          origen_clave: null,
          modelo_principal: "gemini-2.5-flash",
          modelo_economico: null,
          cuota_hoy_usados: 0,
          limites_verificados: false,
        }}
        {...props}
      />,
    );
    expect(screen.queryByText(/OLLAMA_CONTEXT_LENGTH/)).toBeNull();
  });

  it("Cifra expone procedencia accesible y BarraAsignacion muestra pesos", () => {
    render(
      <>
        <Cifra
          etiqueta="Dólar CCL"
          valor={1200}
          formato="pesos"
          procedencia={{
            fuente: "dolarapi",
            referencia: "ccl",
            fecha_dato: "2026-12-08",
            obtenido: null,
            metodo: "directo",
          }}
        />
        <BarraAsignacion
          segmentos={[
            { clase: "mercado_amplio", peso: 0.6 },
            { clase: "dolares", peso: 0.4 },
          ]}
        />
      </>,
    );

    expect(screen.getByText("$ 1.200")).toBeTruthy();
    expect(screen.getByRole("button", { name: /Procedencia de Dólar CCL/ })).toBeTruthy();
    expect(screen.getByText("60%")).toBeTruthy();
  });

  it("GraficoLineas alterna a Ver como tabla", async () => {
    const user = userEvent.setup();
    render(
      <GraficoLineas
        titulo="Serie de prueba"
        series={[
          {
            id: "ccl",
            etiqueta: "CCL",
            puntos: [
              { fecha: "2026-12-01", valor: 1180 },
              { fecha: "2026-12-08", valor: 1200 },
            ],
          },
        ]}
      />,
    );

    await user.click(screen.getByRole("button", { name: "Ver como tabla" }));
    expect(screen.getByRole("table", { name: "Serie de prueba" })).toBeTruthy();
  });
});
